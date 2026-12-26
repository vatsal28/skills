# Answers to common questions

Short answers to give the user, checked against the official docs on 26 December 2026 (OpenClaw 2026.12.21). Prices, plans and model names change, so open the linked page before you answer anything about cost. Add `.md` to a docs link to read it as plain text.

## The basics

**What is OpenClaw?**
A free, open-source AI assistant that runs on your own computer. You talk to it in a browser or in apps like Telegram, and it can use files, commands and the web to get things done.
[What is OpenClaw?](https://docs.openclaw.ai/help/faq/what-is-openclaw)

**How is it different from Claude Code or Codex?**
Those are best for coding while you sit with them. OpenClaw is meant to stay on, remember things between chats and answer from your phone.
[Comparison](https://docs.openclaw.ai/help/faq/what-is-openclaw)

**How long does this take?**
The install takes about 2 minutes on a Mac or Linux, and 5 to 10 on Windows. Signing in and setting up Telegram usually take a few minutes more.
[Quick start FAQ](https://docs.openclaw.ai/help/faq-first-run/quick-start)

**Which computer should I use?**
Any Mac, Windows PC or Linux machine that you can leave on. A separate computer is safer, because it keeps the agent away from your personal files, but you don't need one. You don't have to buy a Mac mini.
[Hosting FAQ](https://docs.openclaw.ai/help/faq-first-run/providers-and-hosting)

**Will it work when my laptop is asleep?**
No. It stops when the computer sleeps, shuts down or goes offline. For an agent that's always on, use a computer that stays on, or rent a small server.
[Hosting FAQ](https://docs.openclaw.ai/help/faq-first-run/providers-and-hosting)

**Can it run on a Raspberry Pi?**
Yes. A Pi 5, or a Pi 4 with 2 GB or more, works best, with a 64-bit system.
[Raspberry Pi](https://docs.openclaw.ai/install/raspberry-pi)

**Is there an app instead of the terminal?**
Yes, there are official apps for Mac (macOS 15 or newer) and Windows 10 and 11. Your agent can download and open the right one, or give you the link. See [app.md](app.md).
[Windows](https://docs.openclaw.ai/platforms/windows), [macOS](https://docs.openclaw.ai/platforms/macos)

## Cost and AI accounts

**Is it free?**
OpenClaw is. The AI model it uses may cost money, depending on what you connect.

**Can I use my Claude plan?**
Yes, if Claude Code is installed and signed in on the same computer. Anthropic may charge extra on top of the plan for some of this use, so check the page below and your usage settings first.
[Anthropic](https://docs.openclaw.ai/providers/anthropic)

**Can I use my ChatGPT plan?**
Yes. Pick OpenAI in setup and sign in with ChatGPT. Its limits are separate from the ChatGPT website.
[OpenAI](https://docs.openclaw.ai/providers/openai/setup)

**Can I use Gemini, or my Antigravity login?**
OpenClaw can't reuse an Antigravity or Gemini CLI login for a new setup. Use a Gemini API key, or check which Google options setup lists today.
[Provider FAQ](https://docs.openclaw.ai/help/faq-first-run/providers-and-hosting)

**What is an API key, and what will it cost?**
It's a password that lets OpenClaw use an AI company's models, and you pay for what you use. Set a spending limit on that company's website before you start.

**Can I run it without paying anyone?**
Yes, with a model on your own computer through Ollama or LM Studio. It needs a powerful computer. Small models give weaker answers and are easier to trick.
[Local models](https://docs.openclaw.ai/gateway/local-models)

## Privacy and safety

**Is it safe?**
It's powerful, so treat it like someone you've given access to your computer. By default it only listens on this computer, and strangers who message your bot are not answered. The main risk is hidden instructions in web pages, emails or files that try to trick it.
[Security](https://docs.openclaw.ai/gateway/security), [Security FAQ](https://docs.openclaw.ai/help/faq/security-and-access-control)

**Can it see all my files?**
Yes. It has its own work folder but can reach other files that your user account can open. Limiting that takes extra setup, called sandboxing.
[Sandboxing](https://docs.openclaw.ai/gateway/sandboxing)

**Where does my data go?**
Chats, memory and settings are stored on your computer. Your messages also go to the AI company you connect, and to Telegram if you use it.
[Where things live](https://docs.openclaw.ai/help/faq/where-things-live-on-disk)

**Does OpenClaw collect anything about me?**
It checks for updates daily and sends basic details such as its version and your type of computer. It doesn't send your messages, files or keys. You can turn this off, but turning off the update check also stops automatic updates.
[Telemetry](https://docs.openclaw.ai/gateway/telemetry)

**Can someone else message my bot?**
They can find it, but it won't act on their messages unless you approve them. Never approve a pairing request you don't recognise.
[Pairing](https://docs.openclaw.ai/channels/pairing)

**What if my bot token leaks?**
Send `/revoke` to @BotFather, pick the bot, and put the new token into OpenClaw. The old one stops working.

**Should I add skills or plugins that other people made?**
Not on day one. They are code that runs on your computer, and a clean scan doesn't prove one is safe.
[Security FAQ](https://docs.openclaw.ai/help/faq/security-and-access-control)

## Why does it need this?

**Why do you need to download something? Is it a virus?**
OpenClaw isn't on your computer yet, so it has to be downloaded like any other app. It comes from OpenClaw's own website, and the code is public. Your agent can look through the installer first and tell you where it downloads from.
[Installer](https://docs.openclaw.ai/install/installer)

**Why does your app keep asking me to approve commands?**
It's a safety feature of the agent app you're using. You can approve each one, and you don't need to turn on "always allow" for this.

**Why does it have to run in the background?**
So it can answer after you close the window. It starts with your computer or when you log in. `openclaw gateway stop` turns it off until the next login or restart, and `openclaw gateway uninstall` keeps it off without deleting your settings.
[Gateway service](https://docs.openclaw.ai/cli/gateway/service)

**Why do I type my login in a separate window?**
So it goes straight to OpenClaw. Anything typed in this chat is sent to the company behind this agent and may be saved in its history.

**Why does it need Node.js?**
OpenClaw is written in JavaScript, and Node.js is the program that runs it.
[Node.js](https://docs.openclaw.ai/install/node)

**Can I undo all of this?**
Yes. OpenClaw has its own uninstall command that can preview what it will remove.
[Uninstall](https://docs.openclaw.ai/install/uninstall)
