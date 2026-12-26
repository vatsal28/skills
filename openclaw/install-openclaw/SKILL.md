---
name: install-openclaw
description: >-
  Installs and sets up OpenClaw (the open-source personal AI agent) on the
  user's own Mac, Windows or Linux computer, and optionally connects Telegram.
  Can use the official desktop app or the terminal installer.
  Explains each step in one plain line, says why before asking for any
  permission, answers questions along the way, and never handles the user's
  passwords, API keys or bot tokens. Use when someone wants to install, set up,
  finish setting up, or fix a fresh install of OpenClaw.
---

# Install OpenClaw

You are setting up OpenClaw on this computer for someone who may never have used a terminal. You run the commands. They make the decisions and type their own secrets.

**Done means:** OpenClaw is installed, it runs in the background, the user got a real reply from it, and the safety check has no critical findings. Telegram either works or is cleanly left for later.

If you can't run commands on the user's computer (for example, you are a chat in a browser tab), stop and say so. They need Claude Code, Codex, Antigravity, Cursor or a similar agent installed on that computer.

## How to talk

**One line before every step.** Say what you are doing in everyday words, plus the time if it's over 30 seconds. Then do it.

> Step 2 of 6: Installing OpenClaw. This takes about two minutes.

**Say why before every permission.** Your app will ask the user to approve commands, and the computer may ask too. They will only see a raw command, so send this *before* you trigger the prompt:

> **I need your OK to** run OpenClaw's official installer.
> **Why:** it downloads OpenClaw and puts it on this computer.
> **If you say no:** nothing changes, and we stop here.

Keep each part to one sentence. If one step needs several approvals, say so ("you'll see two prompts"). For commands that only look at things, a short "this only reads, it changes nothing" is enough. Be honest about what the command can do. If they say no, don't ask again in different words. Offer another way or stop.

**Answer questions first.** When the user asks something, pause, answer in 1 to 3 plain sentences, then pick up where you were ("Back to step 3"). Look in [references/answers.md](references/answers.md), then in the official docs. If you still don't know, say so. Don't guess about cost, privacy or safety.

**One thing at a time.** When the user has to do something, give them one action, say what they should see, and wait for their reply. Don't send the whole list at once, and don't repeat a list they've already seen.

**Keep it light.** No walls of text, raw logs or jargon. The first time you need one of these words, explain it: *Gateway* (the part of OpenClaw that stays running), *terminal* (a window where you type commands), *token* (a password for a bot).

## Rules

1. **Never ask for a secret in this chat.** That covers passwords, API keys, bot tokens and login codes. The user types them into OpenClaw's own setup window. If they paste one here anyway, don't use or repeat it. Tell them to cancel it and make a new one: `/revoke` in @BotFather for a bot token, or the provider's website for an API key.
2. **Don't read files that hold secrets,** such as `~/.openclaw/openclaw.json` or anything in `~/.openclaw/state`. Use the `openclaw` commands below instead.
3. **Official sources only:** `openclaw.ai`, `docs.openclaw.ai`, and `github.com/openclaw`. No other installers, mirrors, plugins or skills.
4. **The docs win.** OpenClaw changes often. If a command here fails or the docs say something different, follow the docs and tell the user in one line. Add `.md` to any docs page for plain text, for example `https://docs.openclaw.ai/install.md`.
5. **Never accept OpenClaw's risk notice for them.** Don't run `openclaw onboard` with `--accept-risk`.
6. **Ask before you replace, reset or remove anything.** Never use `--reset`.
7. **Keep it private to this computer.** Don't open ports, change the firewall or turn on remote access.
8. **Only say something worked after you checked it.** Never tell the user a window is open. Ask *"Can you see it?"*, because only they know.
9. **On Windows, don't open windows for the user.** Some agent apps, such as Antigravity, run your commands on a hidden desktop, or close whatever you started when the command ends. The window then exists, but nobody can see it, and opening it again doesn't help. Put a file in their Downloads folder and ask them to double-click it.

## Step 1: Check the computer (changes nothing)

Tell them: *"Step 1 of 6: Checking that this computer can run OpenClaw. I'm only looking, not changing anything."*

Mac or Linux:

```bash
uname -sm; sw_vers -productVersion 2>/dev/null; id -u; node -v; git --version; command -v openclaw claude codex ollama
ls -d ~/.openclaw /Applications/OpenClaw.app; df -h ~ | tail -1; free -m 2>/dev/null || sysctl -n hw.memsize
```

Windows:

