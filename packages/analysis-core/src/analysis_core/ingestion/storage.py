"""Pluggable repository archive and snapshot storage backends (local & Google Cloud Storage)."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, Protocol


class StorageBackendError(RuntimeError):
    """Raised when archive or snapshot storage operations fail or violate safety checks."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def is_gcs_uri(ref: str | None) -> bool:
    """Return True if the storage reference points to a Google Cloud Storage URI."""
    return bool(ref and ref.strip().startswith("gs://"))


def _normalize_rel_path(rel_path: str) -> str:
    """Validate and normalize a relative POSIX object/snapshot path."""
    if "\x00" in rel_path:
        raise StorageBackendError("INVALID_STORAGE_PATH", "Null byte in storage path.")
    cleaned = rel_path.replace("\\", "/").strip().lstrip("/")
    if not cleaned:
        raise StorageBackendError("INVALID_STORAGE_PATH", "Empty relative storage path.")
    if len(cleaned) >= 2 and cleaned[1] == ":":
        raise StorageBackendError("INVALID_STORAGE_PATH", "Drive prefix not allowed.")
    posix = PurePosixPath(cleaned)
    if ".." in posix.parts:
        raise StorageBackendError("INVALID_STORAGE_PATH", "Parent path traversal not allowed.")
    return posix.as_posix()


def parse_gcs_uri(uri: str) -> tuple[str, str]:
    """Parse ``gs://<bucket>/<object_or_prefix>`` cleanly and reject traversal."""
    trimmed = uri.strip()
    if not trimmed.startswith("gs://"):
        raise StorageBackendError("INVALID_GCS_URI", f"Not a valid gs:// URI: {uri}")
    remainder = trimmed[5:]
    bucket, _, obj_path = remainder.partition("/")
    if not bucket or any(c.isspace() for c in bucket):
        raise StorageBackendError("INVALID_GCS_URI", f"Invalid GCS bucket in URI: {uri}")
    cleaned_obj = _normalize_rel_path(obj_path) if obj_path.strip("/") else ""
    return bucket, cleaned_obj


class ObjectStorageBackend(Protocol):
    """Unified interface for archive staging and extracted repository snapshot storage."""

    backend_name: str

    def store_archive(self, archive_path: Path, object_key: str) -> str:
        """Persist an uploaded archive and return a worker-accessible storage reference."""

    def fetch_archive(self, storage_ref: str, dest_path: Path) -> Path:
        """Ensure an archive referenced by ``storage_ref`` is available at a local Path."""

    def delete_object(self, storage_ref: str) -> None:
        """Delete a temporary staged object cleanly (best effort)."""

    def publish_snapshot(self, local_dir: Path, run_id: uuid.UUID) -> str:
        """Publish extracted repository files and return the durable snapshot URI/path."""

    def materialize_snapshot(self, snapshot_ref: str, dest_dir: Path) -> Path:
        """Ensure extracted snapshot files exist on local disk for re-analysis."""

    def read_snapshot_file(
        self,
        snapshot_ref: str,
        rel_path: str,
        *,
        max_bytes: int | None = None,
    ) -> tuple[bytes, bool]:
        """Read UTF-8/raw preview bytes safely from a snapshot without traversal."""


