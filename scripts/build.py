#!/usr/bin/env python3
"""史卡构建：JSON 为唯一正本，生成 MD 审校稿（勿手改）+ knowledge/index.json + knowledge/lite.json。
用法: python3 scripts/build.py"""
import json, glob, os

ROOT = os.path.join(os.path.dirname(__file__), "..")
# slug -> (主线?, 挂靠时期, 并立说明)
META = {
 "xia":(True,None), "shang":(True,None), "xizhou":(True,None), "dongzhou":(True,None),
 "qin":(True,None), "xihan":(True,None), "xin":(True,None), "donghan":(True,None),
 "sanguo":(True,None), "xijin":(True,None), "dongjin":(True,None),
 "shiliuguo":(False,"dongjin"), "nanbeichao":(True,None), "sui":(True,None),
 "tang":(True,None), "wudai":(True,None),
 "beisong":(True,None), "nansong":(True,None),
 "liao":(False,"song"), "xixia":(False,"song"), "jin":(False,"song"), "dali":(False,"song"),
 "yuan":(True,None), "ming":(True,None), "nanming":(False,"qing"),
 "qing":(True,None), "taiping":(False,"qing"), "minguo":(True,None),
}
ORDER = list(META.keys())

def main():
    dynasties, lite_cards = [], []
    total = 0
    for slug in ORDER:
        path = os.path.join(ROOT, f"knowledge/dynasties/{slug}.json")
        if not os.path.exists(path):
            print("缺文件:", slug); continue
        data = json.load(open(path, encoding="utf-8"))
        cards = data["cards"]; total += len(cards)
        mainline, attach = META[slug]
        dynasties.append({
            "slug": slug, "name": data["dynasty"], "start": data["start"], "end": data["end"],
            "mainline": mainline, "attach_period": attach, "card_count": len(cards),
            "file": f"dynasties/{slug}.json",
            "disputed_count": sum(1 for c in cards if c["disputed"]),
        })
        # MD 审校稿（生成物）
        lines = [f"# {data['dynasty']}（{data['start']} – {data['end']}）", "",
                 "> 生成物：由 scripts/build.py 从同名 JSON 生成，勿手改；改卡请改 JSON 后重跑构建。",
                 f"> 共 {len(cards)} 张。", ""]
        for c in cards:
            y = f"前{-c['year']}年" if c["year"] < 0 else f"{c['year']}年"
            lines += [f"## {c['title']}（{y} {c['era_name']}）", "",
                      f"- 小描述：{c['subtitle']}",
                      f"- 背面：{c['back']}",
                      f"- 钩子：{c['hook']}",
                      f"- 人物：{'、'.join(c['people'])}　地点：{c['place']}",
                      f"- 因果：{c['cause']} → {c['consequence']}",
                      f"- 考题：{c['question']}",
                      f"- 标签：{' '.join('#'+t for t in c['tags'])}",
                      f"- 类型/等级：{c['type']} / {c['level']}　出处：{c['source']}"
                      + ("　存疑" if c["disputed"] else ""), ""]
        open(os.path.join(ROOT, f"knowledge/dynasties/{slug}.md"), "w", encoding="utf-8").write("\n".join(lines))
        for c in cards:
            lite_cards.append({
                "id": c["id"], "title": c["title"], "year": c["year"], "era_name": c["era_name"],
                "dynasty": c["dynasty"], "regime": c["regime"], "period": c["period"],
                "subtitle": c["subtitle"], "type": c["type"], "level": c["level"],
                "people": c["people"], "place": c["place"], "tags": c["tags"],
                "shard": slug,
                "search": " ".join([c["title"], c["subtitle"], c["place"], str(c["year"])]
                                   + c["people"] + c["tags"]),
            })
    lite_cards.sort(key=lambda c: c["year"])
    index = {"total_cards": total, "dynasties": dynasties,
             "note": "JSON 为唯一正本；MD 与 lite.json 为 scripts/build.py 生成物，勿手改。"}
    json.dump(index, open(os.path.join(ROOT, "knowledge/index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    json.dump({"cards": lite_cards}, open(os.path.join(ROOT, "knowledge/lite.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"构建完成：{len(dynasties)} 个朝代/政权，全库 {total} 张，index.json + lite.json + MD 审校稿已生成")

if __name__ == "__main__":
    main()
