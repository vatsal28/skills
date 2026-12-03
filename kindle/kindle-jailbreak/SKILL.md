---
name: kindle-jailbreak
description: >-
  Guides everyday users on Windows, macOS, and Linux step-by-step through safely
  checking Kindle compatibility, backing up books and clippings, blocking OTA
  updates, jailbreaking supported Kindles using live-verified kindlemodding.org
  exploits, and installing KOReader. Use this skill whenever the user wants to
  inspect, jailbreak, mod, install KOReader on, safely unjailbreak/reset, or
  unlock features on an Amazon Kindle.
---

# Kindle Jailbreak & KOReader Assistant

Walk the user safely through checking, backing up, jailbreaking, and setting up **KOReader** on an Amazon Kindle across **Windows, macOS, and Linux** (supporting both older USB Mass Storage Kindles and newer MTP Kindles).

## Non-Negotiable Safety Rules

1. **Always verify live before acting.** Exploit support, firmware cutoffs, and download URLs change frequently. Before recommending or running any exploit, verify the user's exact model and firmware live on [kindlemodding.org/jailbreak-wizard.html](https://kindlemodding.org/jailbreak-wizard.html) (or live `jailbreaks.json` / `models.json`). Never rely solely on cached matrices or memorized links.
2. **Read-only inspect first; back up before writing.** Never stage files, create filler, or delete anything until the Kindle has been inspected and `documents/` (books + `My Clippings.txt`) has been backed up and verified.
3. **Never attempt firmware downgrades or mismatched exploits.** You cannot downgrade an unjailbroken Kindle. If the live wizard shows no jailbreak for the user's model/firmware, **stop immediately** and offer the no-jailbreak guide.
4. **One physical tap at a time.** When the user is interacting with the Kindle screen, give **one** clear physical action per turn and wait for confirmation before giving the next step.
5. **Never advise a blind factory reset on a jailbroken Kindle.** Resetting while OTA binaries are renamed can strand the device in an "Update Failed" state (especially on legacy `renameotabin` stacks). Always check the reset rules first.
6. **Legal sources only.** When recommending book catalogs for KOReader, recommend only DRM-free personal libraries and legal public-domain OPDS feeds (Standard Ebooks, Project Gutenberg).

---

## Bundled Scripts & References

All scripts use **Python 3.8+ standard library only** (zero external `pip` dependencies). Paths below are relative to this skill directory:

- **Scripts:**
  - [scripts/inspect_kindle.py](./scripts/inspect_kindle.py) — Strictly read-only inspector (auto-discovers USB Mass Storage Kindles, parses `system/version.txt`, checks free space & existing mod markers, and probes OS USB/MTP when no drive mounts).
  - [scripts/backup_and_stage.py](./scripts/backup_and_stage.py) — Safety-gated helper (`backup`, `stage-zip`, `fill-storage`, `clean-filler`) that refuses non-Kindle drives, preserves hidden dotfiles, blocks zip-slip/symlinks, and verifies file sizes.
- **References (read on demand for each phase):**
  - [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) — Cross-platform USB cable checks, mount points, hidden dotfiles pitfalls, safe-eject commands, and full MTP workflows (Windows Explorer, macOS OpenMTP, Linux GVfs/`jmtpfs`).
  - [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) — Model/serial decoding, EOL vs. active firmware matrix, modern `hdnext`/`jb.sh` exploits vs. legacy stacks, OTA rules, and safe unjailbreak procedures.
  - [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) — Modern `;kpm` KOReader install, legacy KUAL/MRPI fallback, immediate reader wins (PDF reflow, OPDS, wireless transfer, Devanagari/custom fonts, sleep screens), safe reset, and no-jailbreak fallbacks.

---

## Step-by-Step Interactive Workflow

Execute each step in order. Do not skip safety gates.

### Step 1: Detect OS, Check USB Cable, and Inspect the Kindle (Read-Only)

