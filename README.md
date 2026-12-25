# Token Counter

[العربية](README.ar.md)

See how many Claude tokens each of your projects uses, by project, model and date. The interface is in English and Arabic, and your data stays on your computer.

![Token Counter showing sample data](docs/screenshot-en.png)

## Quick look in the browser

Open [the live page](https://omardamos.github.io/token-counter/) or `index.html`, and choose your Claude Code logs folder:

- Windows: `%USERPROFILE%\.claude\projects`
- macOS or Linux: `~/.claude/projects`

Nothing to install. The page forgets the data when you close it.

## Keep a permanent history

Claude Code deletes old logs (after 30 days by default). `tokens.py` saves the counts in a local database, so they remain after the logs are gone. It needs Python 3.8 or later and no other packages.

- Windows: double-click `run.bat`
- macOS or Linux: `python3 tokens.py`

It creates `history.db` and opens `report.html`. Keep `history.db`: it is the only copy of your older counts.

To refresh the report every day at 20:00 on Windows, run `daily-on.bat`. Run `daily-off.bat` to stop.

## Claude chats

Export your data from Claude settings and unzip it. Choose `conversations.json` in the page, or put it next to `tokens.py` before running.

## What the numbers mean

- **Claude Code** counts are exact and cover only the logs found on this computer.
- **Chat** counts are estimated from message length. Real use is higher, because Claude rereads the chat with every message.
- **Cache reads** are often the largest part. You can leave them out of the totals.

## Before you share

`history.db`, `report.html` and `conversations.json` contain your project names, folder paths or chats. Git ignores them, so do not add them by force.

## Tests

`python -m unittest discover tests`

## License

[MIT](LICENSE). The embedded Alexandria font uses the [SIL Open Font License](docs/FONT-LICENSE.txt).

This is an unofficial tool, not affiliated with Anthropic.
