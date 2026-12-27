#!/usr/bin/env python3
"""史卡知识库校验：字段/字数/枚举/id唯一/非空率。用法: python3 scripts/validate.py"""
import json, glob, os, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(__file__), "..")
FIELDS = ["id","dynasty","regime","period","year","era_name","title","subtitle","back","hook",
          "type","level","people","place","cause","consequence","question","source","disputed","tags"]
TYPES = {"战争","制度","文化","灾变","人物","外交","经济","科技"}
LEVELS = {"核心","重要","了解"}

def main():
    files = sorted(glob.glob(os.path.join(ROOT, "knowledge/dynasties/*.json")))
    errors, warnings = [], []
    ids, titles = Counter(), Counter()
    total = 0
    nonempty = Counter()
    per_file = {}
    for f in files:
        data = json.load(open(f, encoding="utf-8"))
        cards = data["cards"]
        per_file[data["slug"]] = len(cards)
        years = [c["year"] for c in cards]
        if years != sorted(years):
            errors.append(f"{data['slug']}: cards 未按 year 升序")
        for c in cards:
            total += 1
            ids[c["id"]] += 1; titles[c["title"]] += 1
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
            if not isinstance(c.get("disputed"), bool): errors.append(f"{c['id']}: disputed 非 bool")
            if not isinstance(c.get("regime"), list) or not c["regime"]:
                errors.append(f"{c['id']}: regime 非非空数组")
    dup_ids = [i for i,n in ids.items() if n > 1]
    if dup_ids: errors.append(f"id 重复: {dup_ids}")
    dup_titles = [t for t,n in titles.items() if n > 1]
    if dup_titles: warnings.append(f"title 重复({len(dup_titles)}): {dup_titles[:10]}")
    print(f"文件 {len(files)} 个，全库 {total} 张")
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
