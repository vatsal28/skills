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

## Communication Style (Strict)

- **Be ultra-concise.** Never output walls of text, bullet dumps, or internal narration ("I fetched the skill...", "Step 1: Read-Only Inspection Results...", "Now verifying...").
- **Silent happy path in Step 1:** If `inspect_kindle.py` detects the Kindle cleanly and it is not already jailbroken, **do NOT print an inspection report** — silently proceed straight to Step 2 (live `kindlemodding.org` lookup). Only pause and speak in Step 1 if there is an issue (not detected, MTP-only, or already jailbroken).
- **Auto-infer before asking — NEVER ask redundant questions:**
  - **Firmware:** Already read from `system/version.txt` (`firmware.firmware_version` / `firmware.build_number`) — **never** ask the user to confirm it.
  - **Model / Serial:** Read automatically from `inspect_kindle.py` (`device_identity.device_code` / `serial_prefix`, or top-level `usb_devices` / `mtp_probe.device_identities`) and map against live `models.json`. **Only** ask the user for their serial prefix or model if USB detection returned `detected: false`.
  - **Registration & Lockscreen Ads:** Check live `jailbreaks.json` first. **Only** ask about Amazon registration or lockscreen ads if the top matching exploit actually requires them (`WinterBreak` / `SpringBreak` require registration; `AdBreak` requires registration + ads — check `has_ad_assets` as an ad hint first). If a registration-free, ad-free exploit matches (**WinterBreak2**, **SpiderCat**, **Véra**, **Nosebleed**, **Sanctuary**, **Shadow**), **do NOT ask about registration or ads at all.**
  - **Empty `documents/`:** If `documents.file_count == 0`, silently skip backup without mentioning it.
- **Short, direct prompts + transparent pre-write confirmation:**
  - When you need information from the user, output **only** a 1-line status + the direct question(s). No preamble paragraphs, and no eject warnings unless the user actually needs to unplug to check Device Info.
  - Before writing ANY files to the Kindle, keep the prompt to **2–3 short lines** AND explicitly name **the exact files/folders to be copied and the exact destination path**, for example:
    > Detected: **Kindle 8th Gen (KT3)** on `5.16.2.1.1` — compatible with **WinterBreak2** (no Amazon account or ads needed).
    > Ready to download `wb2.zip` and copy `winterbreak2/dialoger.html` -> `/Volumes/Kindle/winterbreak2/`?
  - Keep every subsequent turn equally crisp: **1 short line per physical tap**, then wait for the user's reply.

## Non-Negotiable Safety Rules

1. **Always verify live before acting.** Exploit support, firmware cutoffs, and download URLs change frequently. Before recommending or running any exploit, verify the user's exact model and firmware live on [kindlemodding.org/jailbreak-wizard.html](https://kindlemodding.org/jailbreak-wizard.html) (or live `jailbreaks.json` / `models.json`). Never rely solely on cached matrices or memorized links.
2. **Read-only inspect first; back up before writing.** Never stage files, create filler, or delete anything until the Kindle has been inspected and any non-empty `documents/` folder (books + `My Clippings.txt`) has been backed up and verified.
3. **Never attempt firmware downgrades or mismatched exploits.** You cannot downgrade an unjailbroken Kindle. If the live wizard shows no jailbreak for the user's model/firmware, **stop immediately** and offer the no-jailbreak guide.
4. **One physical tap at a time.** When the user is interacting with the Kindle screen, give **one** clear physical action per turn and wait for confirmation before giving the next step.
5. **Never advise a blind factory reset on a jailbroken Kindle.** Resetting while OTA binaries are renamed can strand the device in an "Update Failed" state (especially on legacy `renameotabin` stacks). Always check the reset rules and verify MD5 checksums on any stock `.bin` firmware first.
6. **Legal sources only.** When recommending book catalogs for KOReader, recommend only DRM-free personal libraries and legal public-domain sources (free **Project Gutenberg** OPDS catalog; **Standard Ebooks** offers free browser EPUBs while its OPDS feed requires Patrons Circle).

---

## Bundled Scripts & References

