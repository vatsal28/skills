#!/usr/bin/env python3
"""Safe cross-platform backup, exploit-zip staging, and OTA filler tool for Kindle.

Subcommands:
  - backup        Back up ``documents/`` (books & ``My Clippings.txt``) and optional
                  ``--extra`` folders to a timestamped PC backup folder with verification.
  - stage-zip     Safely extract a downloaded exploit zip to a temp directory first
                  (blocking zip-slip & symlinks), copy ALL files including hidden
                  dotfiles (e.g. ``.active_content_sandbox``) to the Kindle, and print
                  a verification manifest. Supports ``--dry-run``.
  - fill-storage  Create safe reversible dummy filler files in ``<kindle>/.ota_filler/``
                  to block background OTA downloads (refuses non-Kindle/system paths).
  - clean-filler  Remove ``<kindle>/.ota_filler/`` and reclaim storage space.

Requires Python 3.8+ standard library only (zero external dependencies).
"""

from __future__ import annotations

import argparse
import datetime
import errno
import json
import os
import platform
import re
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


EXIT_OK = 0
EXIT_ERROR = 1

FILLER_DIR_NAME = ".ota_filler"
WRITE_BUFFER_BYTES = 1024 * 1024  # 1 MiB write buffer
MAX_KINDLE_VOLUME_BYTES = 64 * (1024 ** 3)  # 64 GiB (largest Kindle ever made is 64 GB)


class KindleSafetyError(Exception):
    """Raised when a path or archive fails safety validation."""


def _normalize_input_path(raw_path: str) -> Path:
    """Normalize user path, converting bare Windows drive letters like 'E:' to 'E:\\'."""
    cleaned = raw_path.strip()
    if platform.system() == "Windows" and re.fullmatch(r"[A-Za-z]:", cleaned):
        cleaned = cleaned + "\\"
    return Path(cleaned).expanduser().resolve()


def is_within_directory(base: Path, target: Path) -> bool:
    """Return True if *target* resolves inside *base* (Python 3.8+ compatible)."""
    try:
        base_str = os.path.normcase(str(base.resolve()))
        target_str = os.path.normcase(str(target.resolve()))
        return os.path.commonpath([base_str, target_str]) == base_str
    except (ValueError, OSError):
        return False


def _is_forbidden_system_path(path: Path) -> Tuple[bool, str]:
    """Check whether *path* is an obvious host system root, home directory, or OS directory."""
    resolved = path.resolve()
    resolved_str = str(resolved)

    # POSIX root or common top-level system dirs
    if resolved_str in ("/", "/bin", "/etc", "/home", "/System", "/Users", "/usr", "/var"):
        return True, f"'{resolved_str}' is a protected host system directory."

    # Windows system drive root (e.g. C:\) or Windows dir
    sys_drive = os.environ.get("SystemDrive", "C:").upper()
    norm_win = resolved_str.rstrip("\\/").upper()
    if platform.system() == "Windows":
        if norm_win == sys_drive or norm_win == "C:":
            return True, f"'{resolved_str}' is the Windows system drive root."

    # User home directory
    try:
        home_resolved = Path.home().resolve()
        if resolved == home_resolved:
            return True, f"'{resolved_str}' is your user home directory."
    except OSError:
        pass

    # Presence of host OS directory markers
    os_markers = [
        ("Windows/System32", resolved / "Windows" / "System32"),
        ("Program Files", resolved / "Program Files"),
        ("System/Library/CoreServices", resolved / "System" / "Library" / "CoreServices"),
        ("etc/passwd", resolved / "etc" / "passwd"),
        ("usr/bin", resolved / "usr" / "bin"),
    ]
    for label, marker in os_markers:
        try:
            if marker.exists():
                return True, f"'{resolved_str}' contains host OS marker '{label}'."
        except OSError:
            continue

    return False, ""


