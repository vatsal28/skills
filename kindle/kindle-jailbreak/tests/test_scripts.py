#!/usr/bin/env python3
"""Comprehensive unittest suite for inspect_kindle.py and backup_and_stage.py.

Uses only Python 3.8+ standard library and isolated temporary mock Kindle
directories so it is completely safe to run on Windows, macOS, and Linux.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from collections import namedtuple
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock


SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
INSPECT_SCRIPT = SCRIPTS_DIR / "inspect_kindle.py"
STAGE_SCRIPT = SCRIPTS_DIR / "backup_and_stage.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inspect_kindle = _load_module("inspect_kindle", INSPECT_SCRIPT)
backup_and_stage = _load_module("backup_and_stage", STAGE_SCRIPT)


def create_mock_kindle(
    root: Path,
    version_text: str = "Kindle 5.16.2.1.1 (4099860001)\n2023-07-12_22-15-43\n",
    with_mods: bool = False,
) -> Path:
    """Create a realistic mock Kindle filesystem inside *root*."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "system").mkdir(exist_ok=True)
    (root / "documents").mkdir(exist_ok=True)
    (root / "audible").mkdir(exist_ok=True)
    (root / "fonts").mkdir(exist_ok=True)

    if version_text is not None:
        (root / "system" / "version.txt").write_text(version_text, encoding="utf-8")

    (root / "documents" / "My Clippings.txt").write_text(
        "Sample Book (Author)\n- Your Highlight on page 12\n==========\nHello Kindle!\n",
        encoding="utf-8",
    )
    (root / "documents" / "SampleBook.azw3").write_bytes(b"AZW3MOCKDATA" * 100)
    (root / "documents" / "subdir").mkdir(exist_ok=True)
    (root / "documents" / "subdir" / "notes.txt").write_text("Reading notes", encoding="utf-8")
    (root / "documents" / ".hidden_note").write_text("Hidden doc file", encoding="utf-8")
    (root / "fonts" / "CustomSerif.ttf").write_bytes(b"\x00\x01\x00\x00FONTBYTES")

    if with_mods:
        (root / "documents" / "JAILBROKEN.txt").write_text("JAILBROKEN", encoding="utf-8")
        (root / "documents" / "KUAL-v2.7.azw2").write_bytes(b"KUALBOOKLET")
        (root / "winterbreak2").mkdir(exist_ok=True)
        (root / "koreader").mkdir(exist_ok=True)
        (root / "extensions").mkdir(exist_ok=True)
        (root / ".active_content_sandbox").mkdir(exist_ok=True)
        (root / "libkh").mkdir(exist_ok=True)
        (root / ".ota_filler").mkdir(exist_ok=True)

    return root


def run_cli_in_process(module, argv):
    """Run module.main(argv) capturing stdout and stderr."""
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = module.main(argv)
    return code, out.getvalue(), err.getvalue()


