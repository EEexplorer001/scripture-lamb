# 免费搜索服务(Cloudflare Worker)· 部署

小羊的"世界模式"上网搜索走这个服务:它跑在 CF 边缘(**墙外**),用 DuckDuckGo 做真搜索、返回干净 JSON。
**中美用户都只调你这一个地址**,普通用户零安装、零 key。免费额度 10 万次/天,个人用绰绰有余。

## 一次性部署(约 5 分钟,$0)
1. 注册免费 Cloudflare 账号:https://dash.cloudflare.com/sign-up
2. 装 wrangler 并登录:
   ```bash
   npm install -g wrangler
   wrangler login
   ```
3. 在本目录部署:
   ```bash
   cd services/search-worker
   wrangler deploy
   ```
   部署完会打印一个地址,形如 `https://scripture-lamb-search.<你的子域>.workers.dev`。
4. 把这个地址告诉大脑(启动前设环境变量):
   ```bash
   SEARCH_SERVICE_URL="https://scripture-lamb-search.xxx.workers.dev" \
   WORLD_SENSE=1 ./.venv/bin/python run.py
   ```
   或写进你的启动脚本 / 打包默认配置。

## 自测
```bash
curl "https://scripture-lamb-search.xxx.workers.dev/?q=标普500%20今天&k=4"
# 应返回 {"results":[{"title":"...","snippet":"..."}, ...]}
```

## 说明
- 默认 `SEARCH_BACKEND=service`;设了 `SEARCH_SERVICE_URL` 就用它,没设则退回本地 bing(结果差,仅兜底)。
- 想换更强的:`SEARCH_BACKEND=tavily` + `TAVILY_API_KEY=...`(免费额度,api.tavily.com)。
- Worker 内部用 DDG;想换别的搜索源改 `worker.js` 里的 fetch 即可。