def validate_kindle_mount(kindle_path: Path) -> Tuple[Path, List[str]]:
    """Validate that *kindle_path* exists and looks like a mounted Kindle root.

    Raises ``KindleSafetyError`` if *kindle_path* is missing, is a system drive/directory,
    or lacks recognizable Kindle filesystem markers.
    """
    if not kindle_path.exists():
        raise KindleSafetyError(f"Kindle path does not exist: {kindle_path}")
    if not kindle_path.is_dir():
        raise KindleSafetyError(f"Kindle path is not a directory: {kindle_path}")

    is_forbidden, reason = _is_forbidden_system_path(kindle_path)
    if is_forbidden:
        raise KindleSafetyError(
            f"Refusing to operate on non-Kindle path: {reason}"
        )

    matched: List[str] = []
    has_version_txt = (kindle_path / "system" / "version.txt").is_file()
    has_documents = (kindle_path / "documents").is_dir()
    has_system = (kindle_path / "system").is_dir()
    has_audible = (kindle_path / "audible").is_dir()
    has_fonts = (kindle_path / "fonts").is_dir()
    has_sandbox = (kindle_path / ".active_content_sandbox").is_dir()
    has_clippings = (kindle_path / "documents" / "My Clippings.txt").is_file()

    if has_version_txt:
        matched.append("system/version.txt")
    if has_documents:
        matched.append("documents/")
    if has_system:
        matched.append("system/")
    if has_audible:
        matched.append("audible/")
    if has_fonts:
        matched.append("fonts/")
    if has_sandbox:
        matched.append(".active_content_sandbox/")
    if has_clippings:
        matched.append("documents/My Clippings.txt")

    valid = has_version_txt or (
        has_documents and (has_system or has_audible or has_fonts or has_sandbox or has_clippings)
    )
    if not valid:
        raise KindleSafetyError(
            f"Refusing to operate on '{kindle_path}': it does not look like a mounted Kindle root. "
            "Expected 'system/version.txt' or 'documents/' alongside 'system/', 'audible/', "
            "'fonts/', or 'documents/My Clippings.txt'."
        )

    return kindle_path, matched


def _get_host_system_root() -> Path:
    """Return the host OS system drive root ('C:\\' on Windows, '/' on POSIX)."""
    if platform.system() == "Windows":
        sys_drive = os.environ.get("SystemDrive", "C:").rstrip("\\/")
        return Path(f"{sys_drive}\\")
    return Path("/")


def validate_kindle_volume(
    kindle_path: Path,
    require_version_txt: bool = False,
) -> Tuple[Path, List[str]]:
    """Strict volume-level safety validation for write operations on a Kindle mount.

    Enforces ALL of the following before allowing any write (`stage-zip`,
    `fill-storage`, `clean-filler`):
    1. Standard Kindle filesystem markers (`validate_kindle_mount`).
    2. Optional `system/version.txt` file presence (required for `fill-storage`).
    3. `os.path.ismount(resolved)` must be True (must be an actual mountpoint root,
       never a local directory or backup copy on the host disk).
    4. `os.stat(resolved).st_dev` must differ from BOTH `Path.home()` and the host
       system root (`C:\\` or `/`).
    5. Total volume capacity via `shutil.disk_usage(resolved).total` must not exceed
       64 GiB (`MAX_KINDLE_VOLUME_BYTES`).
    """
    resolved, matched = validate_kindle_mount(kindle_path)

    if require_version_txt and not (resolved / "system" / "version.txt").is_file():
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': 'system/version.txt' is required "
            "for storage-filling operations on USB Mass Storage Kindles."
        )

    if not os.path.ismount(str(resolved)):
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': path is not an independent mounted volume "
            "root (os.path.ismount is False). Point --kindle at the actual Kindle USB mount "
            "(e.g. E:\\, /Volumes/Kindle, or /media/<user>/Kindle), never a local folder."
        )

    try:
        target_dev = os.stat(resolved).st_dev
        home_dev = os.stat(Path.home().resolve()).st_dev
        sys_dev = os.stat(_get_host_system_root()).st_dev
    except OSError as exc:
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': could not verify filesystem device ID: {exc}"
        )

    if target_dev == sys_dev or target_dev == home_dev:
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': target resides on the same filesystem "
            f"device as the host OS or home directory (st_dev={target_dev})."
        )

    try:
        usage = shutil.disk_usage(resolved)
    except OSError as exc:
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': could not query volume size: {exc}"
        )

    if usage.total > MAX_KINDLE_VOLUME_BYTES:
        total_gib = round(usage.total / (1024 ** 3), 1)
        raise KindleSafetyError(
            f"Refusing to operate on '{resolved}': volume size ({total_gib} GiB) exceeds the "
            "64 GiB maximum Kindle capacity limit. Verify --kindle points to a Kindle USB drive."
        )

    return resolved, matched