1. Remind the user to turn **Airplane Mode ON** on the Kindle right now (prevents surprise background Amazon updates while checking) and plug it in using a **data-sync USB cable** (directly into the computer, with the Kindle screen unlocked).
2. Run the strictly read-only inspector from the skill directory (use `python` on Windows if `python3` is unavailable):
   ```bash
   python3 scripts/inspect_kindle.py --json
   ```
   *(Optional flags: `--path <mount_path>` to target a specific mount, `--no-usb-probe` to skip USB/MTP probing.)*
3. Branch cleanly based on the exit code and JSON output:
   - **Exit `0` (USB Mass Storage Kindle found):** Record `mount_path`, `firmware.firmware_version`, `firmware.build_number`, `storage.free_mb`, `documents`, and `markers`.
     - If `markers.already_jailbroken_likely` is `true` (e.g., `documents/JAILBROKEN.txt`, `koreader/`, `extensions/`), tell the user what was found and ask whether they want to jump to **Step 7 (KOReader & Quick Wins)** or migrate a legacy jailbreak (`migration.sh` in [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md)).
   - **Exit `1` + `mtp_detected: true` (MTP Kindle — Scribe, 2024 Basic/Paperwhite 12th Gen, Colorsoft):**
     Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) immediately. **Never fail silently or run drive-letter scripts.** Explain clearly that newer Kindles use MTP (no drive letter on Windows; no native Finder support on macOS, so recommend **OpenMTP** and closing Calibre/Send to Kindle first; Linux uses GVfs/`gio` or `jmtpfs`), and switch to guided MTP file steps alongside the on-device UI.
   - **Exit `1` + `mtp_detected: false` (No USB hardware seen):**
     Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) Rule #0 and walk the user through unlocking the Kindle screen, trying a different data-sync cable, and bypassing USB hubs before retrying.
   - **Exit `2`:** Invalid `--path` was passed; verify the mount path and retry.

### Step 2: Confirm Exact Device Facts & Live-Verify Compatibility (STOP GATE)

1. Read [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md).
2. Confirm these **4 facts** with the user (use `Three Dots (⋮) → Settings → Device options → Device info` on the Kindle—especially for MTP Kindles or to get the serial number):
   - **Serial Number prefix** (first 8 characters — decode model code per [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md): `G...` uses chars 4–6; hex `0`–`F` uses chars 3–4).
   - **Exact Firmware Version & 10-digit build number** (e.g., `5.16.2.1.1 (4097490002)`).
   - **Registration status** (registered to an Amazon account vs. unregistered/blacklisted).
   - **Lockscreen Ads / Special Offers** (enabled or not).
3. **Live Verification (Mandatory):** Check the user's exact model + firmware against live [https://kindlemodding.org/jailbreak-wizard.html](https://kindlemodding.org/jailbreak-wizard.html) (or fetch `https://kindlemodding.org/jailbreaks.json` and `https://kindlemodding.org/models.json`) and open the chosen exploit's live guide on `kindlemodding.org` to confirm current steps and download URLs.
4. **STOP GATE — If Un-Jailbreakable:**
   If the live wizard reports no available jailbreak (for example, unsupported 2025/2026 models or a newly patched firmware):
   - **Stop immediately.** Do not test mismatched exploits or suggest downgrading.
   - If the user wants to wait for a future exploit, help them freeze their firmware (Airplane Mode + delete root `update*.bin` / `update.bin.tmp.partial` + storage filler).
   - Immediately offer the **No-Jailbreak Fallback Guide** in [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) (Send to Kindle, Calibre, and native `/fonts` custom fonts).

### Step 3: Back Up Books & Clippings Before Touching Any File

1. **USB Mass Storage Kindles:** Run a verified backup of `documents/` (books and `My Clippings.txt`):
   ```bash
   python3 scripts/backup_and_stage.py backup --kindle "<KINDLE_PATH>"
   ```
   *(Optional flags: `--dest <backup_parent_dir>` — defaults to `~/kindle-backups/<YYYYMMDD-HHMMSS>`; `--extra <rel_folder>` repeatable for extra folders like `fonts`; `--json`.)*
