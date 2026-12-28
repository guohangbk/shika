# 史卡网站源码

- `template.html`：页面模板（样式与交互逻辑），数据占位符 `/*__REGIMES__*/[]`、`/*__ROWS__*/[]`、`/*__PEOPLE__*/[]`。
- `build.py`：从 `../knowledge/index.json`、`../knowledge/dynasties/*.json` 与 `../knowledge/people.json`（存在时）读取正本数据，注入模板生成 `index.html`。改卡只改 knowledge 里的 JSON，然后跑构建，不要手改生成物里的数据。
- `index.html`：生成物，单文件静态站，卡数据内嵌，无后端、无外部字体请求（系统字体栈）。

构建并同步到 Muse 空间：

```sh
python3 web/build.py ~/workspace/ts-spaces/shi-qia/index.html
```

数据口径（前端已按此适配，字段缺失时容错不崩）：

- `regime` 是 slug 数组，一卡可多家，前端按 regime 展开各政权墙（如澶渊之盟同时进北宋墙与辽墙，在辽墙里按辽主题呈现）。
- 卡后加字段 `answer`（考题答案，背面答案行）、`disputed_reason`（存疑原因）、`year_approx`（年份约数，正面标「约」）、`aliases`（别名数组，进搜索与标签）。
- `knowledge/people.json` 人物表：`name/birth/death/identity/bio/aliases`，接受数组、`{"people": [...]}` 或以姓名为键的对象。人物维度正面显示身份与生卒、背面显示 bio 与事件列表；aliases 让「宋太祖」「孔明」这类称呼能搜到本人卡。
- `era_name` 已统一标注所属政权，前端原样显示。

前端行为：

- URL hash 路由 `#/card/<id>?dim=<维度>&from=<上下文>[&person=][&level=][&flip=1]`，分享链接直达某卡某维度，刷新还原，后退可用，`document.title` 随卡更新。`from` 取值：`today`、`random`、`review`、`regime:<slug>`、`year:<年>[:<slug>]`、`search:<词>`、`tag:<标签>`、`person:<姓名>`。
- 大卡旁「复制链接」复制当前卡链接；「保存图片」纯前端 canvas 手绘 1080×1350 PNG（当前维度正/背面、朝代主题色、史卡标识），文件名含卡名。
- 首屏大卡：今日一卡（日期种子选核心卡）/随机一卡/继续上次；翻面后「记住了/还不熟」自评存 localStorage（`shika.progress.v1`），还不熟次日到期、记住按 3/7/21/60 天间隔，复习队列与核心卡进度在首屏学习条。
- 搜索加权检索标题/人物/别名/标签/地点/副标题/钩子/考题/答案/详情/因果，多词需全命中。
- 卡片墙点击原地翻面并同步大卡；翻面是独立按钮，标签按钮不嵌套在可点击卡面里，隐藏面 inert。

构建校验：卡 id 重复直接失败；卡数与 index 不一致、1100 年政权命中等只打印 WARNING 不阻断（数据组并行改库时 index 可能暂时对不上，以 dynasties 文件为准）。
