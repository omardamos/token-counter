"""Collect Claude token usage into a permanent local history and build report.html.

Usage: python tokens.py [--no-open] [--install-daily | --remove-daily]
"""
import json, os, re, sqlite3, subprocess, sys, webbrowser
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "history.db"
REPORT = HERE / "report.html"
CHATS = HERE / "conversations.json"
TASK = "ClaudeTokenCounter"
WIDE = re.compile(r"[^\u0000-\u024f]")


def logs_dir():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def local_day(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")
    except (AttributeError, ValueError):
        return ""


def estimate(text):
    wide = len(WIDE.findall(text))
    return -(-(wide * 2 + len(text) - wide) // 4)


def open_db(path=DB):
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS usage(
        key TEXT PRIMARY KEY, source TEXT, project TEXT, model TEXT, day TEXT,
        input INT, output INT, cacheWrite INT, cacheRead INT)""")
    # Early versions stored Arabic labels instead of leaving them to the page.
    con.execute("UPDATE usage SET model='' WHERE source='chat'")
    con.execute("UPDATE usage SET project='' WHERE source='chat' AND project='محادثة بدون اسم'")
    return con


def save(con, row):
    # One reply is logged on several lines: keep the largest counts once.
    con.execute("""INSERT INTO usage VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET
        input=max(input,excluded.input), output=max(output,excluded.output),
        cacheWrite=max(cacheWrite,excluded.cacheWrite), cacheRead=max(cacheRead,excluded.cacheRead)""", row)


def scan_code(con, root):
    bad = 0
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        rows, project = [], None
        for path in sorted(folder.rglob("*.jsonl")):
            try:
                lines = path.open(encoding="utf-8", errors="replace")
            except OSError:
                bad += 1
                continue
            with lines:
                for i, line in enumerate(lines):
                    if not line.strip():
                        continue
                    try:
                        o = json.loads(line)
                    except ValueError:
                        bad += 1
                        continue
                    if not isinstance(o, dict):
                        continue
                    project = project or o.get("cwd")
                    m = o.get("message")
                    u = m.get("usage") if isinstance(m, dict) else None
                    if o.get("type") != "assistant" or not u:
                        continue
                    key = f"{m['id']}:{o.get('requestId') or ''}" if m.get("id") else o.get("uuid") or f"{path}:{i}"
                    rows.append(("code:" + key, m.get("model") or "", local_day(o.get("timestamp")),
                                 u.get("input_tokens") or 0, u.get("output_tokens") or 0,
                                 u.get("cache_creation_input_tokens") or 0, u.get("cache_read_input_tokens") or 0))
        for r in rows:
            save(con, (r[0], "code", project or folder.name, *r[1:]))
    return bad


def scan_chats(con, path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for ci, c in enumerate(data if isinstance(data, list) else data.get("conversations", [])):
        project = (c.get("project") or {}).get("name") or c.get("name") or ""
        for mi, m in enumerate(c.get("chat_messages") or []):
            text = "\n".join(b.get("text") or b.get("thinking") or (json.dumps(b["input"], ensure_ascii=False) if b.get("input") else "")
                             for b in m.get("content") or [])
            text = text if text.strip() else m.get("text") or ""
            text += "\n".join(a.get("extracted_content") or "" for a in m.get("attachments") or [])
            n, human = estimate(text), m.get("sender") == "human"
            key = m.get("uuid") or f"{c.get('uuid') or ci}:{mi}"
            save(con, ("chat:" + key, "chat", project, "", local_day(m.get("created_at") or c.get("created_at")),
                       n if human else 0, 0 if human else n, 0, 0))


def build_report(con, notes):
    cols = ["source", "project", "model", "date", "input", "output", "cacheWrite", "cacheRead"]
    rows = [dict(zip(cols, r)) for r in con.execute("""SELECT source,project,model,day,sum(input),sum(output),
        sum(cacheWrite),sum(cacheRead) FROM usage GROUP BY source,project,model,day""")]
    for r in rows:
        r["date"] = r["date"] and r["date"] + "T12:00:00"
    payload = json.dumps({"rows": rows, "updated": f"{datetime.now():%Y-%m-%d %H:%M}", "notes": notes}, ensure_ascii=False).replace("<", "\\u003c")
    page = (HERE / "index.html").read_text(encoding="utf-8").replace("/*DATA*/null", payload)
    REPORT.write_text(page, encoding="utf-8")
    return len(rows)


def daily(install):
    if os.name != "nt":
        sys.exit("The daily task is for Windows only.")
    if install:
        exe = Path(sys.executable).with_name("pythonw.exe")
        run = f'"{exe if exe.exists() else sys.executable}" "{Path(__file__).resolve()}" --no-open'
        cmd = ["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "20:00", "/TN", TASK, "/TR", run]
    else:
        cmd = ["schtasks", "/Delete", "/F", "/TN", TASK]
    sys.exit(subprocess.run(cmd).returncode)


def main():
    if "--install-daily" in sys.argv or "--remove-daily" in sys.argv:
        daily("--install-daily" in sys.argv)
    con, notes, root = open_db(), [], logs_dir()
    if root.is_dir():
        bad = scan_code(con, root)
        if bad:
            notes.append(["skipped", bad])
    else:
        notes.append(["noLogs", str(root)])
    if CHATS.exists():
        try:
            scan_chats(con, CHATS)
        except (ValueError, AttributeError, TypeError, OSError):
            notes.append(["badChats", None])
    con.commit()
    count = build_report(con, notes)
    con.close()
    if sys.stdout:
        print(f"OK: {count} rows -> report.html")
    if "--no-open" not in sys.argv:
        webbrowser.open(REPORT.as_uri())


if __name__ == "__main__":
    main()
