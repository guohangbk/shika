#!/usr/bin/env python3
"""史卡知识库校验：结构 + 语义。用法: python3 scripts/validate.py

语义校验（2026-12-28 阶段1）：
- regime slug 必须已登记（28 主政权或 build.py SUBREGIMES 子政权表），且含主政权（文件 slug）。
- 卡年份须落在至少一个关联政权区间内。容差：一般卡 ±1 年（禅代/建国跨年、势力前身）；
  year_approx 卡 ±60 年（夏商周断代等年代推定）。超容差报错。
- question 全库无逐字重复（阶段2起拦截）；answer 必填且简短；question 不得含答案年份。
- aliases 必填数组，核心卡不得为空；不得含卡 title 本身或重复项。
- knowledge/people.json 人物生平表：字段齐全、bio≤60字、name 唯一，
  ≥3 卡人物必须全覆盖；卡 people 须用规范名（不得用他人 aliases 异名，梁太后同名异人除外）。
- disputed 或 year_approx 为真必须有 disputed_reason；两者皆假 reason 必须为空。
- era_name 格式：空 / 无年号 / 民国纪年 / 「政权·年号」（双年号各自带前缀）。
- id 全库唯一。
"""
import json, glob, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
from build import SUBREGIMES

ROOT = os.path.join(os.path.dirname(__file__), "..")
FIELDS = ["id","dynasty","regime","period","year","era_name","title","subtitle","back","hook",
          "type","level","people","place","cause","consequence","question","answer","source",
          "disputed","disputed_reason","year_approx","aliases","tags"]
TYPES = {"战争","制度","文化","灾变","人物","外交","经济","科技"}
LEVELS = {"核心","重要","了解"}