def _has_hidden_segment(rel_posix_path: str) -> bool:
    """Return True if any path segment starts with a dot (e.g. '.active_content_sandbox')."""
    parts = [p for p in rel_posix_path.split("/") if p and p != "."]
    return any(part.startswith(".") for part in parts)


def _walk_files(base_dir: Path) -> Dict[str, int]:
    """Walk *base_dir* and return a mapping of relative POSIX path -> byte size for all files."""
    files_map: Dict[str, int] = {}
    if not base_dir.is_dir():
        return files_map
    for root, dirs, files in os.walk(base_dir):
        dirs.sort()
        files.sort()
        root_path = Path(root)
        for fname in files:
            fpath = root_path / fname
            rel = fpath.relative_to(base_dir).as_posix()
            files_map[rel] = fpath.stat().st_size
    return files_map


def _copy_tree_all(src_dir: Path, dst_dir: Path) -> Tuple[int, int]:
    """Recursively copy *src_dir* into *dst_dir*, preserving hidden dotfiles and empty dirs."""
    file_count = 0
    total_bytes = 0
    dst_dir.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src_dir):
        dirs.sort()
        files.sort()
        rel_root = Path(root).relative_to(src_dir)
        target_root = dst_dir / rel_root
        target_root.mkdir(parents=True, exist_ok=True)
        for dname in dirs:
            (target_root / dname).mkdir(parents=True, exist_ok=True)
        for fname in files:
            src_file = Path(root) / fname
            dst_file = target_root / fname
            shutil.copy2(src_file, dst_file)
            file_count += 1
            total_bytes += src_file.stat().st_size
    return file_count, total_bytes


