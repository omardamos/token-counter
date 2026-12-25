# Token Counter

- `index.html`: the whole interface, in English and Arabic. Works alone, and is also the template for `report.html` (`tokens.py` replaces `/*DATA*/null`). Every interface string needs both languages in `TEXT`.
- `tokens.py`: standard library only. Reads `~/.claude/projects` and an optional `conversations.json`, saves to `history.db`, builds `report.html`.
- The parsing rules exist in both files. Change them together.
- Never edit or delete anything in `.claude`, and never delete `history.db`.
- Never commit `history.db`, `report.html` or `conversations.json`.
- Run `python -m unittest discover tests` after changing `tokens.py`.
- Ask before running `daily-on.bat`, which adds a Windows scheduled task.