def main():
    files = sorted(glob.glob(os.path.join(ROOT, "knowledge/dynasties/*.json")))
    errors, warnings = [], []
    ids, titles, questions = Counter(), Counter(), Counter()
    total = 0
    nonempty = Counter()
    per_file = {}
    # 政权区间表：主政权取文件 start/end，子政权取 SUBREGIMES
    intervals = {}
    datasets = []
    for f in files:
        data = json.load(open(f, encoding="utf-8"))
        datasets.append(data)
        intervals[data["slug"]] = (data["start"], data["end"])
    for slug, (name, start, end, parent) in SUBREGIMES.items():
        if slug in intervals:
            errors.append(f"子政权 slug 与主政权碰撞: {slug}")
        if parent not in intervals:
            errors.append(f"子政权 {slug}: 父政权 {parent} 未登记")
        if start > end:
            errors.append(f"子政权 {slug}: 起止年倒置 {start}>{end}")
        intervals[slug] = (start, end)
    for data in datasets:
        cards = data["cards"]
        per_file[data["slug"]] = len(cards)
        years = [c["year"] for c in cards]
        if years != sorted(years):
            errors.append(f"{data['slug']}: cards 未按 year 升序")
        for c in cards:
            total += 1
            ids[c["id"]] += 1; titles[c["title"]] += 1; questions[c["question"]] += 1
            for k in FIELDS:
                if k not in c:
                    errors.append(f"{c.get('id')}: 缺字段 {k}")
                elif c[k] not in ("", [], None):
                    nonempty[k] += 1
            if len(c.get("subtitle","")) > 30: errors.append(f"{c['id']}: subtitle>30")
            if len(c.get("back","")) > 100: errors.append(f"{c['id']}: back>100")
            if not isinstance(c.get("year"), int): errors.append(f"{c['id']}: year 非整数")
            if c.get("type") not in TYPES: errors.append(f"{c['id']}: type 非法 {c.get('type')}")
            if c.get("level") not in LEVELS: errors.append(f"{c['id']}: level 非法")
            if not c.get("people"): errors.append(f"{c['id']}: people 空")
            if not c.get("place"): errors.append(f"{c['id']}: place 空")
            if not c.get("tags"): errors.append(f"{c['id']}: tags 空")
            if not c.get("question"): errors.append(f"{c['id']}: question 空")
            if not c.get("answer"): errors.append(f"{c['id']}: answer 空")
            elif len(c["answer"]) > 60: errors.append(f"{c['id']}: answer>60字")
            if isinstance(c.get("year"), int) and re.search(
                    rf"(?<!\d){abs(c['year'])}年", c.get("question", "")):
                errors.append(f"{c['id']}: question 含答案年份 {c['year']}")
            al = c.get("aliases")
            if not isinstance(al, list):
                errors.append(f"{c['id']}: aliases 非数组")
            else:
                if c.get("level") == "核心" and not al:
                    errors.append(f"{c['id']}: 核心卡 aliases 空")
                if len(al) != len(set(al)):
                    errors.append(f"{c['id']}: aliases 有重复 {al}")
                if c.get("title") in al:
                    errors.append(f"{c['id']}: aliases 含 title 本身")
            if not isinstance(c.get("disputed"), bool): errors.append(f"{c['id']}: disputed 非 bool")
            if not isinstance(c.get("year_approx"), bool): errors.append(f"{c['id']}: year_approx 非 bool")
            if (c.get("disputed") or c.get("year_approx")) and not c.get("disputed_reason"):
                errors.append(f"{c['id']}: disputed/year_approx 为真但 disputed_reason 空")
            if not (c.get("disputed") or c.get("year_approx")) and c.get("disputed_reason"):
                errors.append(f"{c['id']}: 未标存疑/约数但 disputed_reason 非空")
            era = c.get("era_name","")
            if era and era != "无年号" and not era.startswith("民国"):
                if any("·" not in part for part in era.split("/")):
                    errors.append(f"{c['id']}: era_name 未按「政权·年号」标注: {era}")
            regime = c.get("regime")
            if not isinstance(regime, list) or not regime:
                errors.append(f"{c['id']}: regime 非非空数组")
            else:
                if data["slug"] not in regime:
                    errors.append(f"{c['id']}: regime 未含主政权 {data['slug']}")
                unreg = [r for r in regime if r not in intervals]
                if unreg:
                    errors.append(f"{c['id']}: regime 含未登记 slug {unreg}")
                elif isinstance(c.get("year"), int):
                    tol = 60 if c.get("year_approx") else 1
                    if not any(intervals[r][0] - tol <= c["year"] <= intervals[r][1] + tol
                               for r in regime):
                        errors.append(
                            f"{c['id']}: year {c['year']} 不在任一关联政权区间内"
                            f"（容差±{tol}）regime={regime}")
    dup_ids = [i for i,n in ids.items() if n > 1]
    if dup_ids: errors.append(f"id 重复: {dup_ids}")
    dup_titles = [t for t,n in titles.items() if n > 1]
    if dup_titles: warnings.append(f"title 重复({len(dup_titles)}): {dup_titles[:10]}")
    dup_q = [(q,n) for q,n in questions.items() if n > 1]
    if dup_q:
        errors.append(f"question 逐字重复 {len(dup_q)} 种、共 {sum(n for _,n in dup_q)} 张"
                      f"（模板题不许回潮）: {sorted(dup_q, key=lambda x:-x[1])[:3]}")
    # 人物生平表校验
    people_path = os.path.join(ROOT, "knowledge/people.json")
    people_total = 0
    if not os.path.exists(people_path):
        errors.append("knowledge/people.json 不存在")
    else:
        pdata = json.load(open(people_path, encoding="utf-8"))
        plist = pdata.get("people", [])
        people_total = len(plist)
        pnames = Counter(p.get("name") for p in plist)
        dup_p = [n for n, k in pnames.items() if k > 1]
        if dup_p: errors.append(f"people.json name 重复: {dup_p}")
        alias_owner = {}
        for p in plist:
            for k in ("name","birth","death","identity","bio","aliases"):
                if k not in p or p[k] in ("", None):
                    errors.append(f"people.json {p.get('name')}: 缺/空字段 {k}")
            if len(p.get("bio", "")) > 60:
                errors.append(f"people.json {p.get('name')}: bio>60字")
            if not isinstance(p.get("aliases"), list):
                errors.append(f"people.json {p.get('name')}: aliases 非数组")
            else:
                for a in p["aliases"]:
                    alias_owner.setdefault(a, p["name"])
        card_people = Counter()
        for data in datasets:
            for c in data["cards"]:
                card_people.update(c["people"])
        missing = [n for n, k in card_people.items() if k >= 3 and n not in pnames]
        if missing:
            errors.append(f"people.json 未覆盖 ≥3 卡人物: {missing}")
        # 卡 people 用异名（是他人 aliases 且本身不是规范名）报错；同名异人（梁太后）本身是规范名不报
        bad = sorted({n for n in card_people
                      if n in alias_owner and n not in pnames})
        if bad:
            errors.append(f"卡 people 含异名未归一（应改规范名）: "
                          f"{[(n, alias_owner[n]) for n in bad]}")
    print(f"文件 {len(files)} 个，全库 {total} 张，子政权 {len(SUBREGIMES)} 个，"
          f"人物生平表 {people_total} 人")
    for slug, n in per_file.items(): print(f"  {slug}: {n}")
    print("字段非空率:")
    for k in FIELDS:
        print(f"  {k}: {nonempty[k]}/{total} = {nonempty[k]/total:.1%}" if total else f"  {k}: -")
    for w in warnings: print("WARN:", w)
    if errors:
        print(f"校验失败 {len(errors)} 项:")
        for e in errors[:50]: print("  ERR:", e)
        sys.exit(1)
    print("校验通过")

if __name__ == "__main__":
    main()
