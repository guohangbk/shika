#!/usr/bin/env python3
"""把 knowledge/ 正本数据注入 web/template.html，生成 web/index.html。

用法: python3 web/build.py [额外输出路径...]
例:   python3 web/build.py ~/workspace/ts-spaces/shi-qia/index.html
数据只从 knowledge/index.json 与 knowledge/dynasties/*.json 读取，不改卡片文案。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["id", "dynasty", "regime", "period", "year", "era_name", "title", "subtitle",
          "back", "hook", "type", "level", "people", "place", "cause", "consequence",
          "question", "source", "disputed", "tags"]


def main() -> None:
    index = json.loads((ROOT / "knowledge" / "index.json").read_text(encoding="utf-8"))
    regimes, rows = [], []
    for d in index["dynasties"]:
        regimes.append({k: d[k] for k in
                        ("slug", "name", "start", "end", "mainline", "attach_period", "card_count")})
        data = json.loads((ROOT / "knowledge" / d["file"]).read_text(encoding="utf-8"))
        assert len(data["cards"]) == d["card_count"], d["slug"]
        for c in data["cards"]:
            rows.append([c[f] for f in FIELDS] + [d["slug"]])
    assert len(rows) == index["total_cards"] == 845, len(rows)
    assert sum(1 for r in rows if r[-1] == "tang") == 62
    assert [d["name"] for d in regimes if d["start"] <= 1100 <= d["end"]] == \
        ["北宋", "辽", "西夏", "大理"]
    assert any(r[FIELDS.index("year")] == 1100 and "徽宗" in r[FIELDS.index("title")] for r in rows)
    assert any("于谦" in r[FIELDS.index("people")] and r[FIELDS.index("title")] == "北京保卫战"
               for r in rows)
    assert sum(1 for r in rows if r[FIELDS.index("place")] == "咸阳") >= 10

    tpl = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__REGIMES__*/[]",
                       json.dumps(regimes, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("/*__ROWS__*/[]",
                        json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    assert "/*__" not in html
    outputs = [ROOT / "web" / "index.html"] + [Path(p).expanduser() for p in sys.argv[1:]]
    for out in outputs:
        out.write_text(html, encoding="utf-8")
        print(f"{out}  {len(html.encode('utf-8'))} bytes, {len(rows)} cards, {len(regimes)} regimes")


if __name__ == "__main__":
    main()
