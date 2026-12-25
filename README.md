# 📡 Free AI Radar

A curated radar of **genuinely free** AI tools — with quotas, expiry dates,
and no-credit-card badges. No trials that silently convert to paid plans,
no “free” offers that demand a card up front.

**Live demo:** open `index.html` (or serve the folder, see below).

## Features

- 🔍 Search + category filters (chat, agents & coding, APIs, media, compute, student perks)
- 💳 “No card only” toggle — only offers that never ask for a credit card
- ⏰ “Expiring soon” toggle + automatic expired badges
- 🌏 Bilingual UI (English / 中文)
- 🗂️ All data in one JSON file: [`data/tools.json`](data/tools.json)
- ✅ Daily verification script: link liveness + expiry check

## Quick start

```bash
git clone https://github.com/Don457/free-ai-radar.git
cd free-ai-radar
python3 -m http.server 8000
# open http://localhost:8000
```

Any static host works too (GitHub Pages, Cloudflare Pages, …) — there is
no build step and no backend.

## Verify the data

```bash
python3 scripts/verify.py              # check links + expiry, print report
python3 scripts/verify.py --write-report
python3 scripts/verify.py --skip-links # offline expiry check only
```

Exit code is non-zero if a link is dead or an offer has expired, so it
drops straight into cron or GitHub Actions.

## Contributing

Edit `data/tools.json` and open a PR. Rules for new entries:

1. **Truly free** — a real free tier or free credits, not a paid trial.
2. State the quota and expiry date; mark `no_card: false` if a card is required.
3. Link the official site only.
4. Never enable auto top-up / pay-as-you-go to claim a “free” offer,
   and say so in the claim notes when a site pushes it.

Quotas change often — entries carry an `updated` date and the verify
script flags stale offers. Always confirm on the official site.

## License

MIT © Don457

---

# 📡 免费 AI 额度雷达

一份**真正免费**的 AI 工具清单：标明额度、到期日和是否免绑卡。
不收录会悄悄转付费的试用，也不收录一上来就要绑卡的“免费”活动。

## 功能

- 🔍 搜索 + 分类筛选（对话、Agent 与编程、API、媒体、算力、学生优惠）
- 💳 「只看免绑卡」开关
- ⏰ 「即将到期」开关 + 过期自动标记
- 🌏 中英双语界面
- 🗂️ 数据只有一个 JSON 文件：[`data/tools.json`](data/tools.json)
- ✅ 每日核验脚本：查链接存活 + 到期提醒

## 快速开始

```bash
git clone https://github.com/Don457/free-ai-radar.git
cd free-ai-radar
python3 -m http.server 8000
# 打开 http://localhost:8000
```

也可以部署到任何静态托管（GitHub Pages、Cloudflare Pages 等），
无构建步骤、无后端。

## 核验数据

```bash
python3 scripts/verify.py              # 查链接+到期，打印报告
python3 scripts/verify.py --write-report
python3 scripts/verify.py --skip-links # 只查到期（离线）
```

有死链或已过期活动时退出码非零，可直接挂 cron 或 GitHub Actions。

## 参与贡献

改 `data/tools.json` 提 PR 即可。新条目规矩：

1. **真免费**——真实免费档或免费额度，不是付费试用。
2. 写清额度与到期日；需要绑卡的标 `no_card: false`。
3. 只链官网。
4. 领“免费”活动绝不开自动充值/按量付费，站点有此诱导时在备注里写明。

额度经常变动，数据带更新日期，核验脚本会标记过期条目。领取前请以官网为准。

## 许可证

MIT © Don457
