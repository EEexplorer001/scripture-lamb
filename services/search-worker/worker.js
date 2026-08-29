// 读经小羊 · 免费搜索服务(Cloudflare Worker)
// 跑在 CF 边缘(墙外),用 DuckDuckGo 做真搜索,返回干净 JSON。中美用户都调这一个地址即可。
// 部署见同目录 README-deploy.md。用法:GET https://<你的worker>.workers.dev/?q=标普500&k=4
export default {
  async fetch(request) {
    const url = new URL(request.url);
    const q = url.searchParams.get("q") || "";
    const k = Math.min(parseInt(url.searchParams.get("k") || "4", 10) || 4, 8);
    const cors = {
      "Access-Control-Allow-Origin": "*",
      "Content-Type": "application/json; charset=utf-8",
    };
    if (!q) return new Response(JSON.stringify({ results: [] }), { headers: cors });

    const strip = (s) =>
      s.replace(/<[^>]+>/g, " ")
        .replace(/&amp;/g, "&").replace(/&#x27;/g, "'").replace(/&quot;/g, '"')
        .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#\d+;/g, " ")
        .replace(/\s+/g, " ").trim();

    try {
      const ddg = "https://html.duckduckgo.com/html/?q=" + encodeURIComponent(q);
      const r = await fetch(ddg, {
        headers: {
          "User-Agent":
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
          "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        },
      });
      const html = await r.text();
      const results = [];
      const re = /result__a"[^>]*>([\s\S]*?)<\/a>[\s\S]*?result__snippet"[^>]*>([\s\S]*?)<\/a>/g;
      let m;
      while ((m = re.exec(html)) && results.length < k) {
        const title = strip(m[1]);
        if (title) results.push({ title, snippet: strip(m[2]) });
      }
      return new Response(JSON.stringify({ results }), { headers: cors });
    } catch (e) {
      return new Response(JSON.stringify({ results: [], error: String(e) }), { headers: cors });
    }
  },
};