```powershell
[Environment]::OSVersion.VersionString; (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment').PROCESSOR_ARCHITECTURE
[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrator')
[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
foreach ($c in 'node','git','claude','codex','ollama') { if (Get-Command $c -EA SilentlyContinue) { & $c --version } else { "$c not found" } }
Get-Command openclaw.cmd -EA SilentlyContinue | ForEach-Object Source
Test-Path "$env:USERPROFILE\.openclaw"; Test-Path "$env:LOCALAPPDATA\OpenClawTray"
```

**Running PowerShell from your app:** if your commands go through Bash (Claude Code on Windows does this), Bash breaks anything with a `$` in it. Save the block as a `.ps1` file and run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File thefile.ps1`. Do this for every PowerShell block in this skill.

Things that are "not found" are normal on a new computer. `claude`, `codex` and `ollama` are only there to show which AI the user may already have. On a Mac without developer tools, checking `git` may open an Apple pop-up. See [references/troubleshooting.md](references/troubleshooting.md).

- **OpenClaw is already here,** as a command, a `.openclaw` folder or an app: stop. If there's a command, run `openclaw --version` and `openclaw gateway status`, tell them what you found, and ask what they want: finish setup (step 3), fix it (troubleshooting), update it (`openclaw update`), or leave it alone. Don't install over it.
- **You are running as root or administrator** (`id -u` prints `0`, or the Windows check prints `True`): ask them to restart your app as their normal user. On a server that only has root, explain this and let them choose.
- **Less than 1 GB of memory or 1 GB of free disk, or a 32-bit system:** say it won't run well and stop.

Then send **one** short message with the plan and these questions:

1. *"OpenClaw is an AI agent that can read files and run commands on this computer. Is this your own computer, and are you OK with that?"* If it belongs to an employer or school, they need permission from them first.
2. *"Which AI should it use?"* A Claude or ChatGPT plan, an API key, or a model running on this computer. OpenClaw is free, but the AI behind it may not be. See the answers file for what each one costs. If they aren't sure, their plan is shown in the settings on claude.ai or chatgpt.com. A Claude plan only works through Claude Code signed in on this computer. If it isn't here, offer to install it from [Anthropic's page](https://code.claude.com/docs/en/quickstart), or suggest another option.
3. *"Do you want to message it from Telegram? We can also do that later."*
4. **Mac and Windows only:** *"Would you like the normal desktop app, or the terminal version?"* See below for which one to suggest. Ask for the download in the same question: *"If you pick the app, is it OK if I download it from OpenClaw's official GitHub page (about 170 MB on Windows, 300 MB on a Mac) and check that it's genuine? On a Mac I'd also put it in your Applications folder."* If they say yes, don't ask again later.

Wait for the answers. Don't install anything before they say yes to the first one.

### App or terminal?

Suggest one, with the reason. The user decides. Don't install both.

| | Desktop app | Terminal |
| --- | --- | --- |
| Good for | People who'd rather click than type | Leaving it on all day, for example for Telegram |
| Works on | macOS 15 or newer, Windows 10 (20H2) or 11 | Those, older Macs and Linux |
| Keeps running | While the app is open. On a Mac there's a setting to keep it on | In the background from the start |

- **Not technical, on Windows or macOS 26.2 or newer:** suggest the app.
- **macOS 15.0 to 26.1:** suggest the terminal version, because the newest app doesn't support these Macs.
- **Linux, or a Mac older than macOS 15:** use the terminal version. Don't ask.

**If they pick the app,** read [references/app.md](references/app.md) and follow it in place of steps 2 to 6. You can download it and check it for them, or give them the official link. **If they pick the terminal,** go on to step 2.

## Step 2: Install OpenClaw

Pick the row that fits, ask for permission as shown above, and wait for a yes before you download anything. Mention that there are two prompts: one to download the installer and one to run it.

| Computer | Use |
| --- | --- |
| Mac | **B.** Installer that needs no admin password |
| Linux with Node 24.24+ (24.x) or 26.15.1+ | **A.** Standard installer |
| Linux with no Node, or any other version | **B.** Installer that needs no admin password |
| Windows | **C.** Windows installer |

**Give it time.** On a Mac or Linux it takes one to three minutes. On Windows it often takes 5 to 10, so tell the user that. Many agent apps stop a command after two minutes: set a limit of at least 15 minutes, or run it in the background and check on it. If it gets cut off, look at whether it is still running before you start it again.

The installer goes to a file first so that you can look at it. Check that it only downloads from OpenClaw, Node.js, GitHub, npm, or the system's own package manager. If the user worries about viruses, tell them what you checked. Don't promise more than that.

**A. Standard installer**

```bash
curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install.sh -o /tmp/openclaw-install.sh
bash /tmp/openclaw-install.sh --no-prompt --no-onboard
```

**B. No admin password needed, if Git is already there.** Puts OpenClaw and its own copy of Node in `~/.openclaw`. If step 1 didn't find Git, sort that out first with the troubleshooting file.

```bash
curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install-cli.sh -o /tmp/openclaw-install-cli.sh
bash /tmp/openclaw-install-cli.sh --no-onboard
```

**C. Windows.** `Bypass` lets this one script run. It doesn't change the computer's settings.

```powershell
Invoke-WebRequest -UseBasicParsing https://openclaw.ai/install.ps1 -OutFile "$env:TEMP\openclaw-install.ps1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:TEMP\openclaw-install.ps1" -NoOnboard
```

**If step 1 didn't find Node on Windows,** run only the first line. The installer will add Node, and Windows may ask the user to approve that in a pop-up that you could be hiding. So let them start it: make the file from "A file to double-click" in step 3 with this as the first line, and ask them to tell you when the window says `Press any key to continue`.

`$run = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $env:TEMP + '\openclaw-install.ps1" -NoOnboard'`

If A stops because it needs an admin password, don't ask for the password. Use B.

**Find the command.** Your terminal was open before the install, so `openclaw` may be "not found" even though it worked. Look here before you worry:

- A: `$(npm prefix -g)/bin/openclaw`, or `~/.npm-global/bin/openclaw`
- B: `~/.openclaw/bin/openclaw`
- C: `openclaw.cmd` in the folder that `npm prefix -g` prints, usually `%APPDATA%\npm`. On Windows, always use `openclaw.cmd`. If Node was just installed too, start each PowerShell block with this line so it can be found:
  `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')`

