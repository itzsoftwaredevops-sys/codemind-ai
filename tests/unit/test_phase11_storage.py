"""Unit tests for Phase 11 pluggable local and GCS object storage backends."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from analysis_core.ingestion.storage import (
    GCSStorageBackend,
    LocalStorageBackend,
    StorageBackendError,
    build_storage_backend,
    parse_gcs_uri,
)


class _FakeBlob:
    def __init__(self, store: dict[tuple[str, str], bytes], bucket: str, name: str) -> None:
        self._store = store
        self._bucket = bucket
        self.name = name

    def exists(self) -> bool:
        return (self._bucket, self.name) in self._store

    def upload_from_filename(self, filename: str) -> None:
        self._store[(self._bucket, self.name)] = Path(filename).read_bytes()

    def download_to_filename(self, filename: str) -> None:
        key = (self._bucket, self.name)
        if key not in self._store:
            raise FileNotFoundError(self.name)
        Path(filename).write_bytes(self._store[key])

    def download_as_bytes(self) -> bytes:
        key = (self._bucket, self.name)
        if key not in self._store:
            raise FileNotFoundError(self.name)
        return self._store[key]

    def delete(self) -> None:
        self._store.pop((self._bucket, self.name), None)


class _FakeBucket:
    def __init__(self, store: dict[tuple[str, str], bytes], name: str) -> None:
        self._store = store
        self._name = name

    def blob(self, blob_name: str) -> _FakeBlob:
        return _FakeBlob(self._store, self._name, blob_name)


class _FakeGCSClient:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    def bucket(self, bucket_name: str) -> _FakeBucket:
        return _FakeBucket(self.objects, bucket_name)

    def list_blobs(self, bucket_name: str, *, prefix: str = "") -> list[_FakeBlob]:
        matches = [
            _FakeBlob(self.objects, bucket_name, blob_name)
            for (b, blob_name) in sorted(self.objects)
            if b == bucket_name and blob_name.startswith(prefix)
        ]
        return matches


def test_local_storage_backend_archive_snapshot_and_traversal_guard(tmp_path: Path) -> None:
    storage_root = tmp_path / "storage"
    backend = LocalStorageBackend(storage_root=storage_root)

    external_zip = tmp_path / "incoming.zip"
    external_zip.write_bytes(b"PK\x05\x06" + b"\x00" * 18)

    stored_ref = backend.store_archive(external_zip, "sample.zip")
    fetched = backend.fetch_archive(stored_ref, tmp_path / "unused.zip")
    assert fetched.is_file()
    assert fetched.is_relative_to(storage_root.resolve())

    snapshot_dir = storage_root / "repos" / uuid.uuid4().hex
    (snapshot_dir / "src").mkdir(parents=True, exist_ok=True)
    (snapshot_dir / "src" / "main.py").write_text("print('hello world')\n", encoding="utf-8")

    published = backend.publish_snapshot(snapshot_dir, uuid.uuid4())
    assert Path(published).resolve() == snapshot_dir.resolve()

    raw, truncated = backend.read_snapshot_file(published, "src/main.py", max_bytes=10)
    assert raw == b"print('hel"
    assert truncated is True

    with pytest.raises(StorageBackendError) as exc_info:
        backend.read_snapshot_file(published, "../secret.txt")
    assert exc_info.value.code == "INVALID_STORAGE_PATH"


def test_gcs_storage_backend_archive_snapshot_materialize_and_cleanup(tmp_path: Path) -> None:
    client = _FakeGCSClient()
    backend = build_storage_backend(
        backend="gcs",
        storage_root=tmp_path / "scratch",
        gcs_bucket_name="codemind-beta-bucket",
        gcs_prefix="staging",
        gcs_client=client,
    )
    assert isinstance(backend, GCSStorageBackend)

    upload_zip = tmp_path / "repo.zip"
    upload_zip.write_bytes(b"zip-payload-bytes")
    gs_archive = backend.store_archive(upload_zip, "run1_upload.zip")
    assert gs_archive == "gs://codemind-beta-bucket/staging/archives/run1_upload.zip"

    worker_zip = backend.fetch_archive(gs_archive, tmp_path / "worker" / "downloaded.zip")
    assert worker_zip.read_bytes() == b"zip-payload-bytes"

    run_id = uuid.uuid4()
    extracted = tmp_path / "extracted"
    (extracted / "pkg").mkdir(parents=True, exist_ok=True)
    (extracted / "README.md").write_text("# Demo", encoding="utf-8")
    (extracted / "pkg" / "app.ts").write_text(
        "export const x = 42;\n", encoding="utf-8", newline="\n"
    )

    snapshot_uri = backend.publish_snapshot(extracted, run_id)
    assert snapshot_uri == f"gs://codemind-beta-bucket/staging/repos/{run_id.hex}"

    preview, truncated = backend.read_snapshot_file(snapshot_uri, "pkg/app.ts", max_bytes=100)
    assert preview == b"export const x = 42;\n"
    assert truncated is False

    materialized_dir = backend.materialize_snapshot(snapshot_uri, tmp_path / "rematerialized")
    assert (materialized_dir / "README.md").read_text(encoding="utf-8") == "# Demo"
    assert (materialized_dir / "pkg" / "app.ts").is_file()

    backend.delete_object(gs_archive)
    with pytest.raises(StorageBackendError) as missing_exc:
        backend.fetch_archive(gs_archive, tmp_path / "worker" / "missing.zip")
    assert missing_exc.value.code == "MISSING_ARCHIVE"


def test_storage_configuration_and_uri_validation_errors(tmp_path: Path) -> None:
    with pytest.raises(StorageBackendError) as bucket_exc:
        build_storage_backend(backend="gcs", storage_root=tmp_path, gcs_bucket_name=" ")
    assert bucket_exc.value.code == "GCS_BUCKET_NOT_CONFIGURED"

    with pytest.raises(StorageBackendError) as kind_exc:
        build_storage_backend(backend="s3", storage_root=tmp_path)
    assert kind_exc.value.code == "UNSUPPORTED_STORAGE_BACKEND"

    with pytest.raises(StorageBackendError) as uri_exc:
        parse_gcs_uri("gs://bucket/../escape")
    assert uri_exc.value.code == "INVALID_STORAGE_PATH"
