# Cross-Platform USB Connection, Hidden Dotfiles, and MTP Guide

Connecting a Kindle to a computer is the #1 place beginners (and AI agents) hit silent failures. The two biggest traps are **hidden dotfiles** (which break jailbreaks if omitted) and **MTP vs. USB Mass Storage** (which breaks drive-letter scripts and macOS Finder on newer Kindles).

---

## 1. Quick Triage: USB Mass Storage vs. MTP

Before running any file command, know which USB protocol the Kindle uses:

| Kindle Models | USB Protocol | Mounts as a Drive Letter / `/Volumes/Kindle`? | Key Caveat |
| :--- | :--- | :--- | :--- |
| **Older Kindles through 2022** (Kindle Basic 2022 / 11th Gen, Paperwhite 11th Gen 2021, Oasis, Voyage, older Paperwhites/Touches) | **USB Mass Storage (UMS)** | **Yes** (`E:\`, `/Volumes/Kindle`, `/media/$USER/Kindle`) | Must **safely eject** every time; watch out for **hidden dotfiles** and Trash bin space. |
| **Newer Kindles (2022 Scribe & 2024+ Lineup)** (Kindle Scribe, 2024 Basic 11th Gen refresh, 2024 Paperwhite 12th Gen, Kindle Colorsoft) | **MTP (Media Transfer Protocol)** | **No** (virtual portable device; no drive letter on Windows, **no native support on macOS**) | Standard disk paths (`E:\`, `/Volumes/Kindle`) **do not exist**. macOS requires **OpenMTP** or Amazon's USB File Manager. |

### Rule #0: Data Cable vs. Charge-Only Cable Check
Many cheap micro-USB and USB-C cables carry **power only** (no data wires).
- **Symptoms of a charge-only cable:** The Kindle's charging LED turns on and the battery icon charges, *but* the Kindle stays on the normal Home screen (never enters "USB Drive Mode" on UMS models) and never appears in OS USB hardware listings.
- **Fixes:**
  1. Swap to a known **data-sync USB cable** (for example, the original Kindle cable or a phone data cable).
  2. Plug directly into a computer USB port (bypass unpowered hubs/docking stations).
  3. **Unlock the Kindle** (wake the screen and enter the passcode if one is set)—locked MTP Kindles hide their file storage from the host OS.

---

## 2. USB Mass Storage (UMS) Kindles: Windows, macOS, and Linux

### A. Finding the Kindle Mount Point

- **Windows (PowerShell):**
  ```powershell
  Get-Volume | Where-Object { $_.FileSystemLabel -like "*Kindle*" -or $_.DriveType -eq "Removable" } | Select-Object DriveLetter, FileSystemLabel, SizeRemaining
  ```
  *(Appears as a drive letter such as `D:\` or `E:\` labeled `Kindle`.)*

- **macOS (Terminal):**
  ```bash
  ls -la /Volumes/
  ```
  *(Usually mounts at `/Volumes/Kindle`.)*

- **Linux (Terminal):**
  ```bash
  lsblk -o NAME,LABEL,SIZE,MOUNTPOINT,TRAN
  # or:
  findmnt | grep -i kindle
  ```
  *(Usually auto-mounts at `/media/$USER/Kindle` or `/run/media/$USER/Kindle`.)*

---

### B. The Hidden Dotfiles Pitfall (CRITICAL for Jailbreaks)

Modern Kindle exploits (such as WinterBreak / Mesquito payloads) include hidden files and folders starting with a dot—most notably **`.active_content_sandbox`**. If your OS or shell command skips dotfiles, the jailbreak silently fails when you open the Kindle Store/Browser.

**Golden Rules:**
1. **Always extract `.zip` archives to a local folder on your computer first**, then copy the extracted contents into the Kindle root. Never extract directly onto the Kindle.
2. **Never use `cp -r src/* dest/` on macOS or Linux**—the `*` glob silently skips dotfiles like `.active_content_sandbox`!

#### OS-Specific Hidden File Handling

- **macOS:**
  - *Finder:* Press **`Cmd + Shift + .` (Period)** inside both the extracted folder and `/Volumes/Kindle` to reveal dotfiles before dragging them over.
  - *Terminal (safe copy including dotfiles):*
    ```bash
    # Note the trailing /. on the source directory — this copies hidden dotfiles too!
    cp -a /path/to/extracted/. /Volumes/Kindle/
    ```
  - *macOS Trash / Metadata Gotcha:* Deleting large storage-filler files in Finder moves them to `/Volumes/Kindle/.Trashes` instead of freeing space. **Empty Trash while the Kindle is still plugged in** before ejecting.

- **Linux:**
  - *File Manager (Nautilus / Dolphin / Thunar):* Press **`Ctrl + H`** to show hidden files before copying.
  - *Terminal (safe copy including dotfiles):*
    ```bash
    cp -a /path/to/extracted/. /media/$USER/Kindle/
    # Verify hidden folder landed:
    ls -la /media/$USER/Kindle/
    ```

- **Windows:**
  - *File Explorer:* Open **View → Show → Hidden items** (Windows 11) or **View → Hidden items** (Windows 10) before selecting and copying all extracted files.
  - *PowerShell (safe copy & verification):*
    ```powershell
    # Standard Get-ChildItem hides dotfiles/hidden items unless -Force is passed!
    Copy-Item -Path "C:\path\to\extracted\*" -Destination "E:\" -Recurse -Force
    # Verify hidden files/folders actually landed on the Kindle root:
    Get-ChildItem -Path "E:\" -Force
    ```
  - *Recycle Bin Gotcha:* If deleting storage-filler files via Explorer, press **`Shift + Delete`** (permanent delete) or empty the Recycle Bin while the Kindle is still connected.

---

### C. Safe Eject Commands per OS (Mandatory for UMS)

Pulling the cable out of a UMS Kindle without ejecting can corrupt FAT32 or make newly copied files (especially `.active_content_sandbox`) vanish. **Always wait until the Kindle screen exits "USB Drive Mode" before unplugging.**

- **Windows:**
  - *GUI:* Click the **Safely Remove Hardware and Eject Media** icon in the taskbar System Tray → select Kindle (or right-click the Kindle drive in **This PC → Eject**).
  - *PowerShell (replace `E:` with your Kindle's drive letter):*
    ```powershell
    (New-Object -ComObject Shell.Application).Namespace(17).ParseName("E:\").InvokeVerb("Eject")
    ```

- **macOS:**
  - *GUI:* Click the **Eject** icon next to `Kindle` in the Finder sidebar (or drag the desktop icon to the Trash/Eject icon).
  - *Terminal:*
    ```bash
    diskutil eject /Volumes/Kindle
    ```

- **Linux:**
  - *GUI:* Click the **Eject / Safely Remove** icon in your file manager.
  - *Terminal (replace `/dev/sdX1` and `/dev/sdX` using `lsblk`):*
    ```bash
    sync
    udisksctl unmount -b /dev/sdX1
    udisksctl power-off -b /dev/sdX
    ```

---

## 3. MTP Kindles (Scribe, 2024 Basic/Paperwhite 12th Gen, Colorsoft)

Newer Kindles use **MTP (Media Transfer Protocol)** instead of USB Mass Storage. MTP operates at the file/object layer rather than exposing a raw block filesystem.

### How Each OS Behaves with MTP Kindles

#### Windows (Native Explorer Support, No Drive Letter)
- **What works:** Windows natively detects MTP devices under **This PC → Kindle → Internal Storage** in File Explorer. Drag-and-drop works normally (turn on **View → Show → Hidden items** when copying dotfiles).
- **What fails:** There is **no drive letter** (`E:\` does not exist). Standard CLI tools (`Get-ChildItem`, `Copy-Item`, `Test-Path`, `Robocopy`, `dir`) and standard drive-letter storage-filler scripts (`Filler.ps1`) **will fail**.
- **Hardware detection in PowerShell (does not require a drive letter):**
  ```powershell
  Get-CimInstance Win32_PnPEntity | Where-Object {
      $_.HardwareID -like "*MS_COMP_MTP*" -or $_.Caption -like "*Kindle*"
  } | Select-Object Name, DeviceID, Status
  ```
- **WPD / Shell inspection in PowerShell:**
  ```powershell
  $shell = New-Object -ComObject Shell.Application
  $thisPC = $shell.Namespace(0x11) # 17 = This PC
  $thisPC.Items() | Where-Object { $_.Name -like "*Kindle*" } | Select-Object Name, Path
  ```
  *Note:* Although `Shell.Application` supports `.GetFolder().CopyHere(...)`, it is asynchronous and UI-driven. For critical jailbreak payloads or dotfiles on Windows MTP, guiding the user to drag-and-drop via File Explorer (with Hidden items enabled) and verify the folder contents is more reliable than blind COM automation.

#### macOS (No Native MTP Support!)
- **What happens out of the box:** macOS does **not** support MTP natively. Plugging in a Scribe, 2024 Paperwhite/Basic, or Colorsoft will show **nothing** in Finder, `/Volumes/`, or Disk Utility—making it look like a broken cable.
- **Verify the hardware IS seen by macOS (distinguishes MTP from a charge-only cable):**
  ```bash
  system_profiler SPUSBDataType | grep -A 12 -i -E "Kindle|Amazon|Lab126|0x1949"
  ```
  *(Amazon/Lab126 Kindles use USB Vendor ID `0x1949`.)*
- **How to transfer files on macOS:**
  1. **OpenMTP (Recommended, free & open-source):** Download from [openmtp.ganeshrvel.com](https://openmtp.ganeshrvel.com/) (or Homebrew `brew install --cask openmtp`). Supports browsing root folders and showing hidden dotfiles (enable hidden files in OpenMTP settings).
  2. **Amazon Send to Kindle for Mac (Official, macOS 12+):** Includes **Tools → USB File Manager** for sideloading books and `/fonts`, though OpenMTP is better for full folder/dotfile access.
  3. **Avoid legacy Android File Transfer:** Google's old Android File Transfer app is discontinued and unreliable on modern macOS.
- **Exclusive-lock pitfall on macOS:** MTP allows **only one app at a time** to claim the USB connection. Close **Calibre**, **Send to Kindle**, **Preview**, and **Dropbox** camera-import helpers if OpenMTP fails to connect.

#### Linux (GVfs / `gio` or `jmtpfs`)
- **Desktop Linux (GNOME / KDE / XFCE):** Auto-mounts via `gvfs-mtp` at `/run/user/$UID/gvfs/mtp:host=.../` and appears in the file manager sidebar.
- **CLI inspection & safe unmount (`gio`):**
  ```bash
  # Check USB hardware presence:
  lsusb | grep -i -E "amazon|lab126"
  # List active GVfs/MTP mounts:
  gio mount --list
  # Safely unmount when done (use exact URI from gio mount --list):
  gio mount -u mtp://[usb:001,003]/
  ```
- **Minimal / Headless Linux (`jmtpfs`):**
  ```bash
  # Unmount GVfs first if running, so it doesn't conflict with jmtpfs
  jmtpfs -l
  mkdir -p ~/kindle
  jmtpfs ~/kindle
  # When finished:
  fusermount -u ~/kindle
  ```

### MTP Safe Disconnect & Storage-Filler Caveats
- **Unplugging:** Because MTP transfers are file-atomic rather than block-mounted, unplugging after transfers finish rarely corrupts the filesystem—but **always wait for every copy progress bar to complete** and unmount/close the MTP client (`gio mount -u`, `fusermount -u`, or quit OpenMTP) before unplugging.
- **Storage-filler scripts:** Traditional drive-letter scripts (`Filler.ps1` / `Filler.sh`) fail on MTP devices. Use an MTP-aware filler tool (such as community `mtp-filler` scripts referenced on [kindlemodding.org](https://kindlemodding.org/)) or manually copy large dummy files via Explorer / OpenMTP.

---

## 4. AI Agent Playbook: Handling USB & MTP Gracefully (Never Fail Silently)

When an AI agent needs to inspect or copy files to a user's Kindle, follow this exact decision tree:

1. **Probe for a mounted UMS drive first** (`Get-Volume` on Windows, `/Volumes` on macOS, `lsblk`/`findmnt` on Linux).
2. **If no mounted drive appears, NEVER immediately claim "no Kindle is plugged in."** Run the OS-level USB/MTP probe:
   - Windows: `Win32_PnPEntity` (`*MS_COMP_MTP*` or `*Kindle*`) + `Shell.Application` `Namespace(0x11)`.
   - macOS: `system_profiler SPUSBDataType | grep -A 12 -i -E "Kindle|Amazon|Lab126|0x1949"`.
   - Linux: `lsusb | grep -i -E "amazon|lab126|1949"` and `gio mount --list`.
3. **Branch cleanly based on the probe result:**
   - **Case A — Not visible in USB hardware list at all:**
     Tell the user the computer sees no USB data device. Walk through **Rule #0**: unlock the Kindle screen, try a known data-sync cable, and plug directly into the computer.
   - **Case B — Visible as an MTP device (no drive letter / no `/Volumes` mount):**
     Do **not** attempt standard file paths or fail silently. Tell the user clearly:
     > *"Your Kindle is connected in **MTP mode** (standard for Scribe, 2024 Basic/Paperwhite, and Colorsoft). Because MTP doesn't mount as a normal disk drive, I can't run standard terminal copy commands directly—let's do this step together."*
     - **Windows:** Prepare the extracted folder locally on the PC, open it for them (or give exact path), remind them to enable **Hidden items**, and ask them to drag the contents into **This PC → Kindle → Internal Storage**.
     - **macOS:** Guide them to install/open **OpenMTP** (closing Calibre/Send to Kindle first so MTP isn't locked), enable hidden files in OpenMTP, and copy from the prepared local folder to the Kindle root.
     - **Linux:** Use the GVfs path under `/run/user/$UID/gvfs/mtp:.../` (or `gio copy` / `jmtpfs`) and verify the destination listing afterward.
     - **Pause and confirm** with the user that the files landed before advancing to the next jailbreak step.
   - **Case C — Mounted as USB Mass Storage (UMS):**
     - Check free space first (warn about emptying Trash if low).
     - Extract archives to a local temp directory—never directly to the Kindle.
     - Copy using dotfile-safe commands (`cp -a src/. dest/` on macOS/Linux; `Copy-Item -Recurse -Force` on Windows).
     - **Verify** critical files and dotfiles exist on the Kindle root (`ls -la` / `Get-ChildItem -Force`) before ejecting.
     - **Safely eject** using the OS command above and tell the user to wait until the Kindle leaves "USB Drive Mode" before unplugging.