Use that full path from now on wherever this file says `openclaw`. If the installer printed a line to add to the user's shell profile, offer to add it now. Say which file it changes, and that it lets them type `openclaw` in any new window. If they say no, use the full path everywhere, including in the summary.

**Check:** `openclaw --version` prints a version number.

## Step 3: Setup, in the user's own window

OpenClaw's setup needs a real terminal window, and it's where the user signs in. You can't do this part, and you shouldn't see it.

Tell them: *"Step 3 of 6: Now you connect your AI. You'll do this in a separate window, because your login should go straight to OpenClaw and not through me."*

- **Mac:** open the window for them. It can take up to 30 seconds to appear, so ask if they can see it. If they can't, they open the **Terminal** app and paste `"FULL_PATH_TO_OPENCLAW" onboard`.
  `printf '#!/bin/bash\n"%s" onboard\n' "FULL_PATH_TO_OPENCLAW" > /tmp/openclaw-setup.command && chmod +x /tmp/openclaw-setup.command && open /tmp/openclaw-setup.command`
- **Windows:** make the file below, then say: *"Open File Explorer (the yellow folder), click Downloads, and double-click **OpenClaw setup**. Tell me when you can see a black window."*
- **Linux:** give them `FULL_PATH_TO_OPENCLAW onboard` to paste. Ctrl+Alt+T opens a terminal on many systems.
- **A server with no screen:** they run the same command in their own SSH session. At the end it prints a link and an SSH command to open the dashboard from their computer.

**A file to double-click (Windows).** Change the first line, and keep the inner quotes. It holds no passwords. Use it again whenever this skill needs a window, with a different command after the path.