def _create_timestamped_dir(base_dir: Path) -> Path:
    """Create a unique timestamped directory inside *base_dir*."""
    base_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = base_dir / stamp
    suffix = 1
    while candidate.exists():
        candidate = base_dir / f"{stamp}-{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def cmd_backup(
    kindle_arg: str,
    dest_arg: Optional[str] = None,
    extras: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Back up ``documents/`` and optional ``--extra`` folders from Kindle with verification."""
    kindle_path, markers = validate_kindle_mount(_normalize_input_path(kindle_arg))

    if dest_arg:
        base_dest = _normalize_input_path(dest_arg)
    else:
        base_dest = (Path.home() / "kindle-backups").resolve()

    # Safety: refuse backing up the Kindle onto itself
    if is_within_directory(kindle_path, base_dest):
        raise KindleSafetyError(
            f"Backup destination '{base_dest}' cannot be inside the Kindle mount '{kindle_path}'."
        )

    # Determine folders to back up
    folders_to_backup: List[str] = []
    if (kindle_path / "documents").is_dir():
        folders_to_backup.append("documents")
    else:
        raise KindleSafetyError(
            f"Expected 'documents/' directory not found on Kindle at '{kindle_path}'."
        )

    for raw_extra in extras or []:
        cleaned_extra = raw_extra.strip().replace("\\", "/").strip("/")
        if not cleaned_extra:
            continue
        if cleaned_extra.startswith("/") or ".." in cleaned_extra.split("/"):
            raise KindleSafetyError(
                f"Invalid --extra folder '{raw_extra}': must be a safe relative path inside the Kindle."
            )
        extra_src = (kindle_path / cleaned_extra).resolve()
        if not is_within_directory(kindle_path, extra_src):
            raise KindleSafetyError(
                f"Invalid --extra folder '{raw_extra}': escapes Kindle root."
            )
        if not extra_src.exists():
            raise KindleSafetyError(
                f"Requested --extra path does not exist on Kindle: {extra_src}"
            )
        if cleaned_extra not in folders_to_backup:
            folders_to_backup.append(cleaned_extra)

    backup_dir = _create_timestamped_dir(base_dest)

    expected_files: Dict[str, int] = {}
    verified_files: Dict[str, int] = {}
    folder_reports: List[Dict[str, Any]] = []

    for rel_folder in folders_to_backup:
        src_item = kindle_path / rel_folder
        dst_item = backup_dir / rel_folder

        if src_item.is_dir():
            src_map = _walk_files(src_item)
            _copy_tree_all(src_item, dst_item)
            dst_map = _walk_files(dst_item)

            if src_map != dst_map:
                raise RuntimeError(
                    f"Backup verification FAILED for '{rel_folder}': "
                    f"expected {len(src_map)} files ({sum(src_map.values())} bytes), "
                    f"found {len(dst_map)} files ({sum(dst_map.values())} bytes)."
                )
            for rel_f, sz in src_map.items():
                key = f"{rel_folder}/{rel_f}"
                expected_files[key] = sz
                verified_files[key] = dst_map[rel_f]

            folder_reports.append(
                {
                    "folder": rel_folder,
                    "file_count": len(dst_map),
                    "total_bytes": sum(dst_map.values()),
                    "verified": True,
                }
            )
        else:
            # Single file passed via --extra
            dst_item.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_item, dst_item)
            src_sz = src_item.stat().st_size
            dst_sz = dst_item.stat().st_size
            if src_sz != dst_sz:
                raise RuntimeError(
                    f"Backup verification FAILED for file '{rel_folder}': "
                    f"expected {src_sz} bytes, copied {dst_sz} bytes."
                )
            expected_files[rel_folder] = src_sz
            verified_files[rel_folder] = dst_sz
            folder_reports.append(
                {
                    "folder": rel_folder,
                    "file_count": 1,
                    "total_bytes": dst_sz,
                    "verified": True,
                }
            )

    # Record firmware version text in manifest if available
    version_text: Optional[str] = None
    version_file = kindle_path / "system" / "version.txt"
    if version_file.is_file():
        try:
            version_text = version_file.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            version_text = None

    clippings_key = "documents/My Clippings.txt"
    clippings_backed_up = clippings_key in verified_files
    clippings_bytes = verified_files.get(clippings_key, 0)

    total_files = len(verified_files)
    total_bytes = sum(verified_files.values())

    result: Dict[str, Any] = {
        "action": "backup",
        "kindle_path": str(kindle_path),
        "kindle_markers": markers,
        "backup_dir": str(backup_dir),
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "version_txt": version_text,
        "folders": folder_reports,
        "file_count": total_files,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "my_clippings_backed_up": clippings_backed_up,
        "my_clippings_bytes": clippings_bytes,
        "verified": (expected_files == verified_files),
    }

    manifest_path = backup_dir / "backup_manifest.json"
    manifest_payload = dict(result)
    manifest_payload["files"] = verified_files
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
    result["manifest_path"] = str(manifest_path)

    return result


def _validate_zip_member(info: zipfile.ZipInfo, extract_root: Path) -> Path:
    """Validate a single zip archive member against zip-slip, absolute paths, and symlinks."""
    raw_name = info.filename
    if not raw_name or "\x00" in raw_name:
        raise KindleSafetyError(f"Unsafe zip entry name: {raw_name!r}")

    # Reject symlinks encoded in Unix external attributes
    unix_mode = info.external_attr >> 16
    if stat.S_ISLNK(unix_mode):
        raise KindleSafetyError(
            f"Refusing zip archive containing symbolic link entry: '{raw_name}'"
        )

    # Normalize backslashes to forward slashes to catch Windows-style traversal on any OS
    normalized = raw_name.replace("\\", "/")

    # Reject absolute paths or Windows drive prefixes (e.g. C:/foo or /etc/passwd)
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise KindleSafetyError(
            f"Zip-slip protection blocked absolute path in archive: '{raw_name}'"
        )

    parts = [p for p in normalized.split("/") if p]
    if any(part == ".." for part in parts):
        raise KindleSafetyError(
            f"Zip-slip protection blocked path traversal ('..') in archive: '{raw_name}'"
        )

    target = extract_root.joinpath(*parts)
    if not is_within_directory(extract_root, target):
        raise KindleSafetyError(
            f"Zip-slip protection blocked entry escaping extraction directory: '{raw_name}'"
        )

    return target


def _safe_extract_zip(zip_path: Path, extract_root: Path) -> List[str]:
    """Validate all entries in *zip_path* and safely extract them into *extract_root*."""
    if not zip_path.is_file():
        raise KindleSafetyError(f"Zip file does not exist: {zip_path}")
    if not zipfile.is_zipfile(zip_path):
        raise KindleSafetyError(f"File is not a valid zip archive: {zip_path}")

    extracted_entries: List[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if not infos:
            raise KindleSafetyError(f"Zip archive is empty: {zip_path}")

        # Pass 1: validate EVERY member BEFORE writing anything to disk
        validated_targets: List[Tuple[zipfile.ZipInfo, Path]] = []
        for info in infos:
            target = _validate_zip_member(info, extract_root)
            validated_targets.append((info, target))

        # Pass 2: safely extract validated entries into temp extract_root
        for info, target in validated_targets:
            if info.is_dir() or info.filename.endswith("/") or info.filename.endswith("\\"):
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src_stream, open(target, "wb") as dst_stream:
                    shutil.copyfileobj(src_stream, dst_stream)
                extracted_entries.append(target.relative_to(extract_root).as_posix())

    return sorted(extracted_entries)


def cmd_stage_zip(
    zip_arg: str,
    kindle_arg: str,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Safely extract *zip_arg* to a temp dir first, then copy all files to Kindle."""
    zip_path = _normalize_input_path(zip_arg)
    kindle_path, markers = validate_kindle_volume(
        _normalize_input_path(kindle_arg),
        require_version_txt=False,
    )

    with tempfile.TemporaryDirectory(prefix="kindle_stage_") as tmp_dir_str:
        extract_root = Path(tmp_dir_str).resolve()
        _safe_extract_zip(zip_path, extract_root)

        staged_files: List[Dict[str, Any]] = []
        hidden_files: List[str] = []
        empty_dirs: List[str] = []
        total_bytes = 0

        for root, dirs, files in os.walk(extract_root):
            dirs.sort()
            files.sort()
            root_path = Path(root)
            rel_dir = root_path.relative_to(extract_root)

            # Track directories (including hidden dot-directories and empty directories)
            for dname in dirs:
                rel_sub = (rel_dir / dname).as_posix()
                target_dir = kindle_path / rel_dir / dname
                if not is_within_directory(kindle_path, target_dir):
                    raise KindleSafetyError(f"Blocked directory escaping Kindle root: '{rel_sub}'")
                if not dry_run:
                    target_dir.mkdir(parents=True, exist_ok=True)
                if not any((root_path / dname).iterdir()):
                    empty_dirs.append(rel_sub)

            for fname in files:
                src_file = root_path / fname
                rel_file_posix = src_file.relative_to(extract_root).as_posix()
                dst_file = kindle_path / src_file.relative_to(extract_root)

                if not is_within_directory(kindle_path, dst_file):
                    raise KindleSafetyError(
                        f"Blocked file escaping Kindle root: '{rel_file_posix}'"
                    )

                src_size = src_file.stat().st_size
                would_overwrite = dst_file.exists()
                is_hidden = _has_hidden_segment(rel_file_posix)

                if not dry_run:
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dst_file)
                    if not dst_file.is_file():
                        raise RuntimeError(
                            f"Verification failed: staged file missing on Kindle: {dst_file}"
                        )
                    dst_size = dst_file.stat().st_size
                    if dst_size != src_size:
                        raise RuntimeError(
                            f"Verification failed for '{rel_file_posix}': "
                            f"expected {src_size} bytes, got {dst_size} bytes."
                        )

                total_bytes += src_size
                if is_hidden:
                    hidden_files.append(rel_file_posix)

                staged_files.append(
                    {
                        "relative_path": rel_file_posix,
                        "destination": str(dst_file),
                        "size_bytes": src_size,
                        "hidden": is_hidden,
                        "overwrote_existing": would_overwrite,
                        "verified": not dry_run,
                    }
                )

    return {
        "action": "stage-zip",
        "dry_run": dry_run,
        "zip_path": str(zip_path),
        "kindle_path": str(kindle_path),
        "kindle_markers": markers,
        "file_count": len(staged_files),
        "hidden_file_count": len(hidden_files),
        "hidden_files": hidden_files,
        "empty_dirs": empty_dirs,
        "total_bytes": total_bytes,
        "manifest": staged_files,
        "verified": not dry_run,
    }


