import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MD = HERE / "英語フレーズ帳.md"
TEMPLATE = HERE / "quiz_template.html"
DEFAULT_OUT = HERE / "eigo-quiz.html"


def parse_quiz_rows(md_text):
    rows = []
    for line in md_text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3 or cells[0] in ("分類", "") or set(cells[0]) <= set("-: "):
            continue
        ja, en = cells[1], cells[2]
        if not ja or not en:
            continue
        yomi = cells[3] if len(cells) > 3 else ""
        rows.append({"category": cells[0], "ja": ja, "en": en, "yomi": yomi})
    return rows


def build(md_path=DEFAULT_MD, out_path=DEFAULT_OUT):
    rows = parse_quiz_rows(Path(md_path).read_text(encoding="utf-8"))
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__PHRASES__", data)
    Path(out_path).write_text(html, encoding="utf-8")
    return Path(out_path), len(rows)


if __name__ == "__main__":
    path, n = build(*sys.argv[1:])
    print(f"{path}（{n}問）")
