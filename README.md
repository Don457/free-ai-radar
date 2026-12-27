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
python3 scripts/verify.py              # schema + links + expiry, print report
python3 scripts/verify.py --write-report
python3 scripts/verify.py --skip-links # offline: schema + expiry only
python3 scripts/verify.py --skip-links --today 2027-01-03  # preview a future date
python3 -m unittest discover -s tests  # offline tests for the verifier
```

Exit code is non-zero if the data schema is invalid, a link is dead,
or an offer has expired, so it drops straight into cron or GitHub
Actions. Data not updated in 45+ days and unknown extra fields are
warnings only. Expired offers are also badged on the site and sorted
to the bottom; `--today` lets you preview which entries will expire
by a given date before they do.

## Contributing

Edit `data/tools.json` and open a PR. Rules for new entries:

1. **Truly free** — a real free tier or free credits, not a paid trial.
2. State the quota and expiry date; mark `no_card: false` if a card is required.
3. Link the official site only.
4. Never enable auto top-up / pay-as-you-go to claim a “free” offer,
   and say so in the claim notes when a site pushes it.

Quotas change often — the data file carries an `updated` date and the
verify script flags stale offers. Always confirm on the official site.

Each entry in `data/tools.json` has exactly these fields (the verify
script rejects anything else, so run it before opening a PR):

| Field | Type | Meaning |
|---|---|---|
| `name` | string | Tool name (unique, case-insensitive) |
| `category` | string | One of the `categories[].id` values |
| `quota` / `quota_zh` | string | Free quota, English / Chinese |
| `claim` / `claim_zh` | string | How to claim, English / Chinese |
| `url` | string | Official site, `https://` only (unique) |
| `no_card` | boolean | `true` if no credit card is ever required |
| `expiry` | string \| null | Offer end date `YYYY-MM-DD`, or `null` if open-ended |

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
python3 scripts/verify.py              # 查数据格式+链接+到期，打印报告
python3 scripts/verify.py --write-report
python3 scripts/verify.py --skip-links # 离线：只查格式+到期
python3 scripts/verify.py --skip-links --today 2027-01-03  # 预演未来某天哪些过期
python3 -m unittest discover -s tests  # 核验脚本的离线测试
```

数据格式不对、有死链或活动已过期时退出码非零，可直接挂 cron 或
GitHub Actions；数据超过 45 天没更新、多余字段只警告不报错。
已过期条目在网站上会打过期标记并沉到列表底部。

## 参与贡献

改 `data/tools.json` 提 PR 即可。新条目规矩：

1. **真免费**——真实免费档或免费额度，不是付费试用。
2. 写清额度与到期日；需要绑卡的标 `no_card: false`。
3. 只链官网。
4. 领“免费”活动绝不开自动充值/按量付费，站点有此诱导时在备注里写明。

额度经常变动，数据带更新日期，核验脚本会标记过期条目。领取前请以官网为准。

`data/tools.json` 每条只有这些字段（核验脚本会拦截多余/缺失字段，
提 PR 前先跑一遍）：`name` 名称（不重名）、`category` 分类 id、
`quota`/`quota_zh` 额度（英/中）、`claim`/`claim_zh` 领取方式（英/中）、
`url` 官网（必须 https、不重复）、`no_card` 是否免绑卡（布尔）、
`expiry` 到期日 `YYYY-MM-DD` 或 `null`（长期有效）。

## 许可证

MIT © Don457
