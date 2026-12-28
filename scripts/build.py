#!/usr/bin/env python3
"""史卡构建：JSON 为唯一正本，生成 MD 审校稿（勿手改）+ knowledge/index.json + knowledge/lite.json。
knowledge/people.json 为人物生平表正本（手维护），构建时原样带入 lite.json 的 people 数组。
用法: python3 scripts/build.py

口径（2026-12-28 阶段1定死）：
- regime 为关联政权 slug 数组，含主政权（卡所在文件 slug，置首位）；
  前端按 regime 展开，跨政权卡在各家卡墙多家可见（如澶渊之盟进辽墙）。
- 子政权（战国诸侯/三国魏蜀吴/十六国/南北朝各朝/五代十国各国等）保留独立 slug，
  登记在下方 SUBREGIMES（slug/名/起止年/父政权），构建时写入 index.json 的 subregimes。
  slug 全库唯一：jin=金（晋国=jinguo、西晋=xijin）、xia=夏朝（赫连夏=helianxia）、
  战国魏=weiguo、曹魏=caowei，余见 SUBREGIMES。
- era_name 统一「政权·年号」（外朝年号标所属政权，如大理卡标北宋·熙宁八年）；
  空（无年号时期）/「无年号」/民国纪年（本身含政权名）除外。双年号以 / 连接各自带前缀。
- disputed=史实真争议，year_approx=年份约数/标志年，两者可并存；
  disputed_reason 说明争议或约数缘由，任一标记为真时必填。
- answer=考题背面标准答案（简短可判对错），question 全库无逐字重复、题面不含答案年份。
- aliases=事件别名（异名/简称），供搜索召回；核心卡必填。
- lite.json 结构：{"cards":[...每卡含 answer/aliases/search...], "people":[人物生平表]}；
  search 为全文检索串（标题/副题/背面/钩子/因果/考题/答案/地点/人物及其庙号别名/事件别名/标签/年份）。
"""
import json, glob, os

ROOT = os.path.join(os.path.dirname(__file__), "..")
# slug -> (主线?, 挂靠时期)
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

