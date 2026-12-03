# KOReader, Post-Jailbreak Setup, Safe Reset, and No-Jailbreak Fallbacks

> **Live-check rule:** Package names, KPM subcommands, and recovery instructions evolve over time. Always confirm current commands and links on [kindlemodding.org](https://kindlemodding.org/) before instructing a user to run destructive or system-level steps.

---

## 1. Installing KOReader: Modern KPM Flow (Recommended)

Modern Kindle jailbreaks built on the **`hdnext` / `jb.sh`** stack include **KPM (Kindle Package Manager)**, which installs KOReader directly on the Kindle over Wi-Fi without manually downloading archives or setting up KUAL/MRPI.

### Prerequisites
1. **Reboot once after jailbreaking:** Ensure the Kindle has been restarted at least once since finishing the jailbreak/hotfix so the `hdnext` environment is initialized.
2. **Confirm OTA updates are blocked, then enable Wi-Fi:** Turn off Airplane Mode and connect to Wi-Fi *only after* verifying your jailbreak's OTA blocker is active.
3. **Verify real free space (Trash Bin gotcha):** If you used the **storage-filler method** to block updates before jailbreaking and then deleted the filler files over USB, **empty your computer's Trash / Recycle Bin while the Kindle is still plugged in** before ejecting. Otherwise, deleted files linger in hidden `.Trashes` / `$RECYCLE.BIN` folders on the Kindle and cause `libarchive` or out-of-space errors during KPM installation. Check free space on-device under **Settings → Device Options → Device Info**.

### Step-by-Step KPM Commands
Type each command into the **Kindle Home Screen search bar** and press **Enter/Return**:

1. **Refresh package sources** (fetches from `repo.kindlemodding.org`):
   ```text
   ;kpm update
   ```
   *Wait a few seconds—status text flashes briefly at the top of the screen, then the Kindle returns to the Home screen.*

2. **Install KOReader:**
   ```text
   ;kpm install koreader
   ```
   *Wait for the download and extraction to finish; the Kindle returns to the Home screen when complete.*

3. **Launch KOReader (two ways):**
   - **Tap the scriptlet icon:** `;kpm install koreader` automatically creates a KOReader launch scriptlet that appears like a book/item in your Kindle Library. Tap it to open KOReader.
   - **Or run the search bar command:**
     ```text
     ;kpm launch koreader
     ```

### Handy KPM Maintenance
- **Uninstall KOReader cleanly:** Type `;kpm uninstall koreader` in the Kindle search bar.
- **Re-sync / update sources:** Re-run `;kpm update` (check [kindlemodding.org](https://kindlemodding.org/) for any newer upgrade subcommands).

---

## 2. Fallback Manual Install: KOReader via KUAL & MRPI (Legacy / Offline Stacks)

Use this flow if the Kindle is on an older jailbreak without KPM (e.g., legacy Kindles or older Mesquito/Hotfix stacks) or if you are installing completely offline over USB.

> **Firmware 5.19.4+ caveat:** **KUAL is unsupported on firmware `5.19.4+`.** Devices on `5.19.4+` should use the modern `hdnext` / KPM stack (Section 1) instead. Legacy jailbreak users on supported firmwares can also migrate to `hdnext` using the official migration guide on [kindlemodding.org](https://kindlemodding.org/).

### Prerequisites: KUAL + MRPI
1. Obtain **MRPI** (MobileRead Package Installer) and the matching **KUAL** (Kindle Unified Application Launcher — coplate/hotfix variant matching your firmware/jailbreak) from [kindlemodding.org](https://kindlemodding.org/).
2. Copy the `extensions` and `mrpackages` folders to the Kindle USB root, and place the KUAL `.bin` installer inside `mrpackages/`.
3. Safely eject the Kindle, then type `;log mrpi` in the Kindle search bar to install KUAL into your Library.

### Critical Step: Pick the Correct KOReader Build Architecture
Download the matching Kindle `.zip` release from [KOReader GitHub Releases](https://github.com/koreader/koreader/releases):

| Kindle Firmware / Model | Required KOReader Package | Why |
| :--- | :--- | :--- |
| **Firmware ≥ 5.16.3** (all modern Kindles on 5.16.3+) | `koreader-kindlehf-v*.zip` | Amazon switched Kindle OS to a **hard-float (`hf`)** ABI starting in 5.16.3. Soft-float builds will not run. |
| **Firmware < 5.16.3** (Paperwhite 2 and newer, pre-5.16.3) | `koreader-kindlepw2-v*.zip` | Standard soft-float build for modern pre-5.16.3 devices. |
| **Legacy Kindles** (Kindle 4, Touch, Paperwhite 1) | `koreader-kindle-v*.zip` | Legacy architecture build (verify on the KOReader wiki/releases page). |

### Manual USB Installation Steps
1. **Extract the `.zip` on your computer first** (never unzip directly onto the Kindle drive).
2. You will see a `koreader` folder and an `extensions` folder.
3. Copy both to the **root directory** of the Kindle (merging `extensions/` if it already exists) so the layout is:
   - `<KINDLE_ROOT>/koreader/`
   - `<KINDLE_ROOT>/extensions/koreader/`
4. **Safely eject** and unplug the Kindle.
5. Open **KUAL** from your Kindle Library → tap **KOReader → Start KOReader**.
   - *Low-RAM tip:* If the stock Kindle UI causes memory or rendering glitches on older models, choose **Start KOReader (no framework)**.

---

## 3. Best Immediate Post-Install Wins for Everyday Readers

Once KOReader opens, these high-impact features immediately upgrade daily reading:

### 1. Native Multi-Format Support (EPUB, PDF, CBZ/CBR, DjVu, FB2, MOBI/AZW3)
- Drop DRM-free `.epub`, `.pdf`, `.cbz`, or `.cbr` files into a clean folder (such as `/documents/Books` or `/koreader/books`) and read them directly—no Amazon format conversion needed.
- Tap the top edge of the screen to open the **Top Menu**, and the bottom edge for quick reading controls.

### 2. PDF Auto-Crop & Reflow
Fixed-layout PDFs are painful on stock Kindles; KOReader fixes them in two ways:
- **Auto-Crop Margins (Best for papers, tables, equations, and multi-column PDFs):**
  - Open the PDF → **Top Menu → Page/Crop settings → Crop mode → Auto**.
  - Trims empty white margins automatically so the actual text fills the e-ink screen without breaking complex layouts. (Manual crop and column zoom are also available here.)
- **PDF Reflow (Best for single-column books and articles):**
  - Open the PDF → **Bottom Menu → toggle Reflow → ON**.
  - Extracts the text into a dynamic, EPUB-like flow where you can resize fonts freely. For scanned image-only PDFs, enable **Forced OCR** in the document menu.

### 3. Free, Legal Public-Domain Books via Built-in OPDS Catalogs
**OPDS** lets you browse and download DRM-free books straight to your Kindle over Wi-Fi.
- **How to open:** In KOReader's File Browser, tap **Search (Magnifying Glass icon) → OPDS catalog**.
- **How to add a catalog:** Tap **`+`** (top-left), enter a name and feed URL:
  - **Project Gutenberg (Free OPDS catalog):**
    `https://m.gutenberg.org/ebooks.opds/`
    *(Note: Project Gutenberg's OPDS feed occasionally experiences brief maintenance windows—retry later if it temporarily times out.)*
  - **Standard Ebooks (Patrons Circle required for OPDS):**
    `https://standardebooks.org/feeds/opds`
    *(Important: Standard Ebooks' OPDS catalog is **not free**—it requires a **Patrons Circle** membership. Only their New Releases RSS/Atom feed and individual EPUB downloads via a web browser on [standardebooks.org](https://standardebooks.org/) are free.)*
- **Personal servers:** You can also point OPDS at your own **Calibre Content Server** (`http://<your-computer-ip>:8080/opds`), Kavita, Komga, or Calibre-Web.

### 4. Wireless Book Transfers (Calibre Wireless, OPDS, and SSH/SFTP)
Avoid plugging in cables every time you want a new book:
- **Calibre Wireless Device:**
  1. On your computer in Calibre: **Connect/share → Start wireless device connection**.
  2. On the Kindle in KOReader (same Wi-Fi): **Top Menu → Tools (wrench) → Calibre → Connect**.
  3. Push books directly from Calibre just like a wired device.
- **Calibre Content Server (HTTP/OPDS):** In Calibre, click **Connect/share → Start Content Server**, note the `IP:port` (default `8080`), and add `http://<IP>:8080/opds` in KOReader's OPDS catalog.
- **Built-in SSH / SFTP Server:** Enable **Top Menu → Network → SSH server** inside KOReader, then connect from a computer or phone using FileZilla, Cyberduck, `scp`, or a mobile SFTP app to drop books, fonts, or wallpapers wirelessly.
- **USB/MTP caveat while KOReader is running:** On newer Kindles, running KOReader pauses Amazon's background USB/MTP daemon (`volumd`). To transfer over a USB cable, exit back to the stock Kindle UI (or use wireless transfer / community KOReader MTP plugins).

### 5. Custom Lockscreens & Transparent Sleep Screens
Replace stock covers/ads with your current book cover, a rotating image folder, or a **transparent PNG sleep screen** that lets the page you were reading peek through:
- **Path:** **Top Menu → Gear (Settings) → Screen → Sleep screen → Wallpaper**.
- **Transparent overlay effect:** Put PNG images with transparent regions (sized to your Kindle's exact pixel resolution) in a folder on the Kindle, choose them as your wallpaper, then set **Border fill, rotation, and fit → No fill**.
- **Optional community plugins:** Plugins such as `customisablesleepscreen` can overlay live reading stats, chapter progress, battery level, or a casual 4-digit PIN lock on wake.

### 6. Custom Fonts (Including Devanagari / Hindi & Regional Indic Scripts)
KOReader uses its own **HarfBuzz** text-shaping engine, which renders complex scripts (Devanagari, Bengali, Tamil, Telugu, Malayalam, Arabic, etc.) much more accurately than stock Kindle firmware.
1. Download `.ttf` or `.otf` font files (for Devanagari/Hindi/Marathi/Sanskrit, **Noto Sans Devanagari** or **Noto Serif Devanagari** work cleanly).
2. Copy the font files into `<KINDLE_ROOT>/koreader/fonts/` (create the `fonts` folder inside `koreader/` if it does not exist).
3. Open an EPUB (or reflowed PDF) in KOReader → **Top Menu → Font → Font settings**, pick your font, and set **Kerning → Best** so conjuncts and vowel marks (matras) shape properly.

### 7. Custom Gestures & Private Reading Statistics
- **Gestures:** **Top Menu → Gear → Taps and gestures → Gesture manager**. Popular beginner shortcuts:
  - Left/right edge swipe up & down → Frontlight brightness / warmth
  - Corner tap or diagonal swipe → Toggle Night Mode, open Dictionary, jump to Last Document, or take a Screenshot
- **Reading Statistics:** **Top Menu → Tools → Reading statistics**. Tracks reading time, speed, daily calendar streaks, and finished books completely locally (no cloud telemetry).

---

## 4. Safe Unjailbreak & Factory Reset Guidance

### First: Ask Whether Unjailbreaking Is Even Needed
In most cases, **you do not need to unjailbreak**. A Kindle jailbreak is a one-time unlock, not a background app—it does not drain battery or slow down the device. If you just want a clean interface, you can uninstall KOReader (`;kpm uninstall koreader`) and keep reading normally in the stock Kindle UI.

### CRITICAL WARNING: Check How OTA Updates Were Blocked Before Resetting
Never blindly tap **Settings → Device Options → Factory Reset** on a jailbroken Kindle without first checking which stack blocked OTA updates:

| Stack / OTA Blocker Used | Factory Reset Risk | Safe Procedure |
| :--- | :--- | :--- |
| **Legacy `renameotabin` (via KUAL)** | **HIGH RISK.** Resetting while OTA binaries are renamed can break recovery/updates and trap the device in an "Update Failed" loop. | 1. Open **KUAL → Rename OTA Binaries → Restore**.<br>2. Keep **Airplane Mode ON** if you do not want an immediate stock update (or flash matching stock `.bin` if fully unjailbreaking).<br>3. Then run **Settings → Device Options → Factory Reset**. |
| **Modern `hdnext` / `jb.sh` (`kmc_reset.sh`)** | **Lower risk, still verify.** Modern `hdnext` patches `factory_reset` (via `kmc_reset.sh`) to restore binaries automatically, *except* in rootless installs (`ROOTLESS=1`) or older versions. | Explicitly restore OTA binaries first using the **`ota.sh` scriptlet** or **Jobman → "Enable OTA Updates"** (and if KUAL `renameotabin` was *ever* run, restore it first). Always verify current reset instructions on [kindlemodding.org](https://kindlemodding.org/) before resetting. |

### Full Unjailbreak (Returning 100% to Stock)
Follow the official order from [kindlemodding.org/jailbreaking/faq/unjailbreaking.html](https://kindlemodding.org/jailbreaking/faq/unjailbreaking.html):
1. **Restore OTA binaries first:** Run the **`ota.sh` scriptlet** or **Jobman → "Enable OTA Updates"** on `hdnext` (or **KUAL → Rename OTA Binaries → Restore** on legacy stacks).
2. **Download and verify the matching or newer official stock `.bin` firmware:** Download the official Amazon stock `.bin` for your exact Kindle model (e.g., via FTVDB / Amazon support).
   - **Security check (MANDATORY): Always verify the published MD5 hash before copying the `.bin` to the Kindle.** Because a jailbroken Kindle trusts the public jailbreak signing key, a tampered `.bin` would still install. Compare the output against the MD5 published on FTVDB:
     - **Windows:** `certutil -hashfile <file>.bin MD5`
     - **macOS:** `md5 <file>.bin`
     - **Linux:** `md5sum <file>.bin`
   - Once the MD5 matches, copy the `.bin` to the Kindle USB root, safely eject, and run **Update Your Kindle** (or reboot to apply) to overwrite remaining jailbreak modifications.
3. **Perform a Factory Reset last:** After the clean stock firmware update finishes, run **Settings → Device Options → Factory Reset**.
   - **Warning:** Installing newer stock firmware hands control back to Amazon and may **permanently prevent re-jailbreaking** if the firmware patches known exploits.

### If Someone Already Factory Reset Accidentally
If the Kindle is stuck on an error screen or refuses to update after an unsafe reset:
- Follow the official **"Recovering From a Reset"** guide on [kindlemodding.org](https://kindlemodding.org/).
- Do not panic—recovery typically involves identifying the exact model and firmware version, placing the matching stock `.bin` image onto the Kindle root in USB/recovery mode, and flashing a clean stock image.

---

## 5. No-Jailbreak Fallback Guide (When a Kindle Cannot Be Jailbroken)

If a user's Kindle is on a patched firmware with no current exploit—or they decide not to jailbreak—they can still get major quality-of-life upgrades safely on stock firmware:

1. **Send to Kindle (Web, Desktop App, Mobile App, or Email):**
   - Upload DRM-free `.epub`, `.pdf`, `.docx`, or `.txt` files at [amazon.com/sendtokindle](https://www.amazon.com/sendtokindle).
   - Amazon converts EPUBs automatically, delivers them over Wi-Fi, and preserves Whispersync highlights/bookmarks across devices.
2. **Calibre (Free Desktop E-Book Manager):**
   - Organize libraries, edit covers/metadata, convert EPUB → `.azw3` / `.kfx`, and sideload via USB (or email directly to the user's `@kindle.com` Send-to-Kindle address).
3. **Official Custom Fonts via `/fonts` (No Jailbreak Needed!):**
   - Modern stock Kindles natively support sideloaded TrueType (`.ttf`) and OpenType (`.otf`) fonts—including regional fonts like Devanagari.
   - Connect the Kindle via USB (on macOS with MTP Kindles, use **OpenMTP** or **Send to Kindle for Mac → Tools → USB File Manager**).
   - Copy the full font family (Regular, Bold, Italic, Bold Italic) directly into `<KINDLE_ROOT>/fonts/`.
   - Safely eject, open any book, and select your font under **Aa (Display Settings) → Font → Family**.
   - *Note:* Send-to-Kindle cloud delivery cannot install font files; fonts must be copied to `/fonts` over USB, after which they work locally on both USB-sideloaded and cloud-synced books.
4. **Waiting for a Future Exploit:**
   - If the user hopes to jailbreak later, advise turning **Airplane Mode ON** (or avoiding manual updates) so Amazon does not push an even newer firmware while they watch [kindlemodding.org](https://kindlemodding.org/) for new releases.
