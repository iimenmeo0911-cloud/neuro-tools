import tempfile
import unittest
from pathlib import Path

from make_quiz import build, parse_quiz_rows

SAMPLE = """| 分類 | 日本語 | 英語 | 読み方メモ |
|---|---|---|---|
| 声かけ | 立ちましょう | Let's stand up. | レッツ スタンダップ |
| 専門会話 | まだ英語なし |  |  |
| 日常 | おはよう | Good morning. |  |
"""


class QuizTest(unittest.TestCase):
    def test_rows_include_reading_and_skip_empty_english(self):
        rows = parse_quiz_rows(SAMPLE)
        self.assertEqual(rows[0], {"category": "声かけ", "ja": "立ちましょう", "en": "Let's stand up.", "yomi": "レッツ スタンダップ"})
        self.assertEqual([r["ja"] for r in rows], ["立ちましょう", "おはよう"])

    def test_build_embeds_phrases(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "p.md"
            md.write_text(SAMPLE, encoding="utf-8")
            out, n = build(md, Path(tmp) / "q.html")
            html = out.read_text(encoding="utf-8")
        self.assertEqual(n, 2)
        self.assertNotIn("__PHRASES__", html)
        self.assertIn("Let's stand up.", html)


if __name__ == "__main__":
    unittest.main()
