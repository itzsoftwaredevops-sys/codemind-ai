"""Hardened ZIP archive validation and extraction preventing Zip Slip and archive bombs."""

from __future__ import annotations

import os
import shutil
import stat
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


def get_run_snapshot_dir(storage_root: Path, run_id: uuid.UUID) -> Path:
    """Return compact isolated snapshot directory for an analysis run."""
    return storage_root / "repos" / run_id.hex


class ArchiveSecurityError(ValueError):
    """Raised when an uploaded archive violates security or size boundaries."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ArchiveLimits:
    """Resource caps enforced during archive inspection and extraction."""

    max_upload_bytes: int = 100 * 1024 * 1024
    max_extracted_bytes: int = 500 * 1024 * 1024
    max_files: int = 25_000
    max_compression_ratio: float = 100.0


@dataclass(frozen=True)
class ExtractedArchiveSummary:
    """Metadata produced by safe archive extraction."""

    root_dir: Path
    extracted_files: int
    total_extracted_bytes: int
    unwrapped_root_folder: str | None


def _validate_member_path(raw_name: str, dest_root: Path) -> Path:
    if "\x00" in raw_name:
        raise ArchiveSecurityError("PATH_TRAVERSAL_DETECTED", "Null byte in archive entry path.")

    normalized = raw_name.replace("\\", "/").strip()
    has_drive = len(normalized) >= 2 and normalized[1] == ":"
    if not normalized or normalized.startswith("/") or has_drive:
        raise ArchiveSecurityError(
            "PATH_TRAVERSAL_DETECTED",
            f"Absolute or drive-prefixed path is not allowed: {raw_name}",
        )

    posix = PurePosixPath(normalized)
    if ".." in posix.parts:
        raise ArchiveSecurityError(
            "PATH_TRAVERSAL_DETECTED",
            f"Parent directory traversal detected in archive entry: {raw_name}",
        )

    target = (dest_root / Path(*posix.parts)).resolve()
    if not target.is_relative_to(dest_root.resolve()):
        raise ArchiveSecurityError(
            "PATH_TRAVERSAL_DETECTED",
            f"Archive entry escapes extraction root: {raw_name}",
        )
    return target


def _is_symlink_info(info: zipfile.ZipInfo) -> bool:
    unix_mode = (info.external_attr >> 16) & 0o170000
    return stat.S_ISLNK(unix_mode)


def _unwrap_single_root_folder(dest_dir: Path) -> str | None:
    entries = list(dest_dir.iterdir())
    if len(entries) != 1 or not entries[0].is_dir():
        return None
    wrapper = entries[0]
    wrapper_name = wrapper.name
    temp_dir = dest_dir / f".__unwrap_{os.getpid()}"
    wrapper.rename(temp_dir)
    try:
        for child in temp_dir.iterdir():
            shutil.move(str(child), str(dest_dir / child.name))
    finally:
        temp_dir.rmdir()
    return wrapper_name


def safe_extract_zip(
    zip_path: Path,
    dest_dir: Path,
    limits: ArchiveLimits | None = None,
) -> ExtractedArchiveSummary:
    """Safely extract a ZIP archive with traversal, symlink, and bomb protections."""
    cfg = limits or ArchiveLimits()

    if not zip_path.is_file():
        raise ArchiveSecurityError("INVALID_ARCHIVE", "Archive file does not exist.")

    archive_size = zip_path.stat().st_size
    if archive_size > cfg.max_upload_bytes:
        raise ArchiveSecurityError(
            "ARCHIVE_TOO_LARGE",
            f"Archive size ({archive_size} bytes) exceeds maximum ({cfg.max_upload_bytes} bytes).",
        )

    if not zipfile.is_zipfile(zip_path):
        raise ArchiveSecurityError("INVALID_ARCHIVE", "Uploaded file is not a valid ZIP archive.")

    dest_dir.mkdir(parents=True, exist_ok=True)
    resolved_root = dest_dir.resolve()

    extracted_files = 0
    total_written = 0

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            file_infos = [info for info in infos if not info.is_dir()]
            if len(file_infos) > cfg.max_files:
                raise ArchiveSecurityError(
                    "TOO_MANY_FILES",
                    f"Archive contains {len(file_infos)} files, exceeding limit {cfg.max_files}.",
                )

            declared_total = sum(max(info.file_size, 0) for info in file_infos)
            if declared_total > cfg.max_extracted_bytes:
                raise ArchiveSecurityError(
                    "ARCHIVE_BOMB_DETECTED",
                    "Declared uncompressed archive size exceeds maximum allowed limit.",
                )

            for info in infos:
                if _is_symlink_info(info):
                    raise ArchiveSecurityError(
                        "SYMLINK_NOT_ALLOWED",
                        f"Symbolic link entry rejected: {info.filename}",
                    )

                target_path = _validate_member_path(info.filename, resolved_root)
                if info.is_dir():
                    target_path.mkdir(parents=True, exist_ok=True)
                    continue

                if info.file_size > 1_048_576:
                    ratio = info.file_size / max(info.compress_size, 1)
                    if ratio > cfg.max_compression_ratio:
                        raise ArchiveSecurityError(
                            "ARCHIVE_BOMB_DETECTED",
                            f"Suspicious compression ratio ({ratio:.1f}x) on {info.filename}.",
                        )

                target_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target_path.open("wb") as dst:
                    while True:
                        chunk = src.read(65_536)
                        if not chunk:
                            break
                        total_written += len(chunk)
                        if total_written > cfg.max_extracted_bytes:
                            raise ArchiveSecurityError(
                                "ARCHIVE_BOMB_DETECTED",
                                "Actual extracted byte count exceeded maximum allowed limit.",
                            )
                        dst.write(chunk)
                extracted_files += 1
    except zipfile.BadZipFile as exc:
        raise ArchiveSecurityError("INVALID_ARCHIVE", "Corrupted or invalid ZIP archive.") from exc

    unwrapped = _unwrap_single_root_folder(resolved_root)
    return ExtractedArchiveSummary(
        root_dir=resolved_root,
        extracted_files=extracted_files,
        total_extracted_bytes=total_written,
        unwrapped_root_folder=unwrapped,
    )
