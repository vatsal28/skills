# Install OpenClaw with your AI agent

A skill that lets Claude Code, Codex, Antigravity, Cursor or a similar agent install [OpenClaw](https://openclaw.ai) on your computer. It tells you what it's doing in one line per step, explains why before it asks for permission, and answers your questions as you go.

It's three Markdown files and no scripts, so you can read all of it before you use it. The software comes from OpenClaw's official installer.

## Use it

Paste this into an agent that can run commands on your computer:

```text
Help me install OpenClaw on this computer.

Download these three files with the terminal, read them in full, and follow SKILL.md:
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.0/openclaw/install-openclaw/SKILL.md
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.0/openclaw/install-openclaw/references/answers.md
https://raw.githubusercontent.com/vatsal28/skills/install-openclaw-v1.0/openclaw/install-openclaw/references/troubleshooting.md

I'm not technical. Tell me in one simple line what you're doing at each step. Before you ask me for any permission, tell me why you need it. Answer my questions as we go. Never ask me to paste a password, API key or bot token into this chat.
```

Or copy this folder into your agent's skills folder and say "Help me install OpenClaw":

- Claude Code: `~/.claude/skills/install-openclaw/`
- Codex and other agents that read shared skills: `~/.agents/skills/install-openclaw/`

## What it does

1. Checks your computer without changing anything
2. Installs OpenClaw
3. Opens OpenClaw's setup, where you sign in to your AI
4. Checks that it runs and replies
5. Connects Telegram, if you want it
6. Runs OpenClaw's safety check

You sign in and paste your Telegram bot token in OpenClaw's own window, so they don't pass through the agent.

## What was tested

Tested on 26 December 2026 with OpenClaw 2026.12.21, on a clean Ubuntu 24.04 (WSL) with a stand-in AI model:

- both Mac/Linux installers, with and without admin rights
- the background service, a reply, the safety check, running the installer twice, and uninstalling
- what happens with a wrong Telegram token
- a full run by an agent that had never seen the skill, with a scripted user who asked questions and changed their mind

**Not tested yet:** a full install on a Mac or on Windows (only the Windows installer's dry run), signing in to a real AI account, and a live Telegram bot. Those steps follow the official docs. If something is off, please [open an issue](https://github.com/vatsal28/skills/issues) without any keys or tokens in it.

## Files

- [SKILL.md](SKILL.md): the steps and rules the agent follows
- [references/answers.md](references/answers.md): short answers about cost, privacy and safety
- [references/troubleshooting.md](references/troubleshooting.md): common problems, and how to uninstall

Made by [Vatsal Mishra](https://vatsalmishra.org). Not an official OpenClaw project. Thanks to the [OpenClaw](https://github.com/openclaw/openclaw) team for the software and the docs.