def cmd_fill_storage(
    kindle_arg: str,
    leave_mb: int = 75,
    chunk_mb: int = 50,
    max_fill_mb: Optional[int] = None,
) -> Dict[str, Any]:
    """Create reversible dummy filler files in ``<kindle>/.ota_filler/``."""
    if leave_mb < 0:
        raise KindleSafetyError("--leave-mb must be >= 0.")
    if chunk_mb <= 0:
        raise KindleSafetyError("--chunk-mb must be > 0.")
    if max_fill_mb is not None and max_fill_mb < 0:
        raise KindleSafetyError("--max-fill-mb must be >= 0.")

    kindle_path, markers = validate_kindle_volume(
        _normalize_input_path(kindle_arg),
        require_version_txt=True,
    )

    mb = 1024 * 1024
    usage_before = shutil.disk_usage(kindle_path)
    leave_bytes = leave_mb * mb
    volume_cap_bytes = min(usage_before.total, MAX_KINDLE_VOLUME_BYTES)
    effective_cap_bytes = volume_cap_bytes
    if max_fill_mb is not None:
        effective_cap_bytes = min(effective_cap_bytes, max_fill_mb * mb)
    target_fill_bytes = min(max(0, usage_before.free - leave_bytes), effective_cap_bytes)

    filler_dir = kindle_path / FILLER_DIR_NAME
    created_files: List[Dict[str, Any]] = []
    bytes_written = 0
    stopped_on_enospc = False

    if target_fill_bytes > 0:
        filler_dir.mkdir(parents=True, exist_ok=True)
        readme = filler_dir / "README.txt"
        if not readme.exists():
            readme.write_text(
                "These reversible dummy files were created by backup_and_stage.py fill-storage\n"
                "to prevent background Kindle OTA firmware downloads.\n"
                "Remove safely with: python backup_and_stage.py clean-filler --kindle <path>\n",
                encoding="utf-8",
            )

        # Find next unused filler index so repeated runs don't overwrite existing filler files
        existing_indices: List[int] = []
        for entry in filler_dir.iterdir():
            m = re.fullmatch(r"filler_(\d+)\.bin", entry.name)
            if m:
                existing_indices.append(int(m.group(1)))
        file_index = (max(existing_indices) + 1) if existing_indices else 1

        chunk_bytes = chunk_mb * mb
        zero_buf = b"\x00" * WRITE_BUFFER_BYTES
        remaining = target_fill_bytes

        while remaining > 0:
            this_file_target = min(chunk_bytes, remaining)
            fpath = filler_dir / f"filler_{file_index:04d}.bin"
            file_written = 0
            try:
                with open(fpath, "wb") as fh:
                    while file_written < this_file_target:
                        step = min(WRITE_BUFFER_BYTES, this_file_target - file_written)
                        fh.write(zero_buf if step == WRITE_BUFFER_BYTES else (b"\x00" * step))
                        file_written += step
            except OSError as exc:
                if exc.errno == errno.ENOSPC:
                    stopped_on_enospc = True
                    if file_written > 0:
                        bytes_written += file_written
                        created_files.append({"name": fpath.name, "size_bytes": file_written})
                    break
                raise

            bytes_written += file_written
            remaining -= file_written
            created_files.append({"name": fpath.name, "size_bytes": file_written})
            file_index += 1

    usage_after = shutil.disk_usage(kindle_path)
    return {
        "action": "fill-storage",
        "kindle_path": str(kindle_path),
        "kindle_markers": markers,
        "filler_dir": str(filler_dir),
        "leave_mb_requested": leave_mb,
        "free_mb_before": round(usage_before.free / mb, 1),
        "free_mb_after": round(usage_after.free / mb, 1),
        "bytes_written": bytes_written,
        "mb_written": round(bytes_written / mb, 2),
        "files_created": created_files,
        "stopped_on_enospc": stopped_on_enospc,
    }


