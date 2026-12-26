# Troubleshooting

For the desktop app, see "Problems" in [app.md](app.md).

Find the symptom, tell the user what it means in one line, and ask before you change anything. These commands only read, so start with them:

```bash
openclaw gateway status
openclaw status
openclaw models status
openclaw channels status --probe
```

`openclaw doctor --lint` also only reads, but it can exit with an error on a healthy install because it counts small warnings. Read the findings before you call it a problem.

**Never run plain `openclaw triage` yourself.** In a terminal it can start another coding agent that makes repairs without asking. `openclaw triage --non-interactive` only saves a report.

## Install

| What you see | What it means | What to do |
| --- | --- | --- |
| `openclaw: command not found` right after installing | This terminal was open before the install | Use the full path from step 2, or open a new terminal |
| `Could not get administrator privileges with sudo` | The installer needs an admin password, which you can't type | Use installer B in step 2 |
| The Mac installer wants Homebrew or an admin account | It's trying to install Node or Git | Use installer B in step 2 |
| A Mac pop-up about "command line developer tools" | Apple's free tools, which include Git, are missing | Tell the user it's from Apple, ask them to click **Install**, and wait until it finishes |
| Git is missing on Linux | Installing it needs an admin password, and installer B would ask for it where the user can't type it | Before you run B, give the user the command for their system to run in their own window, for example `sudo apt install git` |
| The installer stops after about two minutes with no error | Your app cut it off. Windows often needs 5 to 10 minutes | Check whether it's still running. If not, run it again with a longer limit |
| The user can't see a window you opened | Your app runs commands on a hidden desktop. Antigravity does this on Windows | Don't open it again. Use the double-click file in step 3 |
| Windows: Node or another program fails to install, or it hangs | Windows may be asking for approval where nobody can see it | Let the user start the installer, as in step 2 |
| Windows: `running scripts is disabled` | Windows blocked `openclaw.ps1` | Use `openclaw.cmd`. Don't change the policy |
| Windows: `npm error spawn git` | Git is missing | Ask, then install Git for Windows and run the installer again |
| `Unsupported Node` or a Node security warning | Node is too old | Use installer B on Mac or Linux. On Windows, run the installer again |
| The docs or downloads don't load | Network, VPN or company filter | Try another network. The docs are also at `https://github.com/openclaw/openclaw/tree/main/docs` |

More: [Installer](https://docs.openclaw.ai/install/installer), [Node.js](https://docs.openclaw.ai/install/node), [Windows](https://docs.openclaw.ai/platforms/windows)

## Setup and replies

| What you see | What it means | What to do |
| --- | --- | --- |
| `Onboarding needs an interactive TTY` | Setup was run from inside your app | Open a window for the user, as in step 3. Don't work around it with `--non-interactive` |
| `No existing AI access was detected` | No AI login was found on this computer | Normal. The user picks a provider and signs in |
| The AI test fails during setup | Wrong key, no credit, or a plan without that model | The user can retry or pick another one. Nothing is saved until a test passes |
| `ECONNREFUSED 127.0.0.1:18789` | OpenClaw is starting, restarting or stopped | Wait a minute and try again. If it's still there, run `openclaw gateway status`, then `openclaw gateway start` |
| `gateway stop` is refused | OpenClaw protects itself from being stopped by an agent | If the user asked you to stop it, run `openclaw gateway stop --force` |
| Port 18789 is in use | Something else, maybe an older OpenClaw, has it | Find out what it is and tell the user. Don't stop it without asking |
| `Runtime: running`, but the agent never replies | Usually the AI account | Run `openclaw models status`. The user can run `openclaw onboard` again in their window to reconnect |
| `Couldn't connect to the AI service` | The AI provider can't be reached | Check the internet, or that Ollama or LM Studio is running |
| Error 429 or "rate limit" | The AI plan's limit is used up | Wait for it to reset, or use another provider |
| The dashboard asks for a token | This browser isn't connected yet | Run `openclaw dashboard`. If it still asks, the user runs `openclaw gateway auth-token --show` in **their own** window and pastes the result into the dashboard |

More: [Troubleshooting](https://docs.openclaw.ai/help/troubleshooting)

## Telegram

| What you see | What it means | What to do |
| --- | --- | --- |
| `Telegram rejected this bot token` | It wasn't copied completely, or it was revoked | Copy it again from @BotFather into the same window |
| `Telegram bot token unauthorized`, `401`, or `unresolved SecretRef` when you change or remove Telegram | A wrong token was saved | Ask, then run `openclaw config unset channels.telegram` and repeat step 5 |
| The bot doesn't answer | Not connected, or the sender isn't approved | Run `openclaw channels status --probe`, then `openclaw pairing list telegram` |
| The pairing code doesn't work | Codes expire after 1 hour | Send the bot a new message and list the requests again |
| It answers in private but not in a group | Groups are off until they are allowed | Leave that for later: [Telegram setup](https://docs.openclaw.ai/channels/telegram/setup) |

## Uninstall

Only when the user asks. This can't be undone, so go in order:

1. Explain that it deletes OpenClaw's settings, memory and chats, and ask if they want a backup first: `openclaw backup create`. The backup contains their logins, so it must stay private and be saved outside `~/.openclaw`.
2. Show what would go: `openclaw uninstall --dry-run --all --yes --non-interactive`. Keep `--dry-run` in it: that's what makes it only a preview.
3. After a clear yes: `openclaw uninstall --all --yes --non-interactive`
4. Remove the program itself. For installers A and C, run `npm rm -g openclaw`. For installer B, step 3 already removed the command, so only its copy of Node is left: delete the `~/.openclaw` folder. If you added a line to the shell profile, take it out.
5. Remind them to send `/revoke` to @BotFather and to delete any API key they made for it.

More: [Uninstall](https://docs.openclaw.ai/install/uninstall)