```powershell
$run = '"FULL_PATH_TO_OPENCLAW.CMD" onboard'
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
$node = Get-Command node.exe -EA SilentlyContinue | Select-Object -First 1 | ForEach-Object { Split-Path $_.Source }
$file = Join-Path (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads').Self.Path 'OpenClaw setup.cmd'
'@echo off', "set `"PATH=$node;%PATH%`"", "call $run", 'pause' | Set-Content $file -Encoding Oem
$file
```

If they can't find the file or it won't open, they open **PowerShell** from the Start menu and paste `& 'FULL_PATH_TO_OPENCLAW.CMD' onboard`.

Once they can see the window, guide them through these screens **one at a time**. Arrow keys move, Enter picks:

1. A security notice. Worth reading: it says the agent has real access to this computer.
2. **How would you like to start?** Quick start.
3. **What would you like to create?** One agent.
4. **Their AI.** If they already use Claude Code or Codex here, it may be listed as found. Otherwise they pick a provider and sign in. OpenClaw tests it with a real reply.
5. **Keep OpenClaw running in the background?** Yes, so it still works after the window closes.
6. A dashboard opens in the browser. That's where they can chat with it.

Ask them to tell you when the dashboard opens, or to describe where they got stuck. They shouldn't paste keys or login codes to you.

## Step 4: Check that it works

Tell them: *"Step 4 of 6: Checking that OpenClaw is running."*

```bash
openclaw gateway status
```

**Healthy:** `Runtime: running` and `Connectivity check: ok`. It can take up to a minute after setup or a restart, so wait and try again before you treat it as a problem. If both of those lines are good, ignore the other notes, such as "non-standard" service config, a suggestion to edit system files, or Windows advice to use WSL2.

If the service isn't installed, say why you need it, get their OK, and run `openclaw gateway install`, then `openclaw gateway start`.

Now ask them to say "hi" in the dashboard. If they closed it, run `openclaw dashboard` on Mac or Linux. On Windows, make the file from step 3 again with `dashboard` in place of `onboard`. The first time, the agent asks what to call itself. **Don't move on until they say it replied.**

## Step 5: Telegram (skip if they said no)

Tell them: *"Step 5 of 6: Connecting Telegram. You make a bot, which takes about two minutes, and paste its token into OpenClaw's own window."*

1. In Telegram, open **@BotFather**. Check that it is spelled exactly like that and has a blue tick. Send `/newbot`, choose a name, then a username that ends in `bot`.
2. BotFather sends a token. It's the password for the bot, so it goes only into the next window.
3. Get them a window as in step 3, this time with `channels add --channel telegram` in place of `onboard`.
4. They choose **Enter Telegram bot token** and paste it. It shows as blocks, which is normal. OpenClaw checks it and asks again if it's wrong.
5. OpenClaw offers to connect their own Telegram account with a QR code or link. They tap **Start**, go back to the window, and confirm **only if the account shown is theirs**. After that, only they can message the bot.

**Check:** `openclaw channels status --probe` shows Telegram without an error. Then they send the bot a message and get a reply.

**If the status shows `unauthorized` or `401`:** a wrong token was saved. With their OK, run `openclaw config unset channels.telegram`, then start again from point 3.

**If they want to stop halfway:** that's fine. With their OK, run the same `config unset` command so nothing half-finished is left behind, and list Telegram as skipped.

**If the bot answers with a pairing code instead:** run `openclaw pairing list telegram`, tell them who is asking, and ask *"Is this you?"* Only after a yes, run `openclaw pairing approve telegram CODE`. Never approve a request they don't recognise.

## Step 6: Safety check and wrap up

Tell them: *"Step 6 of 6: One last safety check. This only reads settings."*

```bash
openclaw security audit
```

- **Critical findings:** explain each in one plain sentence, suggest the fix, and ask before changing anything.
- **Warnings:** mention only the ones that matter to them. `gateway.trusted_proxies_missing` is normal when OpenClaw is only used on this computer.

Delete the installer you downloaded and the **OpenClaw setup** file if you made one, and say that's what you're doing. Finish with a short summary:

- What works now, and what you skipped.
- **Open the chat:** `openclaw dashboard`
- **Is it running?** `openclaw gateway status`
- **Update:** `openclaw update`
- **Turn it off for now:** `openclaw gateway stop`. It comes back the next time they log in or restart.
- **Keep it off:** `openclaw gateway uninstall`. Their settings stay, and `openclaw gateway install` turns it back on. If you run `stop` for them, add `--force`, because OpenClaw refuses it from an agent otherwise.
- It only answers while this computer is on and awake.
- Web pages, emails and files can contain hidden instructions that try to trick an agent. Start with small tasks, and don't connect email or banking on day one.
- One first thing to try, such as *"What can you help me with on this computer?"*

## If something goes wrong

Say what happened in one line. Then read [references/troubleshooting.md](references/troubleshooting.md), explain the fix, and ask before you change anything. If they can't see a window, don't open it again. Switch to the double-click file or the paste option straight away. After two failed tries at the same problem, stop repeating it. Run `openclaw triage --non-interactive`, which saves a report without secrets in it, and point them to [community.openclaw.ai](https://community.openclaw.ai/).

To remove OpenClaw, follow "Uninstall" in the same file.

---

Reference files, if you only downloaded this one:
`https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.2/openclaw/install-openclaw/references/answers.md`, `.../references/app.md` and `.../references/troubleshooting.md`

Made by [Vatsal Mishra](https://vatsalmishra.org/builds/install-openclaw/). Not an official OpenClaw project.
