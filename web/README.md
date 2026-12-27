# 史卡网站源码

- `template.html`：页面模板（样式与交互逻辑），数据占位符 `/*__REGIMES__*/[]`、`/*__ROWS__*/[]`。
- `build.py`：从 `../knowledge/index.json` 与 `../knowledge/dynasties/*.json` 读取正本数据，注入模板生成 `index.html`。改卡只改 knowledge 里的 JSON，然后跑构建，不要手改生成物里的数据。
- `index.html`：生成物，单文件静态站，845 张卡数据内嵌（gzip 后约 190KB），无后端。

构建并同步到 Muse 空间：

```sh
python3 web/build.py ~/workspace/ts-spaces/shi-qia/index.html
```

构建脚本带断言：总卡数 845、唐 62 张、1100 年命中北宋/辽/西夏/大理且有宋徽宗即位卡、搜于谦命中北京保卫战、咸阳地点卡不少于 10 张。
