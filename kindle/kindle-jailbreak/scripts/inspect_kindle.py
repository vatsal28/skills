#!/usr/bin/env python3
"""Read-only inspector for connected Amazon Kindle devices.

Auto-discovers connected Kindle USB Mass Storage mounts across Windows, macOS,
and Linux, parses firmware version information from ``system/version.txt``,
checks storage capacity, inventories existing jailbreak/mod markers, and
detects MTP-only Kindle devices when no Mass Storage mount is present.

This script is strictly read-only and NEVER modifies any files on the Kindle.
Requires Python 3.8+ standard library only (zero external dependencies).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import string
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


EXIT_OK = 0
EXIT_NOT_FOUND = 1
EXIT_ERROR = 2

AMAZON_USB_VENDOR_ID = "1949"

# Known markers on a Kindle root filesystem.
JAILBREAK_MARKERS: List[Tuple[str, str, str]] = [
    # (relative_path, category, description)
    ("documents/JAILBROKEN.txt", "jailbreak", "Jailbreak confirmation marker file"),
    ("winterbreak2", "jailbreak", "WinterBreak2 directory"),
    ("koreader", "mod", "KOReader installation directory"),
    ("extensions", "mod", "KUAL / Kindle extensions directory"),
    (".active_content_sandbox", "staged_payload", "Staged active content exploit sandbox (hidden dot-directory)"),
    ("libkh", "mod", "Kindle hacks shared library directory (libkh)"),
    ("mrpackages", "mod", "MobileRead Package Installer (MRPI) staging directory"),
    ("MKK", "mod", "Mobileread Kindlet Kit (MKK) directory"),
    ("linkss", "mod", "Screensaver hack directory (linkss)"),
    ("usbnet", "mod", "USBNetwork hack directory (usbnet)"),
    (".ota_filler", "ota_protection", "Reversible OTA storage filler directory"),
]


def _is_obvious_host_os_root(path: Path) -> bool:
    """Return True if *path* looks like a host operating system root or home dir."""
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path

    # Root of POSIX filesystem
    if str(resolved) == "/":
        return True

    # Windows system drive root (typically C:\)
    sys_drive = os.environ.get("SystemDrive", "C:").upper()
    if platform.system() == "Windows":
        norm = str(resolved).rstrip("\\/").upper()
        if norm == sys_drive:
            return True

    # User home directory
    try:
        if resolved == Path.home().resolve():
            return True
    except OSError:
        pass

    # OS markers that will never exist on a Kindle USB drive
    os_markers = [
        resolved / "Windows" / "System32",
        resolved / "Program Files",
        resolved / "System" / "Library" / "CoreServices",
        resolved / "etc" / "passwd",
        resolved / "usr" / "bin",
    ]
    for marker in os_markers:
        try:
            if marker.exists():
                return True
        except OSError:
            continue

    return False


def is_kindle_mount(path: Path) -> Tuple[bool, List[str]]:
    """Determine whether *path* looks like a mounted Kindle USB filesystem.

    Returns ``(is_kindle, matched_markers)``.
    """
    try:
        if not path.exists() or not path.is_dir():
            return False, []
    except OSError:
        return False, []

    if _is_obvious_host_os_root(path):
        return False, []

    matched: List[str] = []

    def _exists(rel: str, expect_dir: Optional[bool] = None) -> bool:
        target = path / rel
        try:
            if not target.exists():
                return False
            if expect_dir is True:
                return target.is_dir()
            if expect_dir is False:
                return target.is_file()
            return True
        except OSError:
            return False

    has_version_txt = _exists("system/version.txt", expect_dir=False)
    has_documents = _exists("documents", expect_dir=True)
    has_system_dir = _exists("system", expect_dir=True)
    has_audible = _exists("audible", expect_dir=True)
    has_fonts = _exists("fonts", expect_dir=True)
    has_sandbox = _exists(".active_content_sandbox", expect_dir=True)
    has_clippings = _exists("documents/My Clippings.txt", expect_dir=False)

    if has_version_txt:
        matched.append("system/version.txt")
    if has_documents:
        matched.append("documents/")
    if has_system_dir:
        matched.append("system/")
    if has_audible:
        matched.append("audible/")
    if has_fonts:
        matched.append("fonts/")
    if has_sandbox:
        matched.append(".active_content_sandbox/")
    if has_clippings:
        matched.append("documents/My Clippings.txt")

    if has_version_txt:
        return True, matched
    if has_documents and (has_system_dir or has_audible or has_fonts or has_sandbox or has_clippings):
        return True, matched

    return False, matched


def _get_windows_candidate_drives() -> List[Path]:
    """Return candidate Windows drive roots D:\\ through Z:\\ without triggering media popups."""
    candidates: List[Path] = []
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        # Suppress critical error popups (e.g., empty card reader drives)
        kernel32.SetErrorMode(0x0001)
        bitmask = kernel32.GetLogicalDrives()
        # Drive types: 2 = REMOVABLE, 3 = FIXED
        allowed_types = {2, 3}
        for idx, letter in enumerate(string.ascii_uppercase):
            if letter in ("A", "B", "C"):
                continue
            if bitmask & (1 << idx):
                root_str = f"{letter}:\\"
                drive_type = kernel32.GetDriveTypeW(root_str)
                if drive_type in allowed_types:
                    candidates.append(Path(root_str))
        return candidates
    except Exception:
        # Fallback if ctypes call is unavailable
        for letter in string.ascii_uppercase[3:]:
            root = Path(f"{letter}:\\")
            try:
                if root.exists():
                    candidates.append(root)
            except OSError:
                continue
        return candidates


def _get_macos_candidate_mounts() -> List[Path]:
    """Return candidate mount points under /Volumes on macOS, prioritizing Kindle*."""
    volumes = Path("/Volumes")
    if not volumes.is_dir():
        return []
    prioritized: List[Path] = []
    others: List[Path] = []
    try:
        for entry in sorted(volumes.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir() or entry.is_symlink():
                # Skip root symlink like /Volumes/Macintosh HD
                continue
            if entry.name.lower().startswith("kindle"):
                prioritized.append(entry)
            else:
                others.append(entry)
    except OSError:
        return []
    return prioritized + others


def _get_linux_candidate_mounts() -> List[Path]:
    """Return candidate mount points under /media, /run/media, and /mnt on Linux."""
    candidates: List[Path] = []
    seen = set()

    def _add_children(base: Path, depth: int) -> None:
        if not base.is_dir():
            return
        try:
            for entry in sorted(base.iterdir(), key=lambda p: p.name.lower()):
                if not entry.is_dir():
                    continue
                resolved_key = str(entry)
                if resolved_key not in seen:
                    seen.add(resolved_key)
                    candidates.append(entry)
                if depth > 1:
                    _add_children(entry, depth - 1)
        except OSError:
            return

    _add_children(Path("/media"), depth=2)
    _add_children(Path("/run/media"), depth=2)
    _add_children(Path("/mnt"), depth=1)

    # Prioritize mounts named Kindle*
    candidates.sort(key=lambda p: (0 if "kindle" in p.name.lower() else 1, p.name.lower()))
    return candidates


def discover_kindle_mounts(system_name: Optional[str] = None) -> List[Path]:
    """Auto-discover mounted Kindle USB Mass Storage drives for the current OS."""
    os_name = system_name or platform.system()
    if os_name == "Windows":
        candidates = _get_windows_candidate_drives()
    elif os_name == "Darwin":
        candidates = _get_macos_candidate_mounts()
    else:
        candidates = _get_linux_candidate_mounts()

    found: List[Path] = []
    for candidate in candidates:
        is_kindle, _ = is_kindle_mount(candidate)
        if is_kindle:
            found.append(candidate)
    return found


def parse_version_txt(content: str) -> Dict[str, Optional[str]]:
    """Parse ``system/version.txt`` content into firmware version and build metadata."""
    cleaned = content.strip()
    if not cleaned:
        return {
            "raw": "",
            "firmware_version": None,
            "build_info": None,
            "build_number": None,
        }

    first_line = cleaned.splitlines()[0].strip()

    # Match firmware strings like 5.16.2.1.1, 5.18.1, 5.16.21, 5.13.7
    fw_match = re.search(r"\b(\d+\.\d+(?:\.\d+){1,4})\b", cleaned)
    firmware_version = fw_match.group(1) if fw_match else None

    # Match parenthesized build info such as (4099860001) or (~~otaVersion~~)
    paren_match = re.search(r"\(([^)]+)\)", first_line)
    build_info = paren_match.group(1).strip() if paren_match else None

    # Extract numeric build ID if present
    num_build_match = re.search(r"\b(\d{6,})\b", build_info or cleaned)
    build_number = num_build_match.group(1) if num_build_match else None

    return {
        "raw": cleaned[:500],
        "firmware_version": firmware_version,
        "build_info": build_info,
        "build_number": build_number,
    }


def _read_version_info(kindle_path: Path) -> Dict[str, Any]:
    """Read and parse ``system/version.txt`` from *kindle_path* (read-only)."""
    version_file = kindle_path / "system" / "version.txt"
    result: Dict[str, Any] = {
        "version_file_found": False,
        "version_file_path": str(version_file),
        "raw": None,
        "firmware_version": None,
        "build_info": None,
        "build_number": None,
        "error": None,
    }
    try:
        if version_file.is_file():
            result["version_file_found"] = True
            raw_text = version_file.read_text(encoding="utf-8", errors="replace")
            parsed = parse_version_txt(raw_text)
            result.update(parsed)
    except OSError as exc:
        result["error"] = f"Could not read system/version.txt: {exc}"
    return result


def _read_storage_info(kindle_path: Path) -> Dict[str, Any]:
    """Read free, used, and total disk space for *kindle_path*."""
    try:
        usage = shutil.disk_usage(kindle_path)
        total = usage.total
        used = usage.used
        free = usage.free
        mb = 1024 * 1024
        free_pct = round((free / total) * 100.0, 1) if total > 0 else 0.0
        return {
            "total_bytes": total,
            "used_bytes": used,
            "free_bytes": free,
            "total_mb": round(total / mb, 1),
            "used_mb": round(used / mb, 1),
            "free_mb": round(free / mb, 1),
            "free_percent": free_pct,
            "error": None,
        }
    except OSError as exc:
        return {
            "total_bytes": None,
            "used_bytes": None,
            "free_bytes": None,
            "total_mb": None,
            "used_mb": None,
            "free_mb": None,
            "free_percent": None,
            "error": f"Could not read disk usage: {exc}",
        }


def _scan_markers(kindle_path: Path) -> Dict[str, Any]:
    """Scan *kindle_path* for known jailbreak, mod, staged payload, and OTA filler markers."""
    detected: List[Dict[str, str]] = []
    checked_paths: List[str] = []

    for rel_path, category, description in JAILBREAK_MARKERS:
        checked_paths.append(rel_path)
        target = kindle_path / rel_path
        try:
            if target.exists():
                entry_type = "dir" if target.is_dir() else "file"
                detected.append(
                    {
                        "path": rel_path,
                        "type": entry_type,
                        "category": category,
                        "description": description,
                    }
                )
        except OSError:
            continue

    # Also check for root-level JAILBROKEN.txt or KUAL booklets inside documents/
    extra_checks = [
        ("JAILBROKEN.txt", "jailbreak", "Root jailbreak marker file"),
        ("jb.sh", "staged_payload", "Staged jb.sh jailbreak script"),
    ]
    for rel_path, category, description in extra_checks:
        target = kindle_path / rel_path
        try:
            if target.exists():
                detected.append(
                    {
                        "path": rel_path,
                        "type": "dir" if target.is_dir() else "file",
                        "category": category,
                        "description": description,
                    }
                )
        except OSError:
            continue

    docs_dir = kindle_path / "documents"
    if docs_dir.is_dir():
        try:
            for item in sorted(docs_dir.iterdir(), key=lambda p: p.name.lower()):
                name_lower = item.name.lower()
                if name_lower.startswith("kual") and (
                    name_lower.endswith(".azw2") or name_lower.endswith(".kual")
                ):
                    detected.append(
                        {
                            "path": f"documents/{item.name}",
                            "type": "file",
                            "category": "mod",
                            "description": "KUAL launcher booklet",
                        }
                    )
        except OSError:
            pass

    categories_present = {item["category"] for item in detected}
    already_jailbroken = bool({"jailbreak", "mod"} & categories_present)
    staged_payload_present = "staged_payload" in categories_present
    ota_filler_present = "ota_protection" in categories_present

    return {
        "detected": detected,
        "detected_paths": [item["path"] for item in detected],
        "already_jailbroken_likely": already_jailbroken,
        "staged_payload_present": staged_payload_present,
        "ota_filler_present": ota_filler_present,
        "checked_standard_markers": checked_paths,
    }


def _scan_documents_summary(kindle_path: Path) -> Dict[str, Any]:
    """Gather a read-only summary of ``documents/`` and ``My Clippings.txt``."""
    docs_dir = kindle_path / "documents"
    clippings = docs_dir / "My Clippings.txt"
    summary: Dict[str, Any] = {
        "documents_dir_found": docs_dir.is_dir(),
        "file_count": 0,
        "total_bytes": 0,
        "my_clippings_found": False,
        "my_clippings_bytes": 0,
    }
    if not docs_dir.is_dir():
        return summary

    file_count = 0
    total_bytes = 0
    for root, _dirs, files in os.walk(docs_dir):
        for fname in files:
            fpath = Path(root) / fname
            file_count += 1
            try:
                total_bytes += fpath.stat().st_size
            except OSError:
                continue

    summary["file_count"] = file_count
    summary["total_bytes"] = total_bytes
    try:
        if clippings.is_file():
            summary["my_clippings_found"] = True
            summary["my_clippings_bytes"] = clippings.stat().st_size
    except OSError:
        pass
    return summary


def probe_mtp_or_usb_kindle(system_name: Optional[str] = None) -> Dict[str, Any]:
    """Check for a connected Kindle via MTP / USB device queries when no drive is mounted.

    Strictly read-only; uses short timeouts and catches all subprocess errors safely.
    """
    os_name = system_name or platform.system()
    info: Dict[str, Any] = {
        "mtp_detected": False,
        "usb_kindle_detected": False,
        "devices": [],
        "guidance": [],
        "probe_method": None,
        "probe_error": None,
    }

    if os_name == "Windows":
        info["probe_method"] = "powershell_pnp"
        ps_cmd = (
            "$devs = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | "
            "Where-Object { $_.InstanceId -match 'VID_1949' -or $_.FriendlyName -match 'Kindle' } | "
            "Select-Object FriendlyName, Class, Status, InstanceId; "
            "if ($devs) { $devs | ConvertTo-Json -Compress }"
        )
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=6,
                check=False,
            )
            output = (proc.stdout or "").strip()
            if output:
                parsed = json.loads(output)
                items = parsed if isinstance(parsed, list) else [parsed]
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    fname = str(item.get("FriendlyName") or "")
                    dclass = str(item.get("Class") or "")
                    iid = str(item.get("InstanceId") or "")
                    status = str(item.get("Status") or "")
                    info["devices"].append(
                        {
                            "name": fname,
                            "class": dclass,
                            "status": status,
                            "instance_id": iid,
                        }
                    )
                    info["usb_kindle_detected"] = True
                    if dclass.upper() == "WPD" or "MTP" in fname.upper() or "WPD" in iid.upper():
                        info["mtp_detected"] = True
        except Exception as exc:
            info["probe_error"] = str(exc)

        if info["mtp_detected"]:
            info["guidance"].append(
                "MTP Kindle detected on Windows (no drive letter assigned). Newer Kindles "
                "(Scribe, 2024 11th/12th Gen Basic/Paperwhite, Colorsoft) use MTP instead of "
                "USB Mass Storage. Open 'This PC -> Kindle' in File Explorer to inspect/copy files, "
                "or verify your model's MTP workflow in references/os-usb-and-mtp.md."
            )
        elif info["usb_kindle_detected"]:
            info["guidance"].append(
                "An Amazon Kindle USB device was detected, but no Mass Storage drive letter was found. "
                "Wait a few seconds, unlock the Kindle screen, or check Disk Management / File Explorer "
                "to see if it appears as an MTP portable device."
            )
        else:
            info["guidance"].append(
                "No Kindle USB Mass Storage drive or MTP device detected on Windows. "
                "Verify you are using a USB data cable (not charge-only), unlock the Kindle screen, "
                "and try a direct USB port."
            )

    elif os_name == "Darwin":
        info["probe_method"] = "system_profiler_spusb"
        try:
            proc = subprocess.run(
                ["system_profiler", "SPUSBDataType"],
                capture_output=True,
                text=True,
                timeout=6,
                check=False,
            )
            text = proc.stdout or ""
            if re.search(r"0x1949|Kindle", text, flags=re.IGNORECASE):
                info["usb_kindle_detected"] = True
                # If USB sees Amazon 0x1949/Kindle on macOS without a /Volumes mount,
                # it is very commonly an MTP-only 2024+ Kindle / Scribe / Colorsoft.
                info["mtp_detected"] = True
                for line in text.splitlines():
                    if re.search(r"Kindle|0x1949", line, flags=re.IGNORECASE):
                        info["devices"].append({"summary": line.strip()})
        except Exception as exc:
            info["probe_error"] = str(exc)

        info["guidance"].append(
            "On macOS, run `system_profiler SPUSBDataType` to check for an Amazon Kindle "
            "(Vendor ID 0x1949). If detected over USB without mounting in /Volumes, your Kindle "
            "likely uses MTP (Scribe, Colorsoft, 2024 11th/12th Gen Basic/Paperwhite) and requires "
            "OpenMTP or Amazon's Send to Kindle USB File Manager because macOS Finder does not natively mount MTP."
        )
        if not info["usb_kindle_detected"]:
            info["guidance"].append(
                "If no 0x1949 USB device appears, test a known USB data cable (not charge-only) "
                "and make sure the Kindle screen is unlocked."
            )

    else:
        info["probe_method"] = "lsusb_and_gvfs"
        try:
            proc = subprocess.run(
                ["lsusb"],
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
            )
            for line in (proc.stdout or "").splitlines():
                if f"{AMAZON_USB_VENDOR_ID}:" in line.lower() or "kindle" in line.lower():
                    info["usb_kindle_detected"] = True
                    info["devices"].append({"summary": line.strip()})
        except Exception as exc:
            info["probe_error"] = str(exc)

        # Check GVFS MTP mounts under /run/user/<uid>/gvfs
        try:
            uid = os.getuid() if hasattr(os, "getuid") else None
            if uid is not None:
                gvfs_dir = Path(f"/run/user/{uid}/gvfs")
                if gvfs_dir.is_dir():
                    for entry in gvfs_dir.iterdir():
                        if entry.name.lower().startswith("mtp"):
                            info["mtp_detected"] = True
                            info["devices"].append({"gvfs_mtp_path": str(entry)})
        except OSError:
            pass

        if info["usb_kindle_detected"] and not info["mtp_detected"]:
            info["mtp_detected"] = True
        info["guidance"].append(
            "On Linux, check `lsusb | grep 1949` to verify USB connection. Mount Mass Storage "
            "devices via your file manager or `udisksctl`, or note that 2024+ Kindles use MTP "
            "(accessible via GVFS / `gio` / `jmtpfs` rather than a standard block mount)."
        )

    return info


def inspect_mount(kindle_path: Path) -> Dict[str, Any]:
    """Inspect a single mounted Kindle directory (strictly read-only)."""
    resolved = kindle_path.expanduser().resolve()
    is_kindle, mount_markers = is_kindle_mount(resolved)
    version_info = _read_version_info(resolved)
    storage_info = _read_storage_info(resolved)
    markers_info = _scan_markers(resolved)
    docs_summary = _scan_documents_summary(resolved)

    return {
        "mount_path": str(resolved),
        "is_kindle_mount": is_kindle,
        "mount_markers": mount_markers,
        "firmware": version_info,
        "storage": storage_info,
        "documents": docs_summary,
        "markers": markers_info,
    }


def run_inspection(
    explicit_path: Optional[str] = None,
    probe_usb: bool = True,
    system_name: Optional[str] = None,
) -> Tuple[int, Dict[str, Any]]:
    """Run full Kindle inspection and return ``(exit_code, report_dict)``."""
    os_name = system_name or platform.system()
    report: Dict[str, Any] = {
        "os": os_name,
        "found": False,
        "mtp_detected": False,
        "usb_kindle_detected": False,
        "kindles": [],
        "mtp_probe": None,
        "warnings": [],
        "error": None,
    }

    if explicit_path:
        target = Path(explicit_path).expanduser()
        if not target.exists():
            report["error"] = f"Specified path does not exist: {target}"
            return EXIT_ERROR, report
        if not target.is_dir():
            report["error"] = f"Specified path is not a directory: {target}"
            return EXIT_ERROR, report

        inspected = inspect_mount(target)
        report["kindles"].append(inspected)
        if not inspected["is_kindle_mount"]:
            report["warnings"].append(
                f"Path '{inspected['mount_path']}' does not look like a standard Kindle USB root "
                "(missing system/version.txt or documents/ + system/ or audible/)."
            )
        report["found"] = True
        return EXIT_OK, report

    mounts = discover_kindle_mounts(system_name=os_name)
    if mounts:
        for mount in mounts:
            report["kindles"].append(inspect_mount(mount))
        report["found"] = True
        return EXIT_OK, report

    # No USB Mass Storage Kindle found -> optionally probe for MTP/USB Kindle
    if probe_usb:
        probe = probe_mtp_or_usb_kindle(system_name=os_name)
        report["mtp_probe"] = probe
        report["mtp_detected"] = bool(probe.get("mtp_detected"))
        report["usb_kindle_detected"] = bool(probe.get("usb_kindle_detected"))
    else:
        report["warnings"].append("USB/MTP probe skipped (--no-usb-probe).")

    return EXIT_NOT_FOUND, report


def format_human_report(report: Dict[str, Any]) -> str:
    """Format the inspection report dictionary into a clear human-readable string."""
    lines: List[str] = []
    lines.append("=== Kindle Inspector (Read-Only) ===")
    lines.append(f"Host OS: {report.get('os', 'Unknown')}")

    if report.get("error"):
        lines.append(f"ERROR: {report['error']}")
        return "\n".join(lines)

    for warning in report.get("warnings", []):
        lines.append(f"WARNING: {warning}")

    kindles = report.get("kindles", [])
    if not kindles:
        lines.append("Status: No Kindle USB Mass Storage drive found.")
        if report.get("mtp_detected"):
            lines.append("MTP Status: MTP Kindle device detected (no filesystem drive mount).")
        elif report.get("usb_kindle_detected"):
            lines.append("USB Status: Amazon Kindle USB device detected, but not mounted as Mass Storage.")
        probe = report.get("mtp_probe") or {}
        devices = probe.get("devices") or []
        if devices:
            lines.append("Detected USB/MTP Device Entries:")
            for dev in devices:
                if "name" in dev:
                    lines.append(
                        f"  - {dev.get('name') or 'Unknown'} "
                        f"[Class={dev.get('class')}, Status={dev.get('status')}]"
                    )
                elif "summary" in dev:
                    lines.append(f"  - {dev['summary']}")
                elif "gvfs_mtp_path" in dev:
                    lines.append(f"  - GVFS MTP: {dev['gvfs_mtp_path']}")
        for tip in probe.get("guidance", []):
            lines.append(f"Guidance: {tip}")
        return "\n".join(lines)

    for idx, k in enumerate(kindles, start=1):
        lines.append("")
        lines.append(f"--- Kindle #{idx}: {k['mount_path']} ---")
        lines.append(
            f"Valid Kindle Mount: {'Yes' if k['is_kindle_mount'] else 'No (check path)'} "
            f"(markers: {', '.join(k['mount_markers']) or 'none'})"
        )

        fw = k["firmware"]
        if fw.get("version_file_found"):
            fw_str = fw.get("firmware_version") or "Unknown"
            build_str = fw.get("build_info") or fw.get("build_number") or "Unknown"
            lines.append(f"Firmware Version: {fw_str} (Build: {build_str})")
            if fw.get("raw"):
                first_line = fw["raw"].splitlines()[0]
                lines.append(f"version.txt: {first_line}")
        else:
            lines.append("Firmware Version: Unknown (system/version.txt not found)")
            if fw.get("error"):
                lines.append(f"  Note: {fw['error']}")

        st = k["storage"]
        if st.get("error"):
            lines.append(f"Storage: Unavailable ({st['error']})")
        else:
            lines.append(
                f"Storage: {st['free_mb']} MB free / {st['total_mb']} MB total "
                f"({st['free_percent']}% free)"
            )

        docs = k["documents"]
        if docs.get("documents_dir_found"):
            clip_status = (
                f"Yes ({docs['my_clippings_bytes']} bytes)"
                if docs.get("my_clippings_found")
                else "No"
            )
            docs_mb = round(docs["total_bytes"] / (1024 * 1024), 2)
            lines.append(
                f"Documents: {docs['file_count']} files ({docs_mb} MB) | "
                f"My Clippings.txt: {clip_status}"
            )
        else:
            lines.append("Documents: documents/ folder not found")

        mk = k["markers"]
        lines.append(
            f"Existing Jailbreak/Mods Likely: {'Yes' if mk['already_jailbroken_likely'] else 'No'}"
        )
        if mk["staged_payload_present"]:
            lines.append("Staged Exploit Payload: Detected")
        if mk["ota_filler_present"]:
            lines.append("OTA Filler (.ota_filler/): Present")

        if mk["detected"]:
            lines.append("Detected Markers:")
            for item in mk["detected"]:
                lines.append(
                    f"  - [{item['category']}] {item['path']} ({item['type']}): {item['description']}"
                )
        else:
            lines.append("Detected Markers: None (stock/clean Kindle filesystem)")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="inspect_kindle.py",
        description=(
            "Read-only inspector for connected Kindle USB drives. "
            "Auto-discovers Kindle mounts on Windows, macOS, and Linux, parses "
            "system/version.txt, checks free space, and detects existing mods or MTP mode."
        ),
    )
    parser.add_argument(
        "--path",
        dest="path",
        default=None,
        help="Optional explicit mount path to inspect instead of auto-discovering.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON instead of a human-readable report.",
    )
    parser.add_argument(
        "--no-usb-probe",
        action="store_true",
        help="Skip OS USB/MTP device probing when no Mass Storage mount is found.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    exit_code, report = run_inspection(
        explicit_path=args.path,
        probe_usb=not args.no_usb_probe,
    )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(report))

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