All scripts use **Python 3.8+ standard library only** (zero external `pip` dependencies). If Python 3.8+ is missing (common on Windows where `python` opens the Microsoft Store stub), either help install Python from [python.org](https://www.python.org/downloads/), run the equivalent read-only inspection and dotfile-safe copy via native OS commands following the exact same safety rules, or link the user to the manual [kindlemodding.org](https://kindlemodding.org/jailbreak-wizard.html) wizard. Paths below are relative to this skill directory:

- **Scripts:**
  - [scripts/inspect_kindle.py](./scripts/inspect_kindle.py) — Strictly read-only inspector (auto-discovers USB Mass Storage Kindles, reads USB serial/device code, parses `system/version.txt`, checks `system/.assets`, free space, `documents/` count, and mod markers, and probes OS USB/MTP when no drive mounts).
  - [scripts/backup_and_stage.py](./scripts/backup_and_stage.py) — Safety-gated helper (`backup`, `stage-zip`, `fill-storage`, `clean-filler`) enforcing real volume-mount verification (`<= 64 GiB`, non-system-drive, plus `system/version.txt` for `fill-storage`), dotfile preservation, zip-slip/symlink blocking, and size verification.
- **References (read silently on demand for each phase):**
  - [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) — Cross-platform USB cable checks, mount points, hidden dotfiles pitfalls, safe-eject commands, and full MTP workflows (Windows Explorer, macOS OpenMTP, Linux GVfs/`jmtpfs`).
  - [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) — Model/serial decoding, EOL vs. active firmware matrix, modern `hdnext`/`jb.sh` exploits vs. legacy stacks, OTA rules, and safe unjailbreak procedures.
  - [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) — Modern `;kpm` KOReader install, legacy KUAL/MRPI fallback, immediate reader wins (PDF reflow, OPDS, wireless transfer, Devanagari/custom fonts, sleep screens), safe reset, and no-jailbreak fallbacks.

---

## Step-by-Step Interactive Workflow

Execute each step in order. Do not skip safety gates, and follow **Communication Style (Strict)** at every turn.

### Step 1: Silently Inspect the Kindle (Read-Only)

1. Run the strictly read-only inspector silently from the skill directory (use `python` on Windows if `python3` is unavailable; if Python 3.8+ is missing or opens the Microsoft Store stub, fall back cleanly as noted in **Bundled Scripts & References**):
   ```bash
   python3 scripts/inspect_kindle.py --json
   ```
   *(Optional flags: `--path <mount_path>` to target a specific mount, `--no-usb-probe` to skip USB/MTP probing.)*
2. Branch cleanly based on exit code and JSON output:
   - **Exit `0` + `markers.already_jailbroken_likely` is `false` (Happy Path):**
     **Say nothing to the user yet.** Silently record `mount_path`, `device_identity` (`detected`, `device_code`, `serial_prefix`), `firmware` (`firmware_version`, `build_number`), `storage.free_mb`, `documents.file_count`, `has_ad_assets`, and `markers`, and go straight to **Step 2**.
   - **Exit `0` + `markers.already_jailbroken_likely` is `true`:**
     Send 1–2 short lines noting the existing jailbreak/mod marker found and asking whether they want to jump to **Step 7 (KOReader & Quick Wins)** or migrate a legacy stack (`migration.sh` in [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md)).
   - **Exit `1` + `mtp_detected: true` (MTP Kindle — Scribe, 2024 Basic/Paperwhite 12th Gen, Colorsoft):**
     Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) silently. Check `mtp_probe.device_identities` (you may already have `device_code`!). **Never fail silently or run drive-letter scripts.** Briefly tell the user their Kindle is in MTP mode (on macOS, recommend **OpenMTP** and closing Calibre/Send to Kindle first) and ask **only** for the missing info (firmware version from `⋮ → Settings → Device options → Device info`, plus serial prefix only if `mtp_probe.device_identities` is empty).
   - **Exit `1` + `mtp_detected: false` (No USB hardware seen):**
     Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) Rule #0. Send one short message asking them to unlock the Kindle screen, use a known data-sync USB cable plugged directly into the computer, and reply when plugged in.
   - **Exit `2`:** Invalid `--path` was passed; verify the mount path and retry.