class TestInspectKindle(unittest.TestCase):
    """Tests for inspect_kindle.py."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="test_kindle_inspect_")
        self.tmp_path = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_version_txt_variants(self):
        parsed = inspect_kindle.parse_version_txt("Kindle 5.16.2.1.1 (4099860001)\n2023-07-12\n")
        self.assertEqual(parsed["firmware_version"], "5.16.2.1.1")
        self.assertEqual(parsed["build_info"], "4099860001")
        self.assertEqual(parsed["build_number"], "4099860001")

        # Spaced build numbers like (409749 002) or (409749 0002)
        parsed_spaced = inspect_kindle.parse_version_txt("Kindle 5.16.2.1.1 (409749 002)")
        self.assertEqual(parsed_spaced["firmware_version"], "5.16.2.1.1")
        self.assertEqual(parsed_spaced["build_info"], "409749002")
        self.assertEqual(parsed_spaced["build_number"], "409749002")

        parsed_spaced10 = inspect_kindle.parse_version_txt("Kindle 5.16.2.1.1 (409749 0002)")
        self.assertEqual(parsed_spaced10["build_number"], "4097490002")

        parsed2 = inspect_kindle.parse_version_txt("Kindle 5.18.1 (~~otaVersion~~)")
        self.assertEqual(parsed2["firmware_version"], "5.18.1")
        self.assertEqual(parsed2["build_info"], "~~otaVersion~~")
        self.assertIsNone(parsed2["build_number"])

        parsed3 = inspect_kindle.parse_version_txt("")
        self.assertIsNone(parsed3["firmware_version"])
        self.assertIsNone(parsed3["build_info"])

    def test_decode_kindle_serial(self):
        # G-series (serial_version=1): 3-char device code at chars 3:6
        k8_k9 = inspect_kindle.decode_kindle_serial("G000K91234567890")
        self.assertEqual(k8_k9["serial_version"], 1)
        self.assertEqual(k8_k9["device_code"], "0K9")
        self.assertEqual(k8_k9["serial_prefix"], "G000K912")
        self.assertEqual(k8_k9["serial_masked"], "G000K912********")
        self.assertNotIn("34567890", json.dumps(k8_k9))

        k8_du = inspect_kindle.decode_kindle_serial("g000 du12 3456 7890")
        self.assertEqual(k8_du["device_code"], "0DU")
        self.assertEqual(k8_du["serial_prefix"], "G000DU12")

        pw4 = inspect_kindle.decode_kindle_serial("G000PP0012345678")
        self.assertEqual(pw4["device_code"], "0PP")

        kt6 = inspect_kindle.decode_kindle_serial("G093KM0012345678")
        self.assertEqual(kt6["device_code"], "3KM")

        # Hex-series (serial_version=0): 2-char device code at chars 2:4
        pw1 = inspect_kindle.decode_kindle_serial("B024123456789012")
        self.assertEqual(pw1["serial_version"], 0)
        self.assertEqual(pw1["device_code"], "24")
        self.assertEqual(pw1["serial_prefix"], "B0241234")

        kt2 = inspect_kindle.decode_kindle_serial("90C6123456789012")
        self.assertEqual(kt2["serial_version"], 0)
        self.assertEqual(kt2["device_code"], "C6")

        # Invalid inputs rejected cleanly
        self.assertIsNone(inspect_kindle.decode_kindle_serial(""))
        self.assertIsNone(inspect_kindle.decode_kindle_serial("SHORT"))
        self.assertIsNone(inspect_kindle.decode_kindle_serial("Z000K91234567890"))
        self.assertIsNone(inspect_kindle.decode_kindle_serial("7&1A2B3C&0"))

    def test_macos_ioreg_and_system_profiler_serial_parsing(self):
        ioreg_sample = (
            "+-o Apple Internal Keyboard@14400000  <class IOUSBHostDevice>\n"
            "  {\n"
            '    "idVendor" = 1452\n'
            '    "USB Serial Number" = "APPLE1234567890"\n'
            "  }\n"
            "+-o Kindle Internal Storage@14100000  <class IOUSBHostDevice>\n"
            "  {\n"
            '    "idVendor" = 6473\n'
            '    "idProduct" = 4\n'
            '    "USB Product Name" = "Kindle Internal Storage"\n'
            '    "USB Serial Number" = "G000K91234567890"\n'
            "  }\n"
        )
        parsed_ioreg = inspect_kindle._parse_macos_ioreg_usb_serials(ioreg_sample)
        self.assertEqual(len(parsed_ioreg), 1)
        self.assertEqual(parsed_ioreg[0]["device_code"], "0K9")
        self.assertEqual(parsed_ioreg[0]["serial_prefix"], "G000K912")
        self.assertEqual(parsed_ioreg[0]["source"], "macos_ioreg")

        spusb_sample = (
            "USB:\n"
            "    USB 3.1 Bus:\n"
            "        Some Hub:\n"
            "          Vendor ID: 0x05ac (Apple Inc.)\n"
            "          Serial Number: 999999999999\n"
            "        Kindle Internal Storage:\n"
            "          Product ID: 0x0004\n"
            "          Vendor ID: 0x1949  (Amazon.com, Inc.)\n"
            "          Serial Number: G000PP9988776655\n"
        )
        parsed_sp = inspect_kindle._parse_macos_system_profiler_serials(spusb_sample)
        self.assertEqual(len(parsed_sp), 1)
        self.assertEqual(parsed_sp[0]["device_code"], "0PP")
        self.assertEqual(parsed_sp[0]["serial_prefix"], "G000PP99")
        self.assertEqual(parsed_sp[0]["source"], "macos_system_profiler")

    def test_windows_usb_serial_parsing(self):
        sample_json = json.dumps(
            [
                {
                    "FriendlyName": "USB Composite Device",
                    "InstanceId": "USB\\VID_1949&PID_0004\\7&1A2B3C4D&0&2",
                },
                {
                    "FriendlyName": "Kindle Internal Storage",
                    "InstanceId": "USB\\VID_1949&PID_0004\\G000K91234567890",
                },
                {
                    "Model": "Kindle Internal Storage USB Device",
                    "PNPDeviceID": "USBSTOR\\DISK&VEN_KINDLE&PROD_INTERNAL_STORAGE&REV_0100\\G000K91234567890&0",
                    "SerialNumber": "G000K91234567890",
                },
            ]
        )
        parsed = inspect_kindle._parse_windows_usb_serials(sample_json)
        # Hub auto-id ignored and duplicate serial deduplicated
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["device_code"], "0K9")
        self.assertEqual(parsed[0]["serial_prefix"], "G000K912")
        self.assertEqual(parsed[0]["source"], "windows_pnp")

    def test_linux_sysfs_usb_serial_scanning(self):
        sysfs = self.tmp_path / "sys_usb"
        other_dev = sysfs / "1-1"
        other_dev.mkdir(parents=True)
        (other_dev / "idVendor").write_text("05ac\n", encoding="utf-8")
        (other_dev / "serial").write_text("B024123456789012\n", encoding="utf-8")

        kindle_dev = sysfs / "1-2"
        kindle_dev.mkdir(parents=True)
        (kindle_dev / "idVendor").write_text("1949\n", encoding="utf-8")
        (kindle_dev / "serial").write_text("G000DU5566778899\n", encoding="utf-8")
        (kindle_dev / "product").write_text("Kindle Internal Storage\n", encoding="utf-8")

        parsed = inspect_kindle._scan_linux_sysfs_usb_serials(sysfs_root=sysfs)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["device_code"], "0DU")
        self.assertEqual(parsed[0]["serial_prefix"], "G000DU55")
        self.assertEqual(parsed[0]["product"], "Kindle Internal Storage")
        self.assertEqual(parsed[0]["source"], "linux_sysfs")

    def test_has_ad_assets_and_ums_usb_serial_attachment(self):
        kindle = create_mock_kindle(self.tmp_path / "ad_kindle")
        # Absent system/.assets -> has_ad_assets is False
        code0, out0, _ = run_cli_in_process(
            inspect_kindle, ["--path", str(kindle), "--no-usb-probe", "--json"]
        )
        self.assertEqual(code0, 0)
        d0 = json.loads(out0)
        self.assertFalse(d0["kindles"][0]["has_ad_assets"])
        self.assertFalse(d0["kindles"][0]["device_identity"]["detected"])

        # Empty system/.assets -> still False
        assets_dir = kindle / "system" / ".assets"
        assets_dir.mkdir()
        code1, out1, _ = run_cli_in_process(
            inspect_kindle, ["--path", str(kindle), "--no-usb-probe", "--json"]
        )
        self.assertEqual(code1, 0)
        self.assertFalse(json.loads(out1)["kindles"][0]["has_ad_assets"])

        # Non-empty system/.assets -> True + USB serial attached on UMS mount
        (assets_dir / "ad1").mkdir()
        fake_usb_serial = [
            {
                "serial_prefix": "G000K912",
                "serial_masked": "G000K912********",
                "serial_version": 1,
                "device_code": "0K9",
                "serial_length": 16,
                "product": "Kindle Internal Storage",
                "source": "macos_ioreg",
            }
        ]
        with mock.patch.object(inspect_kindle, "discover_kindle_mounts", return_value=[kindle]):
            with mock.patch.object(inspect_kindle, "probe_usb_kindle_serials", return_value=fake_usb_serial):
                code2, report = inspect_kindle.run_inspection(
                    explicit_path=None, probe_usb=True, system_name="Darwin"
                )
        self.assertEqual(code2, 0)
        k = report["kindles"][0]
        self.assertTrue(k["has_ad_assets"])
        self.assertEqual(k["ad_assets"]["entry_count"], 1)
        self.assertTrue(k["device_identity"]["detected"])
        self.assertEqual(k["device_identity"]["device_code"], "0K9")
        self.assertEqual(k["device_identity"]["serial_prefix"], "G000K912")

    def test_no_usb_probe_skips_os_subprocesses(self):
        kindle = create_mock_kindle(self.tmp_path / "offline_kindle")
        with mock.patch.object(
            inspect_kindle.subprocess,
            "run",
            side_effect=AssertionError("subprocess.run must not be called with --no-usb-probe"),
        ):
            code, stdout, _ = run_cli_in_process(
                inspect_kindle, ["--path", str(kindle), "--no-usb-probe", "--json"]
            )
        self.assertEqual(code, 0)
        data = json.loads(stdout)
        self.assertEqual(data["usb_devices"], [])
        self.assertFalse(data["kindles"][0]["device_identity"]["detected"])

    def test_is_kindle_mount_detection_and_host_rejection(self):
        kindle = create_mock_kindle(self.tmp_path / "mock_kindle")
        ok, markers = inspect_kindle.is_kindle_mount(kindle)
        self.assertTrue(ok)
        self.assertIn("system/version.txt", markers)
        self.assertIn("documents/", markers)

        # Without version.txt, documents/ + audible/ still identifies a Kindle
        kindle_no_ver = create_mock_kindle(self.tmp_path / "mock_no_ver", version_text=None)
        ok2, markers2 = inspect_kindle.is_kindle_mount(kindle_no_ver)
        self.assertTrue(ok2)
        self.assertIn("documents/", markers2)
        self.assertIn("audible/", markers2)

        # Plain non-Kindle directory rejected
        plain = self.tmp_path / "random_dir"
        plain.mkdir()
        ok_plain, _ = inspect_kindle.is_kindle_mount(plain)
        self.assertFalse(ok_plain)

        # Directory with host OS marker rejected even if system/version.txt exists
        fake_os = create_mock_kindle(self.tmp_path / "fake_windows")
        (fake_os / "Windows" / "System32").mkdir(parents=True)
        ok_os, _ = inspect_kindle.is_kindle_mount(fake_os)
        self.assertFalse(ok_os)

    def test_inspect_stock_kindle_json_and_read_only(self):
        kindle = create_mock_kindle(self.tmp_path / "stock_kindle")
        before_snapshot = sorted(
            str(p.relative_to(kindle)) for p in kindle.rglob("*")
        )

        code, stdout, stderr = run_cli_in_process(
            inspect_kindle, ["--path", str(kindle), "--no-usb-probe", "--json"]
        )
        self.assertEqual(code, 0, msg=stderr)
        data = json.loads(stdout)
        self.assertTrue(data["found"])
        self.assertEqual(len(data["kindles"]), 1)

        k = data["kindles"][0]
        self.assertTrue(k["is_kindle_mount"])
        self.assertEqual(k["firmware"]["firmware_version"], "5.16.2.1.1")
        self.assertEqual(k["firmware"]["build_number"], "4099860001")
        self.assertGreater(k["storage"]["total_bytes"], 0)
        self.assertTrue(k["documents"]["my_clippings_found"])
        self.assertEqual(k["documents"]["file_count"], 4)
        self.assertFalse(k["markers"]["already_jailbroken_likely"])
        self.assertEqual(k["markers"]["detected_paths"], [])

        # Confirm strictly read-only
        after_snapshot = sorted(
            str(p.relative_to(kindle)) for p in kindle.rglob("*")
        )
        self.assertEqual(before_snapshot, after_snapshot)

    def test_inspect_modded_kindle_markers_and_human_output(self):
        kindle = create_mock_kindle(self.tmp_path / "modded_kindle", with_mods=True)
        code, stdout, _ = run_cli_in_process(
            inspect_kindle, ["--path", str(kindle), "--no-usb-probe", "--json"]
        )
        self.assertEqual(code, 0)
        data = json.loads(stdout)
        markers = data["kindles"][0]["markers"]
        self.assertTrue(markers["already_jailbroken_likely"])
        self.assertTrue(markers["staged_payload_present"])
        self.assertTrue(markers["ota_filler_present"])
        for expected in (
            "documents/JAILBROKEN.txt",
            "winterbreak2",
            "koreader",
            "extensions",
            ".active_content_sandbox",
            "libkh",
            ".ota_filler",
            "documents/KUAL-v2.7.azw2",
        ):
            self.assertIn(expected, markers["detected_paths"])

        # Human-readable report renders cleanly
        code_h, out_h, _ = run_cli_in_process(
            inspect_kindle, ["--path", str(kindle), "--no-usb-probe"]
        )
        self.assertEqual(code_h, 0)
        self.assertIn("5.16.2.1.1", out_h)
        self.assertIn("Existing Jailbreak/Mods Likely: Yes", out_h)
        self.assertIn(".active_content_sandbox", out_h)

    def test_windows_mtp_fallback_detection(self):
        fake_ps_out = json.dumps(
            {
                "FriendlyName": "Kindle Paperwhite (MTP)",
                "Class": "WPD",
                "Status": "OK",
                "InstanceId": "USB\\VID_1949&PID_9981\\G093KM1234567890",
            }
        )
        fake_proc = mock.Mock(stdout=fake_ps_out, stderr="", returncode=0)

        with mock.patch.object(inspect_kindle, "discover_kindle_mounts", return_value=[]):
            with mock.patch.object(inspect_kindle.subprocess, "run", return_value=fake_proc):
                code, report = inspect_kindle.run_inspection(
                    explicit_path=None, probe_usb=True, system_name="Windows"
                )

        self.assertEqual(code, inspect_kindle.EXIT_NOT_FOUND)
        self.assertFalse(report["found"])
        self.assertTrue(report["mtp_detected"])
        self.assertTrue(report["usb_kindle_detected"])
        self.assertEqual(report["usb_devices"][0]["device_code"], "3KM")
        self.assertEqual(report["usb_devices"][0]["serial_prefix"], "G093KM12")
        guidance_joined = " ".join(report["mtp_probe"]["guidance"])
        self.assertIn("MTP", guidance_joined)

    def test_macos_usb_probe_and_guidance(self):
        fake_spusb = (
            "USB:\n"
            "  Kindle Scribe:\n"
            "    Product ID: 0x9981\n"
            "    Vendor ID: 0x1949 (Amazon)\n"
            "    Serial Number: G0027J1234567890\n"
        )
        fake_proc = mock.Mock(stdout=fake_spusb, stderr="", returncode=0)

        with mock.patch.object(inspect_kindle, "discover_kindle_mounts", return_value=[]):
            with mock.patch.object(inspect_kindle.subprocess, "run", return_value=fake_proc):
                code, report = inspect_kindle.run_inspection(
                    explicit_path=None, probe_usb=True, system_name="Darwin"
                )

        self.assertEqual(code, inspect_kindle.EXIT_NOT_FOUND)
        self.assertTrue(report["usb_kindle_detected"])
        self.assertTrue(report["mtp_detected"])
        self.assertEqual(report["usb_devices"][0]["device_code"], "27J")
        guidance_joined = " ".join(report["mtp_probe"]["guidance"])
        self.assertIn("system_profiler SPUSBDataType", guidance_joined)
        self.assertIn("0x1949", guidance_joined)

    def test_invalid_explicit_path_returns_error(self):
        missing = self.tmp_path / "does_not_exist"
        code, stdout, _ = run_cli_in_process(
            inspect_kindle, ["--path", str(missing), "--no-usb-probe", "--json"]
        )
        self.assertEqual(code, inspect_kindle.EXIT_ERROR)
        data = json.loads(stdout)
        self.assertIsNotNone(data["error"])

    def test_subprocess_cli_smoke(self):
        kindle = create_mock_kindle(self.tmp_path / "cli_kindle")
        proc = subprocess.run(
            [sys.executable, str(INSPECT_SCRIPT), "--path", str(kindle), "--no-usb-probe", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["kindles"][0]["firmware"]["firmware_version"], "5.16.2.1.1")


class TestBackupAndStage(unittest.TestCase):
    """Tests for backup_and_stage.py."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="test_kindle_stage_")
        self.tmp_path = Path(self.tmp.name)
        self.kindle = create_mock_kindle(self.tmp_path / "mock_kindle")

    def tearDown(self):
        self.tmp.cleanup()

    def _create_zip(self, zip_name: str, entries: dict, symlink_entries: list = None) -> Path:
        zpath = self.tmp_path / zip_name
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for member_name, content in entries.items():
                if content is None:
                    # Directory entry
                    zf.writestr(member_name.rstrip("/") + "/", b"")
                else:
                    zf.writestr(member_name, content)
            for sym_name, sym_target in (symlink_entries or []):
                zi = zipfile.ZipInfo(sym_name)
                zi.create_system = 3  # Unix
                zi.external_attr = (stat.S_IFLNK | 0o777) << 16
                zf.writestr(zi, sym_target)
        return zpath

    @contextmanager
    def _mock_kindle_volume(self, kindle_path: Path, usage=None, usage_side_effect=None):
        """Simulate *kindle_path* being an isolated <=64 GiB mounted USB Kindle volume."""
        Usage = namedtuple("Usage", ["total", "used", "free"])
        mb = 1024 * 1024
        default_usage = Usage(total=4096 * mb, used=3584 * mb, free=512 * mb)

        target_norm = os.path.normcase(os.path.abspath(str(kindle_path.resolve())))
        real_ismount = os.path.ismount
        real_stat = os.stat
        fake_kindle_dev = 0x7FFF1949

        def fake_ismount(path_str):
            try:
                if os.path.normcase(os.path.abspath(os.fspath(path_str))) == target_norm:
                    return True
            except (OSError, TypeError):
                pass
            return real_ismount(path_str)

        def fake_stat(path_arg, *args, **kwargs):
            st = real_stat(path_arg, *args, **kwargs)
            try:
                if not isinstance(path_arg, int) and os.path.normcase(os.path.abspath(os.fspath(path_arg))) == target_norm:
                    m = mock.Mock(wraps=st)
                    m.st_dev = fake_kindle_dev
                    m.st_mode = st.st_mode
                    m.st_size = st.st_size
                    return m
            except (OSError, TypeError):
                pass
            return st

        disk_kwargs = (
            {"side_effect": usage_side_effect}
            if usage_side_effect is not None
            else {"return_value": usage or default_usage}
        )
        with mock.patch.object(backup_and_stage.os.path, "ismount", side_effect=fake_ismount), \
             mock.patch.object(backup_and_stage.os, "stat", side_effect=fake_stat), \
             mock.patch.object(backup_and_stage.shutil, "disk_usage", **disk_kwargs):
            yield

    def test_backup_documents_and_extra_with_verification(self):
        dest_root = self.tmp_path / "backups"
        code, stdout, stderr = run_cli_in_process(
            backup_and_stage,
            [
                "backup",
                "--kindle",
                str(self.kindle),
                "--dest",
                str(dest_root),
                "--extra",
                "fonts",
                "--json",
            ],
        )
        self.assertEqual(code, 0, msg=stderr)
        res = json.loads(stdout)
        self.assertTrue(res["verified"])
        self.assertTrue(res["my_clippings_backed_up"])
        # 4 files in documents/ (incl. .hidden_note) + 1 file in fonts/ = 5
        self.assertEqual(res["file_count"], 5)

        backup_dir = Path(res["backup_dir"])
        self.assertTrue(backup_dir.is_dir())
        self.assertTrue((backup_dir / "backup_manifest.json").is_file())
        self.assertEqual(
            (backup_dir / "documents" / "My Clippings.txt").read_text(encoding="utf-8"),
            (self.kindle / "documents" / "My Clippings.txt").read_text(encoding="utf-8"),
        )
        self.assertEqual(
            (backup_dir / "documents" / ".hidden_note").read_text(encoding="utf-8"),
            "Hidden doc file",
        )
        self.assertEqual(
            (backup_dir / "fonts" / "CustomSerif.ttf").read_bytes(),
            b"\x00\x01\x00\x00FONTBYTES",
        )

    def test_backup_rejects_traversal_extra_and_dest_inside_kindle(self):
        # Traversal in --extra
        code, _, stderr = run_cli_in_process(
            backup_and_stage,
            ["backup", "--kindle", str(self.kindle), "--dest", str(self.tmp_path / "b"), "--extra", "../outside"],
        )
        self.assertNotEqual(code, 0)
        self.assertIn("Invalid --extra", stderr)

        # Destination inside Kindle itself
        code2, _, stderr2 = run_cli_in_process(
            backup_and_stage,
            ["backup", "--kindle", str(self.kindle), "--dest", str(self.kindle / "my_backup")],
        )
        self.assertNotEqual(code2, 0)
        self.assertIn("cannot be inside", stderr2)

    def test_stage_zip_preserves_hidden_dotfiles_and_supports_dry_run(self):
        exploit_zip = self._create_zip(
            "winterbreak_mock.zip",
            {
                ".active_content_sandbox/store/resource/cached/index.html": b"<html>wb</html>",
                ".active_content_sandbox/.secret_flag": b"1",
                ".root_dotfile": b"dot-content",
                "winterbreak2/jb.sh": b"#!/bin/sh\necho hi\n",
                "empty_dir/": None,
            },
        )

        with self._mock_kindle_volume(self.kindle):
            # Dry-run MUST NOT modify the mock Kindle
            code_dry, out_dry, err_dry = run_cli_in_process(
                backup_and_stage,
                ["stage-zip", "--zip", str(exploit_zip), "--kindle", str(self.kindle), "--dry-run", "--json"],
            )
            self.assertEqual(code_dry, 0, msg=err_dry)
            dry_res = json.loads(out_dry)
            self.assertTrue(dry_res["dry_run"])
            self.assertEqual(dry_res["file_count"], 4)
            self.assertEqual(dry_res["hidden_file_count"], 3)
            self.assertFalse((self.kindle / ".active_content_sandbox").exists())
            self.assertFalse((self.kindle / ".root_dotfile").exists())
            self.assertFalse((self.kindle / "winterbreak2").exists())

            # Actual staging copies ALL files including hidden dotfiles & empty dirs
            code_real, out_real, err_real = run_cli_in_process(
                backup_and_stage,
                ["stage-zip", "--zip", str(exploit_zip), "--kindle", str(self.kindle), "--json"],
            )
            self.assertEqual(code_real, 0, msg=err_real)
            real_res = json.loads(out_real)
            self.assertFalse(real_res["dry_run"])
            self.assertTrue(real_res["verified"])
            self.assertEqual(real_res["file_count"], 4)
            self.assertEqual(real_res["hidden_file_count"], 3)
            self.assertIn(
                ".active_content_sandbox/store/resource/cached/index.html",
                real_res["hidden_files"],
            )

        self.assertEqual(
            (self.kindle / ".active_content_sandbox" / "store" / "resource" / "cached" / "index.html").read_bytes(),
            b"<html>wb</html>",
        )
        self.assertEqual((self.kindle / ".root_dotfile").read_bytes(), b"dot-content")
        self.assertEqual((self.kindle / "winterbreak2" / "jb.sh").read_bytes(), b"#!/bin/sh\necho hi\n")
        self.assertTrue((self.kindle / "empty_dir").is_dir())

    def test_stage_zip_blocks_zip_slip_and_symlinks(self):
        malicious_cases = [
            ("dotdot.zip", {"../escaped.txt": b"pwn", "ok.txt": b"ok"}, None),
            ("nested_dotdot.zip", {"a/b/../../../escaped.txt": b"pwn"}, None),
            ("win_backslash.zip", {"..\\escaped_win.txt": b"pwn"}, None),
            ("abs_posix.zip", {"/etc/evil.txt": b"pwn"}, None),
            ("abs_win.zip", {"C:/Windows/evil.dll": b"pwn"}, None),
            ("symlink.zip", {"good.txt": b"ok"}, [("link_out", "/etc/passwd")]),
        ]

        with self._mock_kindle_volume(self.kindle):
            for fname, entries, symlinks in malicious_cases:
                with self.subTest(zip_case=fname):
                    bad_zip = self._create_zip(fname, entries, symlink_entries=symlinks)
                    code, _, stderr = run_cli_in_process(
                        backup_and_stage,
                        ["stage-zip", "--zip", str(bad_zip), "--kindle", str(self.kindle)],
                    )
                    self.assertNotEqual(code, 0)
                    self.assertTrue(
                        "Zip-slip" in stderr or "symbolic link" in stderr,
                        msg=f"Unexpected error for {fname}: {stderr}",
                    )
                    # Ensure NOTHING from the malicious zip leaked onto Kindle or parent
                    self.assertFalse((self.kindle / "ok.txt").exists())
                    self.assertFalse((self.kindle / "good.txt").exists())
                    self.assertFalse((self.tmp_path / "escaped.txt").exists())
                    self.assertFalse((self.tmp_path / "escaped_win.txt").exists())

    def test_unmocked_local_fake_kindle_folder_is_refused_for_writes(self):
        """Regression test (UNMOCKED): a copied Kindle folder on the host drive MUST be refused."""
        # self.kindle has real documents/ + system/version.txt, but lives on the host drive (not a mount)
        sample_zip = self._create_zip("safe.zip", {"payload.txt": b"hello"})

        code_fill, _, err_fill = run_cli_in_process(
            backup_and_stage, ["fill-storage", "--kindle", str(self.kindle), "--leave-mb", "75"]
        )
        self.assertNotEqual(code_fill, 0)
        self.assertIn("not an independent mounted volume", err_fill)
        self.assertFalse((self.kindle / ".ota_filler").exists())

        code_stage, _, err_stage = run_cli_in_process(
            backup_and_stage,
            ["stage-zip", "--zip", str(sample_zip), "--kindle", str(self.kindle)],
        )
        self.assertNotEqual(code_stage, 0)
        self.assertIn("not an independent mounted volume", err_stage)
        self.assertFalse((self.kindle / "payload.txt").exists())

        code_clean, _, err_clean = run_cli_in_process(
            backup_and_stage, ["clean-filler", "--kindle", str(self.kindle)]
        )
        self.assertNotEqual(code_clean, 0)
        self.assertIn("not an independent mounted volume", err_clean)

    def test_volume_guard_rejects_same_st_dev_oversized_volume_and_missing_version(self):
        Usage = namedtuple("Usage", ["total", "used", "free"])
        gib = 1024 ** 3
        sample_zip = self._create_zip("ok.zip", {"payload.txt": b"hi"})

        # 1. Mounted path on same st_dev as host OS/home must be refused
        with mock.patch.object(backup_and_stage.os.path, "ismount", return_value=True):
            code_dev, _, err_dev = run_cli_in_process(
                backup_and_stage, ["fill-storage", "--kindle", str(self.kindle)]
            )
            self.assertNotEqual(code_dev, 0)
            self.assertIn("same filesystem device", err_dev)

        # 2. Volume > 64 GiB (e.g., 128 GiB PC partition) must be refused for fill-storage & stage-zip
        oversized = Usage(total=128 * gib, used=64 * gib, free=64 * gib)
        with self._mock_kindle_volume(self.kindle, usage=oversized):
            code_big, _, err_big = run_cli_in_process(
                backup_and_stage, ["fill-storage", "--kindle", str(self.kindle)]
            )
            self.assertNotEqual(code_big, 0)
            self.assertIn("64 GiB", err_big)

            code_big_z, _, err_big_z = run_cli_in_process(
                backup_and_stage,
                ["stage-zip", "--zip", str(sample_zip), "--kindle", str(self.kindle)],
            )
            self.assertNotEqual(code_big_z, 0)
            self.assertIn("64 GiB", err_big_z)

        # 3. fill-storage requires system/version.txt even on a valid small mounted volume
        kindle_no_ver = create_mock_kindle(self.tmp_path / "mock_kindle_no_ver", version_text=None)
        with self._mock_kindle_volume(kindle_no_ver):
            code_nv, _, err_nv = run_cli_in_process(
                backup_and_stage, ["fill-storage", "--kindle", str(kindle_no_ver)]
            )
            self.assertNotEqual(code_nv, 0)
            self.assertIn("system/version.txt", err_nv)

    def test_fill_storage_refuses_non_kindle_and_system_paths(self):
        # 1. Plain non-Kindle directory
        non_kindle = self.tmp_path / "not_a_kindle"
        non_kindle.mkdir()
        code, _, stderr = run_cli_in_process(
            backup_and_stage, ["fill-storage", "--kindle", str(non_kindle), "--leave-mb", "200"]
        )
        self.assertNotEqual(code, 0)
        self.assertIn("Refusing to operate", stderr)
        self.assertFalse((non_kindle / ".ota_filler").exists())

        # 2. Host OS root (C:\ on Windows, / on POSIX)
        sys_root = "C:\\" if platform.system() == "Windows" else "/"
        code_root, _, stderr_root = run_cli_in_process(
            backup_and_stage, ["fill-storage", "--kindle", sys_root, "--leave-mb", "200"]
        )
        self.assertNotEqual(code_root, 0)
        self.assertIn("Refusing to operate", stderr_root)

        # 3. User home directory
        code_home, _, stderr_home = run_cli_in_process(
            backup_and_stage, ["fill-storage", "--kindle", str(Path.home()), "--leave-mb", "200"]
        )
        self.assertNotEqual(code_home, 0)
        self.assertIn("Refusing to operate", stderr_home)

        # 4. Directory containing host OS markers even with Kindle files
        fake_sys = create_mock_kindle(self.tmp_path / "fake_sys_drive")
        (fake_sys / "Windows" / "System32").mkdir(parents=True)
        code_sys, _, stderr_sys = run_cli_in_process(
            backup_and_stage, ["fill-storage", "--kindle", str(fake_sys), "--leave-mb", "200"]
        )
        self.assertNotEqual(code_sys, 0)
        self.assertIn("Refusing to operate", stderr_sys)

    def test_fill_storage_and_clean_filler_cycle(self):
        Usage = namedtuple("Usage", ["total", "used", "free"])
        mb = 1024 * 1024
        # Simulate a Kindle with 80 MB free; default --leave-mb (75) should write exactly 5 MB (2+2+1 MB)
        fake_usage_before = Usage(total=4096 * mb, used=4016 * mb, free=80 * mb)
        fake_usage_after = Usage(total=4096 * mb, used=4021 * mb, free=75 * mb)

        with self._mock_kindle_volume(
            self.kindle,
            usage_side_effect=[fake_usage_before, fake_usage_before, fake_usage_after],
        ):
            code, stdout, stderr = run_cli_in_process(
                backup_and_stage,
                [
                    "fill-storage",
                    "--kindle",
                    str(self.kindle),
                    "--chunk-mb",
                    "2",
                    "--json",
                ],
            )
        self.assertEqual(code, 0, msg=stderr)
        res = json.loads(stdout)
        self.assertEqual(res["leave_mb_requested"], 75)
        self.assertEqual(res["bytes_written"], 5 * mb)
        self.assertEqual(len(res["files_created"]), 3)  # 2MB + 2MB + 1MB
        filler_dir = self.kindle / ".ota_filler"
        self.assertTrue(filler_dir.is_dir())
        self.assertTrue((filler_dir / "README.txt").is_file())
        self.assertEqual((filler_dir / "filler_0001.bin").stat().st_size, 2 * mb)
        self.assertEqual((filler_dir / "filler_0002.bin").stat().st_size, 2 * mb)
        self.assertEqual((filler_dir / "filler_0003.bin").stat().st_size, 1 * mb)

        # Clean filler removes ONLY .ota_filler and leaves Kindle documents untouched
        with self._mock_kindle_volume(self.kindle, usage=fake_usage_before):
            code_c, out_c, err_c = run_cli_in_process(
                backup_and_stage, ["clean-filler", "--kindle", str(self.kindle), "--json"]
            )
            self.assertEqual(code_c, 0, msg=err_c)
            clean_res = json.loads(out_c)
            self.assertTrue(clean_res["found"])
            self.assertEqual(clean_res["files_removed"], 4)  # 3 .bin + README.txt
            self.assertGreaterEqual(clean_res["bytes_reclaimed"], 5 * mb)
            self.assertFalse(filler_dir.exists())
            self.assertTrue((self.kindle / "documents" / "My Clippings.txt").is_file())
            self.assertTrue((self.kindle / "system" / "version.txt").is_file())

            # Second clean-filler is idempotent
            code_c2, out_c2, _ = run_cli_in_process(
                backup_and_stage, ["clean-filler", "--kindle", str(self.kindle), "--json"]
            )
            self.assertEqual(code_c2, 0)
            self.assertFalse(json.loads(out_c2)["found"])

    def test_fill_storage_skips_when_already_below_leave_mb(self):
        Usage = namedtuple("Usage", ["total", "used", "free"])
        mb = 1024 * 1024
        low_usage = Usage(total=4096 * mb, used=4036 * mb, free=60 * mb)

        with self._mock_kindle_volume(self.kindle, usage=low_usage):
            code, stdout, stderr = run_cli_in_process(
                backup_and_stage,
                ["fill-storage", "--kindle", str(self.kindle), "--json"],
            )
        self.assertEqual(code, 0, msg=stderr)
        res = json.loads(stdout)
        self.assertEqual(res["leave_mb_requested"], 75)
        self.assertEqual(res["bytes_written"], 0)
        self.assertEqual(res["files_created"], [])
        self.assertFalse((self.kindle / ".ota_filler").exists())

    def test_subprocess_cli_smoke(self):
        dest_root = self.tmp_path / "cli_backups"
        proc = subprocess.run(
            [
                sys.executable,
                str(STAGE_SCRIPT),
                "backup",
                "--kindle",
                str(self.kindle),
                "--dest",
                str(dest_root),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Kindle Backup Complete", proc.stdout)
        self.assertIn("Verified      : YES", proc.stdout)


if __name__ == "__main__":
    unittest.main()