# 子政权表：slug -> (名, 起年, 止年, 父政权slug)。起止年为政权存续区间（约数取通说）。
# 楚汉/更始同时补年份入口覆盖（前206–前203、24年原无政权命中）。
SUBREGIMES = {
 # 东周诸侯（父：东周）
 "qinguo": ("秦国", -897, -221, "dongzhou"),
 "qiguo": ("齐国", -1046, -221, "dongzhou"),
 "luguo": ("鲁国", -1046, -256, "dongzhou"),
 "zhengguo": ("郑国", -806, -375, "dongzhou"),
 "chuguo": ("楚国", -1030, -223, "dongzhou"),
 "jinguo": ("晋国", -1033, -376, "dongzhou"),
 "songguo": ("宋国", -1040, -286, "dongzhou"),
 "wuguo": ("吴国", -1199, -473, "dongzhou"),
 "yueguo": ("越国", -1000, -306, "dongzhou"),
 "hanguo": ("韩国", -403, -230, "dongzhou"),
 "zhaoguo": ("赵国", -403, -228, "dongzhou"),
 "weiguo": ("魏国", -403, -225, "dongzhou"),
 "yanguo": ("燕国", -1046, -222, "dongzhou"),
 "zengguo": ("曾国", -1046, -400, "dongzhou"),
 "zouguo": ("邹国", -1000, -350, "dongzhou"),
 "gushu": ("古蜀", -1000, -316, "dongzhou"),
 # 秦汉之际 / 新莽之际（补年份覆盖）
 "chuhan": ("楚汉", -206, -202, "xihan"),
 "xichu": ("西楚", -206, -202, "xihan"),
 "gengshi": ("更始", 23, 25, "donghan"),
 # 三国
 "caowei": ("曹魏", 220, 265, "sanguo"),
 "shuhan": ("蜀汉", 221, 263, "sanguo"),
 "sunwu": ("孙吴", 222, 280, "sanguo"),
 # 十六国
 "chenghan": ("成汉", 304, 347, "shiliuguo"),
 "qianzhao": ("前赵", 304, 329, "shiliuguo"),
 "houzhao": ("后赵", 319, 351, "shiliuguo"),
 "qianliang": ("前凉", 320, 376, "shiliuguo"),
 "daiguo": ("代国", 315, 376, "shiliuguo"),
 "qianqin": ("前秦", 351, 394, "shiliuguo"),
 "qianyan": ("前燕", 337, 370, "shiliuguo"),
 "houyan": ("后燕", 384, 407, "shiliuguo"),
 "houqin": ("后秦", 384, 417, "shiliuguo"),
 "xiqin": ("西秦", 385, 431, "shiliuguo"),
 "houliang": ("后凉", 386, 403, "shiliuguo"),
 "nanliang": ("南凉", 397, 414, "shiliuguo"),
 "nanyan": ("南燕", 398, 410, "shiliuguo"),
 "xiliang": ("西凉", 400, 421, "shiliuguo"),
 "beiliang": ("北凉", 397, 439, "shiliuguo"),
 "beiyan": ("北燕", 409, 436, "shiliuguo"),
 "ranwei": ("冉魏", 350, 352, "shiliuguo"),
 "helianxia": ("赫连夏", 407, 431, "shiliuguo"),
 # 南北朝
 "liusong": ("南朝宋", 420, 479, "nanbeichao"),
 "nanqi": ("南朝齐", 479, 502, "nanbeichao"),
 "liangchao": ("南朝梁", 502, 557, "nanbeichao"),
 "chenchao": ("南朝陈", 557, 589, "nanbeichao"),
 "beiwei": ("北魏", 386, 534, "nanbeichao"),
 "dongwei": ("东魏", 534, 550, "nanbeichao"),
 "xiwei": ("西魏", 535, 557, "nanbeichao"),
 "beiqi": ("北齐", 550, 577, "nanbeichao"),
 "beizhou": ("北周", 557, 581, "nanbeichao"),
 # 唐
 "wuzhou": ("武周", 690, 705, "tang"),
 "tubo": ("吐蕃", 629, 877, "tang"),
 # 五代十国
 "houliangchao": ("后梁", 907, 923, "wudai"),
 "houtangchao": ("后唐", 923, 936, "wudai"),
 "houjinchao": ("后晋", 936, 947, "wudai"),
 "houhanchao": ("后汉", 947, 951, "wudai"),
 "houzhouchao": ("后周", 951, 960, "wudai"),
 "beihan": ("北汉", 951, 979, "wudai"),
 "qianshu": ("前蜀", 907, 925, "wudai"),
 "houshu": ("后蜀", 934, 965, "wudai"),
 "nanhan": ("南汉", 917, 971, "wudai"),
 "nantang": ("南唐", 937, 975, "wudai"),
 "wuyue": ("吴越", 907, 978, "wudai"),
 "wangmin": ("闽", 909, 945, "wudai"),
 "jingnan": ("荆南", 924, 963, "wudai"),
 "machu": ("马楚", 907, 963, "wudai"),
 "yangwu": ("杨吴", 902, 937, "wudai"),
 # 宋元明清并立/前史
 "dangxiangxia": ("党项夏政权", 982, 1038, "xixia"),
 "mongol": ("蒙古", 1206, 1271, "yuan"),
 "dashun": ("大顺", 1644, 1645, "ming"),
 "daxi": ("大西", 1644, 1647, "ming"),
 "houjin": ("后金", 1616, 1636, "qing"),
 "mingzheng": ("明郑", 1662, 1683, "nanming"),
 "nianjun": ("捻军", 1853, 1868, "taiping"),
}