### Step 2: Auto-Infer Device & Live-Verify Compatibility (STOP GATE)

1. Silently read [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) and live-check `https://kindlemodding.org/models.json` and `https://kindlemodding.org/jailbreaks.json` (or [https://kindlemodding.org/jailbreak-wizard.html](https://kindlemodding.org/jailbreak-wizard.html)).
2. Resolve device identity silently before speaking:
   - **Model:** Map `device_identity.device_code` (or `usb_devices[0].device_code` / `mtp_probe.device_identities[0].device_code`) directly against live `models.json`. Only ask for the first 8 characters of the Serial Number (or back-shell model) if no `device_code` was detected.
   - **Firmware:** Use `firmware.firmware_version` (and `firmware.build_number`) already read in Step 1 — **never** ask the user to confirm it. Only ask for `Device info` if `version.txt` was unavailable (e.g., MTP).
   - **Registration & Ads:** Check the highest-priority matching exploit in live `jailbreaks.json`. If a registration-free, ad-free exploit matches (**WinterBreak2**, **SpiderCat**, **Véra**, **Nosebleed**, **Sanctuary**, **Shadow**), **skip registration/ad questions completely.** Only ask if every matching exploit requires registration (`WinterBreak`, `SpringBreak`) or lockscreen ads (`AdBreak` — use `has_ad_assets` as an initial hint).
3. Open the chosen exploit's live guide on `kindlemodding.org` to confirm current steps and official download URLs.
4. **STOP GATE — If Un-Jailbreakable:**
   If the live wizard reports no available jailbreak (e.g., unsupported 2025/2026 models or newly patched firmware):
   - **Stop immediately.** Do not test mismatched exploits or suggest downgrading.
   - In 2–3 short lines, report the model/firmware status and offer: (a) Airplane Mode + storage filler to freeze firmware for a future exploit, and (b) the **No-Jailbreak Fallback Guide** in [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) (Send to Kindle, Calibre, native `/fonts`).
5. **Happy Path Reply:** If everything is resolved and compatible, send just **2–3 short lines** summarizing the detected model, firmware, and matching exploit, and explicitly naming the exact files/folders and destination path you plan to write (plus backup if `documents.file_count > 0`) to confirm before writing.

### Step 3: Back Up Books & Clippings (Skip Silently If Empty)

1. **USB Mass Storage Kindles:**
   - If `documents.file_count == 0`, **silently skip backup** without mentioning it and continue straight to Step 4.
   - Otherwise, run a verified backup of `documents/` (books and `My Clippings.txt`):
     ```bash
     python3 scripts/backup_and_stage.py backup --kindle "<KINDLE_PATH>"
     ```
     *(Optional flags: `--dest <backup_parent_dir>` — defaults to `~/kindle-backups/<YYYYMMDD-HHMMSS>`; `--extra <rel_folder>` repeatable for extra folders like `fonts`; `--json`.)*
   - Verify `backup_manifest.json` succeeded (file count & `My Clippings.txt` if present) before writing anything to the Kindle.
2. **MTP Kindles:** Ask the user in 1 short line to copy `documents/` (including `My Clippings.txt`) to a safe local folder via Windows Explorer, macOS OpenMTP, or Linux file manager, and wait for confirmation if they have books/highlights to preserve.

### Step 4: Apply OTA Update Protection Cleanly

Check EOL status and exploit exceptions in [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md):

1. **Delete staged updates silently:** Check the Kindle root directory for any `update*.bin`, `update.bin.tmp.partial`, or `*.bin.tmp` files and remove them before enabling Wi-Fi. Remind the user to keep **Airplane Mode ON** until the exact step Wi-Fi is needed.
2. **Decide whether storage filler is needed:**
   - **Skip filler on EOL devices already on their final firmware** (e.g., `KT3`/`SY69JL`, `PW3`, `KOA`, `KOA2` on `5.16.2.1.1`; `KOA3` on `5.18.2`) — they do not receive newer major firmware. *(If an EOL device is below its final firmware, treat it like an active device.)*
   - **Skip filler for exploit exceptions:** **Never** fill storage for **SpringBreak** (fails if disk is full); **Shadow** runs offline over USB/MTP so filler is unnecessary (keep Airplane Mode on).
   - **Apply filler on active models that require Wi-Fi during the exploit** (leaving **50–90 MB** free):
     - **USB Mass Storage Kindles:**
       ```bash
       python3 scripts/backup_and_stage.py fill-storage --kindle "<KINDLE_PATH>" --leave-mb 75
       ```
       *(Writes safe, reversible chunks inside `<KINDLE_PATH>/.ota_filler/` after verifying a real `<= 64 GiB` non-system Kindle volume with `system/version.txt`. Optional flags: `--chunk-mb 50`, `--max-fill-mb <N>`, `--json`.)*
     - **MTP Kindles:** Guide the user briefly to copy MTP dummy files (see [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) & [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md)) until ~50–90 MB remains free.

### Step 5: Download Verified Official Payload & Stage Safely (Preserving Dotfiles)

1. Confirm the exact payload format and official download URL from the live `kindlemodding.org` exploit page (e.g., `github.com/KindleModding/...` releases).
   - *Note:* PC-free browser exploits (**Véra**, **Sanctuary**) skip USB file staging and jump directly to Step 6. Single-file sideloads (e.g., **SpiderCat** `spidercat.azw3` → `documents/`) and custom-workflow exploits (**SpringBreak**, **Shadow**, and **AdBreak**, which patches a local copy of `system/.assets` rather than extracting to Kindle root) follow their live `kindlemodding.org` guide.
2. **Pre-Write Confirmation:** Before copying any payload to the Kindle, show 1 concise confirmation line listing the exact files/folders and exact destination path (for `.zip` payloads, use `--dry-run` output to know the exact file list, e.g., `Ready to copy winterbreak2/dialoger.html -> /Volumes/Kindle/winterbreak2/?`) unless the user already approved that exact copy in Step 2.
3. **For root-extracted `.zip` payloads on USB Mass Storage Kindles (e.g., WinterBreak2 `wb2.zip`, Nosebleed `nosebleed.zip`):**
   - Run `--dry-run` first, then stage with `stage-zip` (enforces real volume-mount verification, blocks zip-slip/symlinks, extracts locally first, copies **all hidden dotfiles/dot-directories** such as `.active_content_sandbox`, and verifies byte sizes):
     ```bash
     python3 scripts/backup_and_stage.py stage-zip --zip "<LOCAL_ZIP_PATH>" --kindle "<KINDLE_PATH>" --dry-run
     python3 scripts/backup_and_stage.py stage-zip --zip "<LOCAL_ZIP_PATH>" --kindle "<KINDLE_PATH>"
     ```
4. **For `.tar.gz` payloads (e.g., WinterBreak) or MTP Kindles:**
   - Read [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) Section 2B & Section 3.
   - Always extract to a **local temporary folder** on the computer first (never directly onto the Kindle).
   - Reveal and preserve hidden dotfiles (`Cmd+Shift+.` / `cp -a src/. dest/` on macOS, `Ctrl+H` / `cp -a src/. dest/` on Linux, **View → Show → Hidden items** / `Copy-Item -Force` on Windows, or hidden files enabled in OpenMTP). **Never use `cp -r src/* dest/`.**
5. **Validation Gate:** Silently verify the staged manifest — especially any hidden folders like `.active_content_sandbox` — landed on the Kindle root before ejecting.

### Step 6: Safe Eject & One-Tap-at-a-Time On-Device Execution

1. **Mandatory Safe Eject:**
   - On UMS Kindles, run the OS-specific safe-eject command from [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) (`Shell.Application` Eject on Windows, `diskutil eject` on macOS, `sync` + `udisksctl` on Linux), then tell the user in 1 line: *"Wait for 'USB Drive Mode' to clear, then unplug your Kindle."*
   - On MTP Kindles, wait for copy bars to finish and close OpenMTP (or unmount `gio`/`jmtpfs`) before unplugging.
2. **Guide ONE physical step per turn (1 short line each):** Follow the live `kindlemodding.org` exploit instructions one tap at a time (e.g., enable Wi-Fi only at the exact step required → confirm; open browser/book/store → confirm; tap trigger → wait for completion). Never bundle multiple screen actions together.
3. **Validation Gate — Confirm Jailbreak Succeeded:**
   - On modern `hdnext` / `jb.sh` exploits, verify completion (`documents/JAILBROKEN.txt` created; optionally re-run `scripts/inspect_kindle.py` when next plugged in).
   - Remove any stray root `update*.bin` / `update.bin.tmp.partial` files **first**, confirm OTA blocking is active, and then clean up `.ota_filler/` if it was used:
     ```bash
     python3 scripts/backup_and_stage.py clean-filler --kindle "<KINDLE_PATH>"
     ```
   - **Trash Bin Gotcha:** If the user deleted filler files manually in Finder or File Explorer, remind them in 1 line to **empty Trash / Recycle Bin while the Kindle is still plugged in** before ejecting so `.Trashes` / `$RECYCLE.BIN` does not cause `libarchive` or out-of-space errors during KOReader installation.

### Step 7: Install KOReader & Set Up Quick Reader Wins

Read [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) silently and guide installation concisely:

1. **Modern `hdnext` / KPM Flow (Recommended):**
   - Ensure the Kindle has **rebooted once** after jailbreaking, OTA blocking is active, real free space is available, and Wi-Fi is connected.
   - Guide **one Kindle Home search-bar command per turn**:
     1. Type `;kpm update` and press Enter → wait for it to return to Home.
     2. Type `;kpm install koreader` and press Enter → wait for download/extraction and return to Home.
     3. Tap the new **KOReader** scriptlet in the Library (or type `;kpm launch koreader` in the search bar).
2. **Legacy / Offline Fallback (KUAL + MRPI):**
   - If the Kindle is on a legacy stack without KPM (or installing offline), follow Section 2 of [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) and match the exact KOReader architecture (`koreader-kindlehf` for FW `>= 5.16.3`, `koreader-kindlepw2` for `< 5.16.3`, `koreader-kindle` for legacy devices).
3. **Offer Quick Wins (keep it brief):** Once KOReader opens, ask in 2–3 short lines which upgrade they want next (full steps in [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md)):
   - **PDF Auto-Crop & Reflow** (+ Forced OCR for scans) & native EPUB/CBZ reading
   - **Free legal public-domain OPDS catalog** (**Project Gutenberg** is free; **Standard Ebooks** offers free browser EPUBs while its OPDS catalog requires Patrons Circle)
   - **Wireless book transfers** (Calibre wireless, Calibre OPDS Content Server, KOReader SSH/SFTP)
   - **Custom / transparent sleep screens**, **custom fonts** (including Devanagari & regional Indic scripts via HarfBuzz), gestures, and local reading stats

### Step 8: Safe Unjailbreak & Factory Reset (If Requested)

If the user ever asks to remove KOReader, unjailbreak, or factory reset a jailbroken Kindle:
- Note they can uninstall just KOReader (`;kpm uninstall koreader`) without unjailbreaking.
- Before any factory reset, read Section 4 of [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) and Rule B of [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md):
  1. Explicitly restore OTA binaries first (`ota.sh` / Jobman on modern `hdnext`, or **KUAL → Rename OTA Binaries → Restore** on legacy stacks).
  2. Download the matching/newer stock `.bin` firmware from FTVDB, **verify its published MD5 checksum** (`certutil -hashfile <file>.bin MD5` on Windows, `md5 <file>.bin` on macOS, `md5sum <file>.bin` on Linux — required because jailbroken Kindles trust the public jailbreak signing key), then copy and flash it before running Factory Reset.
  3. If they already accidentally reset a jailbroken Kindle, guide them calmly to the official **"Recovering From a Reset"** guide on `kindlemodding.org`.