class LocalStorageBackend:
    """Local filesystem storage backend for development, tests, and single-host Docker."""

    backend_name = "local"

    def __init__(self, storage_root: Path) -> None:
        self.storage_root = storage_root.resolve()

    def store_archive(self, archive_path: Path, object_key: str) -> str:
        src = archive_path.resolve()
        if not src.is_file():
            raise StorageBackendError("MISSING_ARCHIVE", "Source archive file does not exist.")
        if src.is_relative_to(self.storage_root):
            return str(src)
        safe_name = Path(_normalize_rel_path(object_key)).name
        tmp_dir = self.storage_root / "tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        dest = (tmp_dir / f"{uuid.uuid4().hex}_{safe_name}").resolve()
        shutil.copy2(src, dest)
        return str(dest)

    def fetch_archive(self, storage_ref: str, dest_path: Path) -> Path:
        src = Path(storage_ref).resolve()
        if not src.is_file():
            raise StorageBackendError("MISSING_ARCHIVE", f"Archive not found: {storage_ref}")
        return src

    def delete_object(self, storage_ref: str) -> None:
        if not storage_ref or is_gcs_uri(storage_ref):
            return
        target = Path(storage_ref)
        if target.exists() and target.is_file():
            target.unlink(missing_ok=True)

    def publish_snapshot(self, local_dir: Path, run_id: uuid.UUID) -> str:
        _ = run_id
        return str(local_dir.resolve())

    def materialize_snapshot(self, snapshot_ref: str, dest_dir: Path) -> Path:
        _ = dest_dir
        src_dir = Path(snapshot_ref).resolve()
        if not src_dir.is_dir():
            raise StorageBackendError(
                "SNAPSHOT_UNAVAILABLE",
                f"Local snapshot directory not found: {snapshot_ref}",
            )
        return src_dir

    def read_snapshot_file(
        self,
        snapshot_ref: str,
        rel_path: str,
        *,
        max_bytes: int | None = None,
    ) -> tuple[bytes, bool]:
        safe_rel = _normalize_rel_path(rel_path)
        root = Path(snapshot_ref).resolve()
        target = (root / Path(*PurePosixPath(safe_rel).parts)).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise StorageBackendError(
                "SNAPSHOT_FILE_UNAVAILABLE",
                "Source file snapshot is not available on storage.",
            )
        raw = target.read_bytes()
        if max_bytes is None:
            return raw, False
        truncated = len(raw) > max_bytes
        return raw[:max_bytes], truncated