def main():
    people_data = json.load(open(os.path.join(ROOT, "knowledge/people.json"), encoding="utf-8"))
    people_list = people_data["people"]
    person_aliases = {p["name"]: p["aliases"] for p in people_list}
    dynasties, lite_cards = [], []
    total = 0
    for slug in ORDER:
        path = os.path.join(ROOT, f"knowledge/dynasties/{slug}.json")
        assert os.path.exists(path), f"缺文件: {slug}"
        data = json.load(open(path, encoding="utf-8"))
        assert data["slug"] == slug, f"{path}: slug 与文件名不一致"
        cards = data["cards"]; total += len(cards)
        mainline, attach = META[slug]
        dynasties.append({
            "slug": slug, "name": data["dynasty"], "start": data["start"], "end": data["end"],
            "mainline": mainline, "attach_period": attach, "card_count": len(cards),
            "file": f"dynasties/{slug}.json",
            "disputed_count": sum(1 for c in cards if c["disputed"]),
            "year_approx_count": sum(1 for c in cards if c["year_approx"]),
        })
        # MD 审校稿（生成物）
        lines = [f"# {data['dynasty']}（{data['start']} – {data['end']}）", "",
                 "> 生成物：由 scripts/build.py 从同名 JSON 生成，勿手改；改卡请改 JSON 后重跑构建。",
                 f"> 共 {len(cards)} 张。", ""]
        for c in cards:
            y = f"前{-c['year']}年" if c["year"] < 0 else f"{c['year']}年"
            if c["year_approx"]: y = "约" + y
            marks = ""
            if c["disputed"]: marks += f"　存疑：{c['disputed_reason']}"
            elif c["year_approx"]: marks += f"　年份约数：{c['disputed_reason']}"
            lines += [f"## {c['title']}（{y} {c['era_name']}）", "",
                      f"- 小描述：{c['subtitle']}",
                      f"- 背面：{c['back']}",
                      f"- 钩子：{c['hook']}",
                      f"- 人物：{'、'.join(c['people'])}　地点：{c['place']}",
                      f"- 因果：{c['cause']} → {c['consequence']}",
                      f"- 考题：{c['question']}　答案：{c['answer']}",
                      f"- 别名：{'、'.join(c['aliases'])}",
                      f"- 标签：{' '.join('#'+t for t in c['tags'])}",
                      f"- 类型/等级：{c['type']} / {c['level']}　出处：{c['source']}"
                      f"　政权：{','.join(c['regime'])}" + marks, ""]
        open(os.path.join(ROOT, f"knowledge/dynasties/{slug}.md"), "w", encoding="utf-8").write("\n".join(lines))
        for c in cards:
            lite_cards.append({
                "id": c["id"], "title": c["title"], "year": c["year"], "era_name": c["era_name"],
                "dynasty": c["dynasty"], "regime": c["regime"], "period": c["period"],
                "subtitle": c["subtitle"], "type": c["type"], "level": c["level"],
                "people": c["people"], "place": c["place"], "tags": c["tags"],
                "disputed": c["disputed"], "disputed_reason": c["disputed_reason"],
                "year_approx": c["year_approx"],
                "question": c["question"], "answer": c["answer"],
                "aliases": c["aliases"],
                "shard": slug,
                "search": " ".join(
                    [c["title"], c["subtitle"], c["back"], c["hook"], c["cause"],
                     c["consequence"], c["question"], c["answer"], c["place"],
                     c["era_name"], str(c["year"])]
                    + c["people"] + c["tags"] + c["aliases"]
                    + [a for p in c["people"] for a in person_aliases.get(p, [])]),
            })
    lite_cards.sort(key=lambda c: c["year"])
    subregimes = [{"slug": s, "name": n, "start": a, "end": b, "parent": p}
                  for s, (n, a, b, p) in SUBREGIMES.items()]
    # 相对校验（不写死卡数）：生成物与正本必须自洽
    assert total == sum(d["card_count"] for d in dynasties), "index 卡数与各文件之和不一致"
    assert total == len(lite_cards), "lite 卡数与正本不一致"
    assert len({c["id"] for c in lite_cards}) == total, "lite id 不唯一"
    main_slugs = {d["slug"] for d in dynasties}
    assert not (main_slugs & set(SUBREGIMES)), "子政权 slug 与主政权碰撞"
    assert all(p in main_slugs for _, _, _, p in SUBREGIMES.values()), "子政权父政权未登记"
    assert all(r in main_slugs or r in SUBREGIMES
               for c in lite_cards for r in c["regime"]), "regime 含未登记 slug"
    index = {"total_cards": total, "total_people": len(people_list),
             "dynasties": dynasties, "subregimes": subregimes,
             "regime_note": "regime 为关联政权 slug 数组，含主政权（置首）；前端按 regime 展开多家可见。子政权见 subregimes。",
             "era_note": "era_name 统一「政权·年号」，外朝年号标所属政权；空/无年号/民国纪年除外。",
             "people_note": "人物生平表正本 knowledge/people.json（name/birth/death/identity/bio/aliases/card_count），lite.json 的 people 数组为其副本；卡 people 用规范名，搜庙号/字号靠 aliases。",
             "note": "JSON 为唯一正本；MD 与 lite.json 为 scripts/build.py 生成物，勿手改。"}
    json.dump(index, open(os.path.join(ROOT, "knowledge/index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    json.dump({"cards": lite_cards, "people": people_list},
              open(os.path.join(ROOT, "knowledge/lite.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"构建完成：{len(dynasties)} 个朝代/政权 + {len(subregimes)} 个子政权，全库 {total} 张，"
          f"人物生平表 {len(people_list)} 人，index.json + lite.json + MD 审校稿已生成")

if __name__ == "__main__":
    main()