def cmd_clean_filler(kindle_arg: str) -> Dict[str, Any]:
    """Remove ``<kindle>/.ota_filler/`` and reclaim disk space."""
    kindle_path, markers = validate_kindle_volume(
        _normalize_input_path(kindle_arg),
        require_version_txt=False,
    )
    filler_dir = kindle_path / FILLER_DIR_NAME
    mb = 1024 * 1024

    if not filler_dir.exists():
        usage = shutil.disk_usage(kindle_path)
        return {
            "action": "clean-filler",
            "kindle_path": str(kindle_path),
            "kindle_markers": markers,
            "filler_dir": str(filler_dir),
            "found": False,
            "files_removed": 0,
            "bytes_reclaimed": 0,
            "mb_reclaimed": 0.0,
            "free_mb_after": round(usage.free / mb, 1),
        }

    # Double-check filler_dir is strictly inside kindle_path and named .ota_filler
    if filler_dir.name != FILLER_DIR_NAME or not is_within_directory(kindle_path, filler_dir):
        raise KindleSafetyError(f"Refusing unexpected filler directory path: {filler_dir}")

    files_removed = 0
    bytes_reclaimed = 0
    for root, _dirs, files in os.walk(filler_dir):
        for fname in files:
            fpath = Path(root) / fname
            files_removed += 1
            try:
                bytes_reclaimed += fpath.stat().st_size
            except OSError:
                continue

    shutil.rmtree(filler_dir)
    usage_after = shutil.disk_usage(kindle_path)

    return {
        "action": "clean-filler",
        "kindle_path": str(kindle_path),
        "kindle_markers": markers,
        "filler_dir": str(filler_dir),
        "found": True,
        "files_removed": files_removed,
        "bytes_reclaimed": bytes_reclaimed,
        "mb_reclaimed": round(bytes_reclaimed / mb, 2),
        "free_mb_after": round(usage_after.free / mb, 1),
    }