2. **MTP Kindles:** Guide the user to copy the Kindle's `documents/` folder (especially `My Clippings.txt`) to a safe local folder on their computer via Windows Explorer, macOS OpenMTP, or Linux file manager.
3. **Validation Gate:** Confirm the backup destination path, file count, and `My Clippings.txt` verification (`backup_manifest.json` on UMS, or user confirmation on MTP) before making any change on the Kindle.

### Step 4: Apply OTA Update Protection Cleanly

Check the user's model EOL status and selected exploit exceptions in [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md):

1. **Delete staged updates first:** Check the Kindle root directory for any `update*.bin`, `update.bin.tmp.partial`, or `*.bin.tmp` files and remove them before enabling Wi-Fi.
2. **Decide whether storage filler is needed:**
   - **Skip filler on EOL devices already on their final firmware** (e.g., `KT3`/`SY69JL`, `PW3`, `KOA`, `KOA2` on `5.16.2.1.1`; `KOA3` on `5.18.2`) — they do not receive newer major firmware. *(If an EOL device is below its final firmware, treat it like an active device.)*
   - **Skip filler for exploit exceptions:** **Never** fill storage for **SpringBreak** (fails if disk is full); **Shadow** runs offline over USB/MTP so filler is unnecessary (keep Airplane Mode on).
   - **Apply filler on active models that require Wi-Fi during the exploit** (leaving **50–90 MB** free):
     - **USB Mass Storage Kindles:**
       ```bash
       python3 scripts/backup_and_stage.py fill-storage --kindle "<KINDLE_PATH>" --leave-mb 75
       ```
       *(Writes safe, reversible chunks inside `<KINDLE_PATH>/.ota_filler/`. Optional flags: `--chunk-mb 50`, `--max-fill-mb <N>`, `--json`.)*
     - **MTP Kindles:** Guide the user to copy MTP dummy files (see [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) & [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md)) until ~50–90 MB remains free.

### Step 5: Download Verified Official Payload & Stage Safely (Preserving Dotfiles)

1. Confirm the exact payload format and official download URL from the live `kindlemodding.org` exploit page (e.g., `github.com/KindleModding/...` releases).
   - *Note:* PC-free browser exploits (**Véra**, **Sanctuary**) skip USB file staging and jump directly to Step 6. Single-file sideloads (e.g., **SpiderCat** `spidercat.azw3` → `documents/`) and custom-workflow exploits (**SpringBreak**, **Shadow**, and **AdBreak**, which patches a local copy of `system/.assets` rather than extracting to Kindle root) follow their live `kindlemodding.org` guide.
2. **For root-extracted `.zip` payloads on USB Mass Storage Kindles (e.g., WinterBreak2 `wb2.zip`, Nosebleed `nosebleed.zip`):**
   - Always preview with `--dry-run` first, then stage with `stage-zip` (validates against zip-slip/symlinks, extracts locally first, copies **all hidden dotfiles/dot-directories** such as `.active_content_sandbox`, and verifies byte sizes):
     ```bash
     python3 scripts/backup_and_stage.py stage-zip --zip "<LOCAL_ZIP_PATH>" --kindle "<KINDLE_PATH>" --dry-run
     python3 scripts/backup_and_stage.py stage-zip --zip "<LOCAL_ZIP_PATH>" --kindle "<KINDLE_PATH>"
     ```
3. **For `.tar.gz` payloads (e.g., WinterBreak) or MTP Kindles:**
   - Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) Section 2B & Section 3.
   - Always extract to a **local temporary folder** on the computer first (never directly onto the Kindle).
   - Reveal and preserve hidden dotfiles (`Cmd+Shift+.` / `cp -a src/. dest/` on macOS, `Ctrl+H` / `cp -a src/. dest/` on Linux, **View → Show → Hidden items** / `Copy-Item -Force` on Windows, or hidden files enabled in OpenMTP). **Never use `cp -r src/* dest/`.**
4. **Validation Gate:** Verify the staged manifest — especially any hidden folders like `.active_content_sandbox` — actually landed on the Kindle root before ejecting.

### Step 6: Safe Eject & One-Tap-at-a-Time On-Device Execution

