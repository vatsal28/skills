# Install OpenClaw with your AI agent

A skill that lets Claude Code, Codex, Antigravity, Cursor or a similar agent install [OpenClaw](https://openclaw.ai) on your computer. It tells you what it's doing in one line per step, explains why before it asks for permission, and answers your questions as you go.

It works on Mac, Windows and Linux, with the official desktop app or the terminal installer. It's four Markdown files and no scripts, so you can read all of it before you use it. The software itself comes from OpenClaw.

## Use it

Paste this into an agent that can run commands on your computer:

```text
Help me install OpenClaw on this computer.

Download these four files with the terminal, read them in full, and follow SKILL.md:
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.2/openclaw/install-openclaw/SKILL.md
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.2/openclaw/install-openclaw/references/app.md
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.2/openclaw/install-openclaw/references/answers.md
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.2/openclaw/install-openclaw/references/troubleshooting.md

I'm not technical. Tell me in one simple line what you're doing at each step. Before you ask me for any permission, tell me why you need it. Answer my questions as we go. Never ask me to paste a password, API key or bot token into this chat.
```

Or copy this folder into your agent's skills folder and say "Help me install OpenClaw":

- Claude Code: `~/.claude/skills/install-openclaw/`
- Codex and other agents that read shared skills: `~/.agents/skills/install-openclaw/`

## What it does

1. Checks your computer without changing anything
2. Installs OpenClaw, as the desktop app or from the terminal
3. Guides you through OpenClaw's setup, where you sign in to your AI
4. Checks that it runs and replies
5. Connects Telegram, if you want it
6. Runs OpenClaw's safety check

You sign in and paste your Telegram bot token in OpenClaw's own window or app, so they don't pass through the agent.

## What was tested

Tested on 26 December 2026 on clean machines, with a stand-in AI model:

| | What ran |
| --- | --- |
| **Terminal** (OpenClaw 2026.12.21) on macOS 15 and 26, Windows 11 (ARM), Windows Server 2025 and Ubuntu 24.04 | Install, background service, a reply, the safety check, stop and start, uninstall |
| **Mac app** 2026.12.20 on macOS 26 and 2026.10.9 on macOS 15 | Download, Apple signature check, install, opens to the setup screen |
| **Windows app** 2026.12.16 on Windows 11 (ARM) and Windows Server 2025 | Download, signature check, install, opens to the setup screen |
| **Windows steps on a hidden desktop,** the way Antigravity runs commands, on Windows 11 (ARM) and Windows Server 2025 | The app installer and the terminal setup both open where the user can see them, with and without Node installed |

An agent that had never seen the skill also ran version 1.0 from start to finish on Linux.

**Not tested yet:** clicking through the rest of the setup in the apps, signing in to a real AI account, and a live Telegram bot. Those steps follow the official docs. If something is off, please [open an issue](https://github.com/vatsal28/skills/issues) without any keys or tokens in it.

## Files

- [SKILL.md](SKILL.md): the steps and rules the agent follows
- [references/app.md](references/app.md): the official Mac and Windows apps
- [references/answers.md](references/answers.md): short answers about cost, privacy and safety
- [references/troubleshooting.md](references/troubleshooting.md): common problems, and how to uninstall

Made by [Vatsal Mishra](https://vatsalmishra.org). Not an official OpenClaw project. Thanks to the [OpenClaw](https://github.com/openclaw/openclaw) team for the software and the docs.