def _format_human_result(result: Dict[str, Any]) -> str:
    """Format any subcommand result dictionary for human-readable terminal output."""
    action = result.get("action")
    lines: List[str] = []

    if action == "backup":
        lines.append("=== Kindle Backup Complete ===")
        lines.append(f"Source Kindle : {result['kindle_path']}")
        lines.append(f"Backup Folder : {result['backup_dir']}")
        lines.append(
            f"Verified      : {'YES' if result['verified'] else 'NO'} "
            f"({result['file_count']} files, {result['total_mb']} MB / {result['total_bytes']} bytes)"
        )
        clip = (
            f"Yes ({result['my_clippings_bytes']} bytes)"
            if result["my_clippings_backed_up"]
            else "Not present"
        )
        lines.append(f"My Clippings  : {clip}")
        lines.append("Backed-up Items:")
        for f in result["folders"]:
            lines.append(
                f"  - {f['folder']}: {f['file_count']} files ({f['total_bytes']} bytes)"
            )
        lines.append(f"Manifest      : {result['manifest_path']}")

    elif action == "stage-zip":
        mode_tag = "DRY-RUN (no files copied)" if result["dry_run"] else "VERIFIED"
        lines.append(f"=== Kindle Zip Staging [{mode_tag}] ===")
        lines.append(f"Archive       : {result['zip_path']}")
        lines.append(f"Target Kindle : {result['kindle_path']}")
        lines.append(
            f"Files         : {result['file_count']} total "
            f"({result['hidden_file_count']} hidden/dotfile paths, {result['total_bytes']} bytes)"
        )
        if result["hidden_files"]:
            lines.append("Hidden Dotfiles/Dot-Directories Included:")
            for hf in result["hidden_files"]:
                lines.append(f"  - [HIDDEN] {hf}")
        lines.append("Manifest:")
        for item in result["manifest"]:
            flags: List[str] = []
            if item["hidden"]:
                flags.append("hidden")
            if item["overwrote_existing"]:
                flags.append("would-overwrite" if result["dry_run"] else "overwrote")
            flag_str = f" [{', '.join(flags)}]" if flags else ""
            lines.append(f"  - {item['relative_path']} ({item['size_bytes']} bytes){flag_str}")

    elif action == "fill-storage":
        lines.append("=== Kindle OTA Storage Filler ===")
        lines.append(f"Target Kindle : {result['kindle_path']}")
        lines.append(f"Filler Dir    : {result['filler_dir']}")
        lines.append(
            f"Space Written : {result['mb_written']} MB across {len(result['files_created'])} file(s)"
        )
        lines.append(
            f"Free Space    : {result['free_mb_before']} MB -> {result['free_mb_after']} MB "
            f"(target leave: {result['leave_mb_requested']} MB)"
        )
        if not result["files_created"]:
            lines.append("Note          : Free space was already at or below --leave-mb; no filler needed.")
        if result["stopped_on_enospc"]:
            lines.append("Note          : Stopped cleanly on ENOSPC (filesystem full).")

    elif action == "clean-filler":
        lines.append("=== Kindle OTA Filler Cleanup ===")
        lines.append(f"Target Kindle : {result['kindle_path']}")
        if not result["found"]:
            lines.append("Status        : No .ota_filler/ directory found (already clean).")
        else:
            lines.append(
                f"Removed       : {result['files_removed']} file(s), "
                f"{result['mb_reclaimed']} MB reclaimed"
            )
        lines.append(f"Free Space    : {result['free_mb_after']} MB")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="backup_and_stage.py",
        description=(
            "Cross-platform helper to back up Kindle documents, safely stage exploit zips "
            "(preserving hidden dotfiles and blocking zip-slip), and manage reversible OTA "
            "storage filler files."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # backup
    p_backup = subparsers.add_parser(
        "backup",
        help="Back up documents/ (books & My Clippings.txt) and optional --extra folders.",
    )
    p_backup.add_argument("--kindle", required=True, help="Path to the mounted Kindle root.")
    p_backup.add_argument(
        "--dest",
        default=None,
        help="Optional parent directory for the timestamped backup (default: ~/kindle-backups).",
    )
    p_backup.add_argument(
        "--extra",
        action="append",
        default=[],
        help="Optional extra relative folder or file inside the Kindle to back up (repeatable).",
    )
    p_backup.add_argument("--json", action="store_true", help="Print JSON output.")

    # stage-zip
    p_stage = subparsers.add_parser(
        "stage-zip",
        help="Safely extract a zip to a temp dir first and copy all files (incl. dotfiles) to Kindle.",
    )
    p_stage.add_argument("--zip", dest="zip_path", required=True, help="Path to the exploit zip archive.")
    p_stage.add_argument("--kindle", required=True, help="Path to the mounted Kindle root.")
    p_stage.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and list files to be staged without modifying the Kindle.",
    )
    p_stage.add_argument("--json", action="store_true", help="Print JSON output.")

    # fill-storage
    p_fill = subparsers.add_parser(
        "fill-storage",
        help="Create safe reversible dummy files inside <kindle>/.ota_filler/ to block OTA updates.",
    )
    p_fill.add_argument("--kindle", required=True, help="Path to the mounted Kindle root.")
    p_fill.add_argument(
        "--leave-mb",
        type=int,
        default=75,
        help="Megabytes of free space to leave available on the Kindle (default: 75; recommended 50-90 MB to block OTA downloads).",
    )
    p_fill.add_argument(
        "--chunk-mb",
        type=int,
        default=50,
        help="Maximum size in MB per filler file (default: 50).",
    )
    p_fill.add_argument(
        "--max-fill-mb",
        type=int,
        default=None,
        help="Optional safety cap on maximum MB to write in one run.",
    )
    p_fill.add_argument("--json", action="store_true", help="Print JSON output.")

    # clean-filler
    p_clean = subparsers.add_parser(
        "clean-filler",
        help="Remove <kindle>/.ota_filler/ and reclaim space.",
    )
    p_clean.add_argument("--kindle", required=True, help="Path to the mounted Kindle root.")
    p_clean.add_argument("--json", action="store_true", help="Print JSON output.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    as_json = bool(getattr(args, "json", False))

    try:
        if args.command == "backup":
            result = cmd_backup(
                kindle_arg=args.kindle,
                dest_arg=args.dest,
                extras=args.extra,
            )
        elif args.command == "stage-zip":
            result = cmd_stage_zip(
                zip_arg=args.zip_path,
                kindle_arg=args.kindle,
                dry_run=args.dry_run,
            )
        elif args.command == "fill-storage":
            result = cmd_fill_storage(
                kindle_arg=args.kindle,
                leave_mb=args.leave_mb,
                chunk_mb=args.chunk_mb,
                max_fill_mb=args.max_fill_mb,
            )
        elif args.command == "clean-filler":
            result = cmd_clean_filler(kindle_arg=args.kindle)
        else:
            raise KindleSafetyError(f"Unknown subcommand: {args.command}")

        if as_json:
            print(json.dumps(result, indent=2))
        else:
            print(_format_human_result(result))
        return EXIT_OK

    except (KindleSafetyError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        if as_json:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