1. **Mandatory Safe Eject:**
   - On UMS Kindles, run the OS-specific safe-eject command from [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) (`Shell.Application` Eject on Windows, `diskutil eject` on macOS, `sync` + `udisksctl` on Linux) and tell the user: *"Wait until the Kindle screen leaves 'USB Drive Mode', then unplug the cable."*
   - On MTP Kindles, wait for all copy bars to finish and close OpenMTP (or unmount `gio`/`jmtpfs`) before unplugging.
2. **Guide ONE physical step per turn:** Follow the live `kindlemodding.org` exploit instructions one tap at a time (e.g., toggle Wi-Fi only at the exact moment required → confirm; open browser/book/store → confirm; trigger payload → wait for completion). Do not bundle multiple screen actions together.
3. **Validation Gate — Confirm Jailbreak Succeeded:**
   - On modern `hdnext` / `jb.sh` exploits, verify the jailbreak completed cleanly (`documents/JAILBROKEN.txt` created; optionally re-run `scripts/inspect_kindle.py` when next plugged in to confirm).
   - Remove any stray root `update*.bin` / `update.bin.tmp.partial` files **first**, confirm OTA blocking is active, and then clean up `.ota_filler/` if it was used:
     ```bash
     python3 scripts/backup_and_stage.py clean-filler --kindle "<KINDLE_PATH>"
     ```
   - **Trash Bin Gotcha:** If the user deleted filler files manually in Finder or File Explorer, remind them to **empty the computer's Trash / Recycle Bin while the Kindle is still plugged in** before ejecting so `.Trashes` / `$RECYCLE.BIN` does not cause `libarchive` or out-of-space errors during KOReader installation.

### Step 7: Install KOReader & Set Up Quick Reader Wins

Read [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) and walk the user through installation:

1. **Modern `hdnext` / KPM Flow (Recommended):**
   - Confirm the Kindle has been **rebooted once** after jailbreaking, OTA blocking is active, real free space is available, and Wi-Fi is connected.
   - Guide **one Kindle Home search-bar command at a time**:
     1. Type `;kpm update` and press Enter → wait for it to return to Home.
     2. Type `;kpm install koreader` and press Enter → wait for download/extraction and return to Home.
     3. Tap the new **KOReader** scriptlet in the Library (or type `;kpm launch koreader` in the search bar).
2. **Legacy / Offline Fallback (KUAL + MRPI):**
   - If the Kindle is on a legacy stack without KPM (or installing offline), follow Section 2 of [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) and match the exact KOReader architecture (`koreader-kindlehf` for FW `>= 5.16.3`, `koreader-kindlepw2` for `< 5.16.3`, `koreader-kindle` for legacy devices).
3. **Offer Immediate Quick Wins:** Once KOReader opens, ask which 1–2 upgrades they want to set up right away (full steps in [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md)):
   - **PDF Auto-Crop & Reflow** (plus Forced OCR for scanned PDFs) & native EPUB/CBZ reading
   - **Free legal public-domain OPDS catalogs** (Standard Ebooks, Project Gutenberg)
   - **Wireless book transfers** (Calibre wireless, Calibre OPDS Content Server, KOReader SSH/SFTP)
   - **Custom / transparent PNG sleep screens**, **custom fonts** (including Devanagari & regional Indic scripts via HarfBuzz), custom gestures, and local reading stats

### Step 8: Safe Unjailbreak & Factory Reset (If Requested)

If the user ever asks to remove KOReader, unjailbreak, or factory reset a jailbroken Kindle:
- Remind them they can uninstall just KOReader (`;kpm uninstall koreader`) without unjailbreaking.
- Before any factory reset, read Section 4 of [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) and Rule B of [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md):
  1. Explicitly restore OTA binaries first (`ota.sh` / Jobman on modern `hdnext`, or **KUAL → Rename OTA Binaries → Restore** on legacy stacks).
  2. Flash the matching official stock `.bin` firmware before running Factory Reset.
  3. If they already accidentally reset a jailbroken Kindle, guide them calmly to the official **"Recovering From a Reset"** guide on `kindlemodding.org`.
