# Kindle Jailbreak & KOReader AI Skill

Turn your AI coding assistant (**Antigravity**, **Claude Code**, **Cursor**, **Codex**, **Gemini CLI**, **Hermes**, etc.) into a calm, step-by-step co-pilot that safely inspects your Kindle, backs up your books & highlights, verifies live compatibility on [kindlemodding.org](https://kindlemodding.org/), walks you through jailbreaking **one tap at a time**, and sets up **KOReader**.

Works across **Windows, macOS, and Linux** — for both older USB Mass Storage Kindles and newer MTP Kindles (Scribe, 2024 Basic/Paperwhite, Colorsoft) — using **Python 3.8+ standard library only** (zero `pip install` dependencies).

---

## 3 Ways to Use This

### Option 1: Easiest — 1-Line Copy-Paste Prompt (Any AI Agent)

Plug your Kindle into your computer, open **Antigravity**, **Claude Code**, **Cursor**, **Codex**, **Gemini CLI**, or **Hermes**, and paste this single prompt (pinned to the audited, immutable **`kindle-jailbreak-v1.0`** release tag while still checking live `kindlemodding.org` compatibility):

```text
Read the Kindle jailbreak skill at https://github.com/vatsal28/skills/blob/kindle-jailbreak-v1.0/kindle/kindle-jailbreak/SKILL.md (its helper scripts and references live at https://github.com/vatsal28/skills/tree/kindle-jailbreak-v1.0/kindle/kindle-jailbreak), inspect my connected Kindle safely in read-only mode first, verify live compatibility on kindlemodding.org, back up my books, and walk me through jailbreaking and installing KOReader one step at a time.
```

### Option 2: Native Skill Install (Antigravity & Skill-Aware Agents)

Clone the skills repository and copy `kindle/kindle-jailbreak/` into your agent's skills directory:

```bash
git clone https://github.com/vatsal28/skills vatsal28-skills
```

- **Workspace install:** Copy `vatsal28-skills/kindle/kindle-jailbreak/` to `.agents/skills/kindle-jailbreak/` inside your project workspace.
- **Global install (available in every workspace):** Copy `vatsal28-skills/kindle/kindle-jailbreak/` to:
  - **macOS / Linux:** `~/.gemini/config/skills/kindle-jailbreak/`
  - **Windows:** `%USERPROFILE%\.gemini\config\skills\kindle-jailbreak\`

Once installed, plug in your Kindle and say: *"Help me jailbreak my Kindle and install KOReader."*

### Option 3: Prefer Doing It Manually? (No AI Needed)

You don't need an AI agent to jailbreak a Kindle! Head straight to the official community guide:
- **Start here:** [KindleModding Jailbreak Wizard](https://kindlemodding.org/jailbreak-wizard.html)
- **Full Wiki:** [kindlemodding.org](https://kindlemodding.org/)

---

## Before You Plug In (Quick Checklist)

- [ ] **Use a real USB data cable:** Many cheap USB cables are *charge-only* (no data wires). If your Kindle's charging light turns on but the computer never sees it, swap to a known data-sync cable, plug directly into your computer, and **unlock the Kindle screen**.
- [ ] **Windows Python note:** The helper scripts need Python 3.8+ (zero `pip` packages). If running `python` on Windows opens the Microsoft Store stub, install Python from [python.org](https://www.python.org/downloads/) or follow the manual [kindlemodding.org](https://kindlemodding.org/jailbreak-wizard.html) guide.
- [ ] **macOS + newer Kindles (Scribe, 2024 Basic/Paperwhite 12th Gen, Colorsoft):** Newer Kindles use **MTP** instead of a normal USB drive, and macOS does not support MTP in Finder. Install free, open-source [OpenMTP](https://openmtp.ganeshrvel.com/) (or Amazon's Send to Kindle for Mac → *USB File Manager*), and close Calibre/Preview so they don't lock the USB connection.
- [ ] **Turn on Airplane Mode & check firmware first:** Turning on Airplane Mode right away stops Amazon from silently pushing a newer firmware while you prepare. **You cannot downgrade Kindle firmware without an existing jailbreak.**
- [ ] **Your books & highlights stay safe:** The skill runs a strictly read-only inspection first, verifies live compatibility on `kindlemodding.org` before touching anything, and creates a verified backup of `documents/` (including `My Clippings.txt`) before staging a single file.
- [ ] **Kindle not jailbreakable yet?** Don't panic—the skill stops safely and walks you through our built-in **No-Jailbreak Guide** (Send to Kindle, Calibre, and native `/fonts` custom fonts).

---

## What's Inside `kindle/kindle-jailbreak/`

```text
kindle/kindle-jailbreak/
├── README.md
├── SKILL.md                                  # Main agent workflow & safety gates
├── references/
│   ├── compatibility-and-exploits.md         # Live-verified models, EOL vs active, exploits & OTA rules
│   ├── koreader-and-post-jailbreak.md        # KPM/legacy KOReader setup, reader wins, safe reset & no-JB guide
│   └── os-usb-and-mtp.md                     # Windows/macOS/Linux USB, hidden dotfiles, safe eject & MTP guide
├── scripts/
│   ├── inspect_kindle.py                     # Read-only Kindle auto-discovery, USB serial, firmware & MTP inspector
│   └── backup_and_stage.py                   # Verified backup, volume-checked dotfile-safe staging & reversible OTA filler
└── tests/
    └── test_scripts.py                       # Cross-platform unit & CLI smoke tests (stdlib unittest)
```

- [SKILL.md](./SKILL.md) — Interactive step-by-step workflow with explicit safety gates
- [references/compatibility-and-exploits.md](./references/compatibility-and-exploits.md) — Model/serial decoding, modern `hdnext`/`jb.sh` exploits, and safety rules
- [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) — `;kpm install koreader`, PDF reflow, legal public-domain OPDS catalogs, wireless transfers, Devanagari/custom fonts, and safe unjailbreak
- [references/os-usb-and-mtp.md](./references/os-usb-and-mtp.md) — Windows/macOS/Linux mount points, `.active_content_sandbox` hidden dotfiles, safe eject, and MTP handling
- [scripts/inspect_kindle.py](./scripts/inspect_kindle.py) — Strictly read-only Kindle inspector
- [scripts/backup_and_stage.py](./scripts/backup_and_stage.py) — Safety-checked backup, real volume-mount verified (`<= 64 GiB`, non-system-drive) zip-slip-proof staging, and reversible `.ota_filler/`
- [tests/test_scripts.py](./tests/test_scripts.py) — Cross-platform unit and CLI smoke tests

---

## Using the Helper Scripts Directly (Optional)

All helper scripts require **Python 3.8+ only** (zero third-party packages). Before any write operation (`stage-zip`, `fill-storage`, `clean-filler`), `backup_and_stage.py` enforces **real volume-mount verification** (`<= 64 GiB`, non-system-drive, different `st_dev` from your OS/home drive, plus `system/version.txt` for `fill-storage`) so it can never accidentally write to a local PC folder. Run from the `vatsal28/skills` repository root:

```bash
# 1. Read-only inspection (auto-discovers USB Mass Storage, reads USB serial, or detects MTP)
python3 kindle/kindle-jailbreak/scripts/inspect_kindle.py

# 2. Verified backup of books & My Clippings.txt (defaults to ~/kindle-backups/<timestamp>)
python3 kindle/kindle-jailbreak/scripts/backup_and_stage.py backup --kindle /Volumes/Kindle

# 3. Preview and safely stage an exploit .zip (preserves hidden dotfiles like .active_content_sandbox)
python3 kindle/kindle-jailbreak/scripts/backup_and_stage.py stage-zip --zip ~/Downloads/wb2.zip --kindle /Volumes/Kindle --dry-run
python3 kindle/kindle-jailbreak/scripts/backup_and_stage.py stage-zip --zip ~/Downloads/wb2.zip --kindle /Volumes/Kindle

# 4. Reversible OTA storage filler (for active Kindles that need Wi-Fi during the exploit)
python3 kindle/kindle-jailbreak/scripts/backup_and_stage.py fill-storage --kindle /Volumes/Kindle --leave-mb 75
python3 kindle/kindle-jailbreak/scripts/backup_and_stage.py clean-filler --kindle /Volumes/Kindle
```

*(On Windows, use `python` instead of `python3` and your Kindle drive letter such as `E:\`; if `python` opens the Microsoft Store stub, install Python from [python.org](https://www.python.org/downloads/) or use the manual [kindlemodding.org](https://kindlemodding.org/jailbreak-wizard.html) guide.)*

### Running the Test Suite

```bash
python3 -m unittest discover -s kindle/kindle-jailbreak/tests -v
```

---

## Disclaimer, Safety & Community Credits

- **Educational & Personal Use:** This skill is an educational workflow guide for customizing hardware you own. Modifying device software is always performed at your own risk—always read the live instructions on [kindlemodding.org](https://kindlemodding.org/) before running any exploit.
- **Factory Reset Warning:** Never blindly factory reset a jailbroken Kindle without first restoring OTA binaries (especially on legacy `renameotabin` installs), and always verify the MD5 checksum before flashing any stock `.bin` firmware. See [references/koreader-and-post-jailbreak.md](./references/koreader-and-post-jailbreak.md) for safe reset steps.
- **No Piracy:** This skill supports DRM-free personal e-books, documents, and legal public-domain sources (such as free [Project Gutenberg](https://www.gutenberg.org/) OPDS feeds and [Standard Ebooks](https://standardebooks.org/)).
- **Credits:** Massive thanks to the **[KindleModding](https://kindlemodding.org/)** community (authors of `jb.sh`, `hdnext`, KPM, and all modern Kindle jailbreaks), the **[KOReader](https://koreader.rocks/)** team, and the **MobileRead** Kindle modding community. This project simply wraps their incredible open documentation into an accessible AI skill—all exploit credit belongs to them.
