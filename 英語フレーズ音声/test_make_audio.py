import unittest

import tempfile
from pathlib import Path

from make_audio import category_signature, is_up_to_date, parse_phrases

SAMPLE = """# 英語フレーズ帳

| 分類 | 日本語 | 英語 | 読み方メモ |
|---|---|---|---|
| 声かけ | 立ちましょう | Let's stand up. | レッツ スタンダップ |
| 声かけ | ゆっくりでいいですよ | Take your time! |  |
| 専門会話 | まだ英語なし |  |  |
| 日常 | おはよう | Good morning. |  |
| 雑談 | 元気？ | How's it going? |  |
"""


class ParseTest(unittest.TestCase):
    def test_skips_header_separator_and_empty_english(self):
        rows = parse_phrases(SAMPLE)
        self.assertEqual([r["ja"] for r in rows], ["立ちましょう", "ゆっくりでいいですよ", "おはよう", "元気？"])

    def test_fields(self):
        r = parse_phrases(SAMPLE)[0]
        self.assertEqual(r, {"category": "声かけ", "ja": "立ちましょう", "en": "Let's stand up."})

    def test_unknown_category_kept(self):
        self.assertEqual(parse_phrases(SAMPLE)[-1]["category"], "雑談")


class SkipUnchangedTest(unittest.TestCase):
    def test_signature_changes_only_when_rows_change(self):
        rows = parse_phrases(SAMPLE)
        self.assertEqual(category_signature(rows), category_signature(list(rows)))
        edited = [dict(rows[0], en="Let's stand.")] + rows[1:]
        self.assertNotEqual(category_signature(rows), category_signature(edited))

    def test_up_to_date_needs_files_and_matching_record(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "1_x_聞き流し.mp3", Path(d) / "1_x_シャドーイング.mp3"
            a.write_bytes(b"x")
            cache = {a.name: "s", b.name: "s"}
            self.assertFalse(is_up_to_date([a, b], "s", cache))
            b.write_bytes(b"x")
            self.assertTrue(is_up_to_date([a, b], "s", cache))
            self.assertFalse(is_up_to_date([a, b], "other", cache))


if __name__ == "__main__":
    unittest.main()
