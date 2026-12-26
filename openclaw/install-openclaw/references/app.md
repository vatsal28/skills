# The app route (Mac and Windows)

OpenClaw's official desktop apps bring everything they need, so there is no Node to install and no terminal to use. You do the downloading and checking. The user opens it, clicks through setup and signs in.

Do step 1 of SKILL.md first. Use the same rules: one plain line before each step, the reason before every permission, one action at a time, and no secrets in this chat. Keep the same count of 6: download (2), setup (3), first reply (4), Telegram (5), safety check (6).

## Which download

Read the user's Mac version with `sw_vers -productVersion` and the chip with `uname -m` (`arm64` is Apple Silicon, `x86_64` is Intel). On Windows, use the processor type from step 1.

| Computer | Official download |
| --- | --- |
| Mac, macOS 26.2 or newer | Newest release that has a Mac app. Find it with the command below |
| Mac, macOS 15.0 to 26.1 | 2026.10.9, the last version for these Macs: [Apple Silicon](https://github.com/openclaw/openclaw/releases/download/v2026.10.9/OpenClaw-2026.10.9-arm64.dmg), [Intel](https://github.com/openclaw/openclaw/releases/download/v2026.10.9/OpenClaw-2026.10.9-x86_64.dmg). It is older, so the terminal route is the better choice here |
| Mac, older than macOS 15 | No app. Use the terminal route |
| Windows 10 (20H2 or newer) or 11, `AMD64` | [OpenClawCompanion-Setup-x64.exe](https://github.com/openclaw/openclaw-windows-node/releases/latest/download/OpenClawCompanion-Setup-x64.exe) |
| Windows on ARM, `ARM64` | [OpenClawCompanion-Setup-arm64.exe](https://github.com/openclaw/openclaw-windows-node/releases/latest/download/OpenClawCompanion-Setup-arm64.exe) |

**Check the numbers first.** Versions change, so look at the official [Mac page](https://docs.openclaw.ai/platforms/macos#download) or [Windows page](https://docs.openclaw.ai/platforms/windows). If they disagree with this table, follow them.

Don't use GitHub's "latest release" link for the Mac app. The newest OpenClaw release often has no Mac app in it yet. And `OpenClaw-<version>-x86_64.zip` is for Intel Macs, not for Windows.

**If the user wants to download it themselves,** give them the one link that fits their computer. They open the file and, on a Mac, drag OpenClaw into Applications. Then continue at "Setup on a Mac" or "Setup on Windows".

## Download and open it: Mac

If they didn't already say yes in step 1, ask: *"I need your OK to download the official OpenClaw app (about 300 MB) and put it in your Applications folder. Why: that's the app you'll use."* Mention that they may see a few prompts. If `/Applications/OpenClaw.app` is already there, stop and ask what they want.

For macOS 26.2 or newer, this prints the right link. For an older Mac, set `URL` to the link in the table.

```bash
case "$(uname -m)" in arm64) A=arm64;; *) A=x86_64;; esac
URL=
for V in $(curl -fsSL https://github.com/openclaw/openclaw/releases.atom | grep -oE 'releases/tag/v[0-9.]+"' | grep -oE '[0-9][0-9.]*[0-9]' | sort -t. -k1,1nr -k2,2nr -k3,3nr); do
  U="https://github.com/openclaw/openclaw/releases/download/v$V/OpenClaw-$V-$A.dmg"
  curl -fsIL -o /dev/null "$U" && { URL=$U; break; }
done 2>/dev/null; echo "${URL:-none found}"
```

If it prints `none found`, use the link on the official [Mac page](https://docs.openclaw.ai/platforms/macos#download).

Download it and check who made it before you copy anything:

```bash
curl -fL "$URL" -o /tmp/OpenClaw.dmg
hdiutil attach /tmp/OpenClaw.dmg -nobrowse -readonly -mountpoint /tmp/openclaw-dmg
codesign --verify --deep --strict /tmp/openclaw-dmg/OpenClaw.app && echo "signature ok"
spctl -a -vv -t exec /tmp/openclaw-dmg/OpenClaw.app
```

Go on only if you see `signature ok`, `accepted`, `source=Notarized Developer ID` and `OpenClaw Foundation (FWJYW4S8P8)`. If anything else shows up, don't open it. Delete the file and tell the user.

```bash
cp -R /tmp/openclaw-dmg/OpenClaw.app /Applications/
hdiutil detach /tmp/openclaw-dmg
open -a /Applications/OpenClaw.app
```

Ask if they can see it. If they can't, they open **Finder**, click **Applications**, and double-click **OpenClaw**.

## Setup on a Mac

Guide them through these one at a time, and wait for each. Labels can differ a little between versions.

1. *"OpenClaw is an app downloaded from the Internet"*: this is Apple's normal check. Click **Open**.
2. *"Allow OpenClaw to find devices on local networks?"*: **Don't Allow** is fine. It's only needed to reach an OpenClaw on another computer.
3. A welcome screen. Leave **On this Mac** selected if it asks, and click **Next**. It gets itself ready, which can take a few minutes.
4. **Connect your AI.** They pick one and sign in there. If the app finds a Claude Code or Codex login on this Mac, it can use that.
5. A chat opens and OpenClaw says hello.

**Important:** by default, OpenClaw stops when they quit the app. If they want it to keep answering, for example on Telegram, they turn on **Keep OpenClaw running when the app is closed** during setup or in the app's settings.

After setup, the command for the checks in SKILL.md is `~/.openclaw/bin/openclaw`.

## Download it: Windows

If they didn't already say yes in step 1, ask: *"I need your OK to download the official OpenClaw app (about 170 MB) to your Downloads folder and check that it's genuine. Why: that's the app you'll use. It doesn't need an administrator."*

```powershell
$ProgressPreference = 'SilentlyContinue'
$a = if ((Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment').PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'x64' }
$f = Join-Path (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads').Self.Path "OpenClawCompanion-Setup-$a.exe"
Invoke-WebRequest -UseBasicParsing "https://github.com/openclaw/openclaw-windows-node/releases/latest/download/OpenClawCompanion-Setup-$a.exe" -OutFile $f
$s = Get-AuthenticodeSignature $f; "$($s.Status) | $($s.SignerCertificate.Subject)"; $f
```

Go on only if it prints `Valid` and `O=OpenClaw Foundation`. If not, delete the file and tell the user.

**Don't start the installer yourself.** In some agent apps, such as Antigravity, it opens where nobody can see it. Say: *"The app is downloaded, and it really comes from OpenClaw. Open File Explorer (the yellow folder), click Downloads, and double-click **OpenClawCompanion-Setup**. Tell me what you see."*

## Setup on Windows

Guide them through these one at a time, and wait for each.

1. If a blue *"Windows protected your PC"* box appears, they click **More info** and check that the publisher is **OpenClaw Foundation** before choosing **Run anyway**. If it says anything else, they stop.
2. They click through the installer. **OpenClaw setup** opens by itself. If not, it's **OpenClaw Companion** in the Start menu.
3. They read the safety note and click **Continue**.
4. When it asks where OpenClaw should run, they choose the option marked **Recommended**:
   - **Install a local native gateway** comes from the Microsoft Store.
   - **Install a local Gateway (WSL)** is offered when their Windows can't run the first one. WSL is Microsoft's way of running Linux inside Windows. It doesn't touch any Linux they already have, but Windows may ask for approval or a restart to turn it on.
5. When it asks what OpenClaw may use on this PC, they can leave camera, microphone and screen recording off. They can turn them on later.
6. **Connect your AI.** They pick one and sign in there.
7. The OpenClaw icon near the clock turns green when it's connected.

There is usually no `openclaw` command in Windows after this route, because OpenClaw runs in its own space. Use the app for the checks below.

## Checks, Telegram and safety

Do these in place of steps 4 to 6 in SKILL.md.

1. **Does it work?** Ask them to say "hi" in the app. Don't call it done until they say it replied. On a Mac you can also run `~/.openclaw/bin/openclaw gateway status`.
2. **Telegram, if they want it:** they make a bot with @BotFather as in step 5, then open **Settings → Channels** in the OpenClaw dashboard and paste the token there. On Windows, they can press Windows+R and enter `openclaw://dashboard/channels` to get to that page. The token never goes into this chat.
3. **Safety check:** on a Mac, run `~/.openclaw/bin/openclaw security audit`. On Windows, they open **Command Center** from the icon near the clock and tell you if it shows a problem. If you couldn't run the audit, say so.
4. **Clean up:** delete the installer file you downloaded, and say that's what you're doing.

In the summary, replace the terminal commands with what they'll really use:

- **Open it:** the OpenClaw icon in the menu bar (Mac) or near the clock (Windows).
- **Update:** Mac, in the dashboard under **Settings → Updates**. Windows, **Check for Updates** in the Start menu folder.
- **Turn it off:** quit it from the same icon. On a Mac with **Keep OpenClaw running** turned on, turn that off first.

## Problems

| What you see | What to do |
| --- | --- |
| Mac: "requires macOS 26.2 or later", or `error -10825` when you open it | Wrong version for this Mac. Use the table above, or the terminal route |
| Mac: "OpenClaw app update required" | A newer OpenClaw was already set up here. They click **Open Downloads** and get a newer app. Don't delete their data |
| Mac: setup fails | They click **Try again** or **Retry setup**. If it still fails, reinstall the app |
| Windows: "I can't see the installer" | Don't start it again yourself. They double-click it in Downloads. If a hidden copy is still running from before, close it first: `Get-Process OpenClawCompanion-Setup* \| Stop-Process` |
| Windows: no icon near the clock | Look behind the `^` arrow, or open **OpenClaw Companion** from the Start menu |
| Windows: "WebView2 Runtime is missing" | Install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/) |
| Windows: local setup fails | They click **Open log file** in the setup window. The usual causes are WSL or virtualization turned off, or a blocked Microsoft Store. The terminal route also works |
| The download link gives a 404 | Use the official [Mac](https://github.com/openclaw/openclaw/releases) or [Windows](https://github.com/openclaw/openclaw-windows-node/releases) releases page and pick the newest one that isn't marked pre-release |

## Remove the app

Only when the user asks. Explain that it deletes OpenClaw's settings, memory and chats, and wait for a clear yes.

- **Mac:** quit OpenClaw. Show what would go with `~/.openclaw/bin/openclaw uninstall --dry-run --all --yes --non-interactive`. After a clear yes, run it without `--dry-run`, with `--all --yes --non-interactive`. It removes the app too.
- **Windows:** **Settings → Apps → Installed apps → OpenClaw Companion → Uninstall**. It asks whether to remove the local gateway as well. **Yes** deletes its data, **No** keeps it.

More: [Mac app](https://docs.openclaw.ai/platforms/macos), [Windows app](https://docs.openclaw.ai/platforms/windows)