class GCSStorageBackend:
    """Google Cloud Storage backend using Application Default Credentials (ADC)."""

    backend_name = "gcs"

    def __init__(
        self,
        bucket_name: str,
        *,
        prefix: str = "",
        client: Any | None = None,
    ) -> None:
        cleaned_bucket = bucket_name.strip()
        if not cleaned_bucket:
            raise StorageBackendError(
                "GCS_BUCKET_NOT_CONFIGURED",
                "GCS_BUCKET_NAME must be configured when STORAGE_BACKEND=gcs.",
            )
        self.bucket_name = cleaned_bucket
        cleaned_prefix = prefix.strip().strip("/")
        self.prefix = f"{cleaned_prefix}/" if cleaned_prefix else ""
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            from google.cloud import storage  # type: ignore[import-untyped]

            self._client = storage.Client()
        return self._client

    def _blob(self, bucket_name: str, blob_path: str) -> Any:
        bucket = self._get_client().bucket(bucket_name)
        return bucket.blob(blob_path)

    def store_archive(self, archive_path: Path, object_key: str) -> str:
        if not archive_path.is_file():
            raise StorageBackendError("MISSING_ARCHIVE", "Source archive file does not exist.")
        safe_key = _normalize_rel_path(object_key)
        blob_name = f"{self.prefix}archives/{safe_key}"
        self._blob(self.bucket_name, blob_name).upload_from_filename(str(archive_path))
        return f"gs://{self.bucket_name}/{blob_name}"

    def fetch_archive(self, storage_ref: str, dest_path: Path) -> Path:
        bucket_name, blob_name = parse_gcs_uri(storage_ref)
        if not blob_name:
            raise StorageBackendError("INVALID_GCS_URI", "GCS URI is missing object path.")
        blob = self._blob(bucket_name, blob_name)
        if hasattr(blob, "exists") and not blob.exists():
            raise StorageBackendError("MISSING_ARCHIVE", f"GCS archive not found: {storage_ref}")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(dest_path))
        return dest_path

    def delete_object(self, storage_ref: str) -> None:
        if not is_gcs_uri(storage_ref):
            return
        bucket_name, blob_name = parse_gcs_uri(storage_ref)
        if not blob_name:
            return
        blob = self._blob(bucket_name, blob_name)
        try:
            blob.delete()
        except Exception:
            return

    def snapshot_uri(self, run_id: uuid.UUID) -> str:
        """Compute canonical snapshot URI for a specific analysis run."""
        return f"gs://{self.bucket_name}/{self.prefix}repos/{run_id.hex}"

    def publish_snapshot(self, local_dir: Path, run_id: uuid.UUID) -> str:
        root = local_dir.resolve()
        if not root.is_dir():
            raise StorageBackendError("SNAPSHOT_UNAVAILABLE", "Snapshot directory does not exist.")
        base_prefix = f"{self.prefix}repos/{run_id.hex}"
        for path in sorted(root.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel_posix = _normalize_rel_path(path.relative_to(root).as_posix())
            self._blob(self.bucket_name, f"{base_prefix}/{rel_posix}").upload_from_filename(
                str(path)
            )
        return f"gs://{self.bucket_name}/{base_prefix}"

    def materialize_snapshot(self, snapshot_ref: str, dest_dir: Path) -> Path:
        bucket_name, base_prefix = parse_gcs_uri(snapshot_ref)
        search_prefix = f"{base_prefix.rstrip('/')}/"
        client = self._get_client()
        blobs = list(client.list_blobs(bucket_name, prefix=search_prefix))
        if not blobs:
            raise StorageBackendError(
                "SNAPSHOT_UNAVAILABLE",
                f"No files found in GCS snapshot: {snapshot_ref}",
            )
        resolved_dest = dest_dir.resolve()
        resolved_dest.mkdir(parents=True, exist_ok=True)
        for blob in blobs:
            rel_name = str(blob.name)[len(search_prefix) :]
            if not rel_name or rel_name.endswith("/"):
                continue
            safe_rel = _normalize_rel_path(rel_name)
            target = (resolved_dest / Path(*PurePosixPath(safe_rel).parts)).resolve()
            if not target.is_relative_to(resolved_dest):
                raise StorageBackendError(
                    "INVALID_STORAGE_PATH",
                    f"GCS snapshot key escapes destination directory: {rel_name}",
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            blob.download_to_filename(str(target))
        return resolved_dest

    def read_snapshot_file(
        self,
        snapshot_ref: str,
        rel_path: str,
        *,
        max_bytes: int | None = None,
    ) -> tuple[bytes, bool]:
        bucket_name, base_prefix = parse_gcs_uri(snapshot_ref)
        safe_rel = _normalize_rel_path(rel_path)
        blob_path = f"{base_prefix.rstrip('/')}/{safe_rel}" if base_prefix else safe_rel
        blob = self._blob(bucket_name, blob_path)
        if hasattr(blob, "exists") and not blob.exists():
            raise StorageBackendError(
                "SNAPSHOT_FILE_UNAVAILABLE",
                "Source file snapshot is not available on storage.",
            )
        try:
            raw: bytes = blob.download_as_bytes()
        except Exception as exc:
            raise StorageBackendError(
                "SNAPSHOT_FILE_UNAVAILABLE",
                "Source file snapshot is not available on storage.",
            ) from exc
        if max_bytes is None:
            return raw, False
        truncated = len(raw) > max_bytes
        return raw[:max_bytes], truncated


def build_storage_backend(
    *,
    backend: str,
    storage_root: Path,
    gcs_bucket_name: str = "",
    gcs_prefix: str = "",
    gcs_client: Any | None = None,
) -> ObjectStorageBackend:
    """Instantiate the configured storage backend (``local`` or ``gcs``)."""
    normalized = backend.strip().lower() or "local"
    if normalized == "local":
        return LocalStorageBackend(storage_root=storage_root)
    if normalized == "gcs":
        return GCSStorageBackend(
            bucket_name=gcs_bucket_name,
            prefix=gcs_prefix,
            client=gcs_client,
        )
    raise StorageBackendError(
        "UNSUPPORTED_STORAGE_BACKEND",
        f"Unsupported STORAGE_BACKEND '{backend}'. Expected 'local' or 'gcs'.",
    )
