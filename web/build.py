#!/usr/bin/env python3
"""把 knowledge/ 正本数据注入 web/template.html，生成 web/index.html。

用法: python3 web/build.py [额外输出路径...]
数据只从 knowledge/ 读取，不改卡片文案。
- 卡字段 answer/disputed_reason/year_approx/aliases 为后加字段，缺失时给默认值，
  数据组补齐后自动带上，前端对缺失容错。
- knowledge/people.json（人物表）存在时注入，不存在注入空数组。
  接受三种形态：[ {...}, ... ] / {"people": [...]} / {"姓名": {...}, ...}。
- regime 是 slug 数组（一卡可多家），前端按 regime 展开各政权墙。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 前 20 个是原字段，后 4 个是后加字段（缺失给默认值），最后一位是文件分片 slug
FIELDS = ["id", "dynasty", "regime", "period", "year", "era_name", "title", "subtitle",
          "back", "hook", "type", "level", "people", "place", "cause", "consequence",
          "question", "source", "disputed", "tags",
          "answer", "disputed_reason", "year_approx", "aliases"]
DEFAULTS = {"answer": "", "disputed_reason": "", "year_approx": False, "aliases": []}


def load_people() -> list:
    path = ROOT / "knowledge" / "people.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("people"), list):
        raw = raw["people"]
    elif isinstance(raw, dict):
        raw = [dict(v, name=v.get("name", k)) for k, v in raw.items()
               if isinstance(v, dict)]
    people = []
    for p in raw:
        if not isinstance(p, dict) or not p.get("name"):
            continue
        people.append({
            "name": p["name"],
            "birth": p.get("birth", ""),
            "death": p.get("death", ""),
            "identity": p.get("identity", ""),
            "bio": p.get("bio", ""),
            "aliases": p.get("aliases") or [],
        })
    return people


def dump(obj) -> str:
    # 转义 </script>，避免卡片文案里出现该串时截断脚本
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def main() -> None:
    index = json.loads((ROOT / "knowledge" / "index.json").read_text(encoding="utf-8"))
    regimes, rows = [], []
    for d in index["dynasties"]:
        regimes.append({k: d[k] for k in
                        ("slug", "name", "start", "end", "mainline", "attach_period", "card_count")})
        data = json.loads((ROOT / "knowledge" / d["file"]).read_text(encoding="utf-8"))
        for c in data["cards"]:
            row = [c.get(f, DEFAULTS.get(f)) for f in FIELDS] + [d["slug"]]
            # regime 统一成数组，老数据若是单个 slug 也能展开
            if isinstance(row[FIELDS.index("regime")], str):
                row[FIELDS.index("regime")] = [row[FIELDS.index("regime")]]
            rows.append(row)
    people = load_people()

    # 相对校验：不写死卡数；数据组并行改库时 index 可能暂时对不上，只警告不阻断
    assert len({r[0] for r in rows}) == len(rows), "卡 id 有重复"
    def warn(cond, msg):
        if not cond:
            print(f"WARNING: {msg}", file=sys.stderr)
    warn(len(rows) == index["total_cards"],
         f"卡数 {len(rows)} 与 index.total_cards {index['total_cards']} 不一致，以 dynasties 文件为准")
    warn([d["name"] for d in regimes if d["start"] <= 1100 <= d["end"]] ==
         ["北宋", "辽", "西夏", "大理"], "1100 年政权命中不是北宋/辽/西夏/大理")
    warn(any(r[FIELDS.index("year")] == 1100 and "徽宗" in r[FIELDS.index("title")]
             for r in rows), "1100 年没有徽宗卡")
    warn(any("于谦" in r[FIELDS.index("people")] and r[FIELDS.index("title")] == "北京保卫战"
             for r in rows), "于谦/北京保卫战卡缺失")
    warn(sum(1 for r in rows if r[FIELDS.index("place")] == "咸阳") >= 10,
         "咸阳地点卡少于 10 张")
    # 跨政权卡必须能在每一家展开（澶渊之盟进辽墙）
    chanyuan = [r for r in rows if r[FIELDS.index("title")] == "澶渊之盟"]
    if chanyuan:
        assert "liao" in chanyuan[0][FIELDS.index("regime")], chanyuan[0][FIELDS.index("regime")]

    tpl = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__REGIMES__*/[]", dump(regimes))
    html = html.replace("/*__ROWS__*/[]", dump(rows))
    html = html.replace("/*__PEOPLE__*/[]", dump(people))
    assert "/*__" not in html
    outputs = [ROOT / "web" / "index.html"] + [Path(p).expanduser() for p in sys.argv[1:]]
    for out in outputs:
        out.write_text(html, encoding="utf-8")
        print(f"{out}  {len(html.encode('utf-8'))} bytes, {len(rows)} cards, "
              f"{len(regimes)} regimes, {len(people)} people")


if __name__ == "__main__":
    main()
