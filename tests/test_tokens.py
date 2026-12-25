import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tokens


def reply(id, output, cwd):
    usage = {"input_tokens": 10, "output_tokens": output, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 100}
    return json.dumps({"type": "assistant", "requestId": "r", "cwd": cwd, "timestamp": "2026-12-01T10:00:00.000Z",
                       "message": {"id": id, "model": "m", "usage": usage}})


class TokensTest(unittest.TestCase):
    def setUp(self):
        self.con = tokens.open_db(":memory:")
        self.addCleanup(self.con.close)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def totals(self):
        return dict(self.con.execute("SELECT project, sum(input+output+cacheWrite+cacheRead) FROM usage GROUP BY project"))

    def test_logs_count_each_reply_once(self):
        nested = self.root / "C--one" / "s1" / "subagents"
        nested.mkdir(parents=True)
        (self.root / "C--one" / "s.jsonl").write_text(
            "\n".join([reply("a", 1, "C:\\one"), reply("a", 20, "C:\\one"), reply("b", 7, "C:\\one\\sub"), "{broken", "[]"]))
        (nested / "x.jsonl").write_text(reply("z", 3, "C:\\one"))
        for _ in range(2):
            self.assertEqual(tokens.scan_code(self.con, self.root), 1)
            self.assertEqual(self.totals(), {"C:\\one": 375})

    def test_chats_are_estimated(self):
        path = self.root / "conversations.json"
        path.write_text(json.dumps([{"uuid": "c", "name": "n", "chat_messages": [
            {"uuid": "1", "sender": "human", "text": "abcdefgh"},
            {"uuid": "2", "sender": "assistant", "content": [{"type": "text", "text": "مرحبا"}]}]}]), encoding="utf-8")
        tokens.scan_chats(self.con, path)
        self.assertEqual(self.totals(), {"n": 5})


if __name__ == "__main__":
    unittest.main()
