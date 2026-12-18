<div align="center">

# 🐼 省钱 Skill · NZ Savings Skill

**全免费、合规优先的新西兰日常省钱比价 Skill。**

每日神价雷达 · 落地价计算 · 单位价比价 · 关注清单 · 油价趋势

[English](README.md) · [Skill 使用指南](SKILL.md) · [数据源与合规](SOURCES.md) · [验收记录](docs/ACCEPTANCE.md)

</div>

---

## 为什么做这个

很多“优惠工具”要么收 API 费，要么抓人家没同意的网站，要么拿虚标
原价的假半价刷屏。这个项目反着来：

- **全免费**：不买 API、不要 Key、不要订阅，Python 标准库搞定。
- **合规优先**：每个数据源先在 [SOURCES.md](SOURCES.md) 里分类，
  许可不明的默认不开自动化；遇到 403/CAPTCHA 就停用，绝不绕。
- **算账诚实**：返现永远不从实付价里扣；运费未知就不报总价；
  没有 90 天观测数据，禁用“史低”这个词。
- **为新西兰而生**：全 NZD、奥克兰优先、分品类阈值——超市单位价
  降 30% 是真好价，虚标 RRP 的五折不是。

## 能干什么

| 功能 | 方式 |
|---|---|
| 🔥 每日神价日报 | Cheapies RSS 按品类阈值、社区投票、到期、附加条件打分；会员价/凑单/定向优惠降权，过期直接排除 |
| 🧮 落地价 | 商品价+运费+税费−立减，返现单独列为或有金额 |
| ⚖️ 单位价 | $/100g、$/100ml、$/个 统一换算，规格不同也能比 |
| 🎯 关注清单 | 只存本机，命中目标价在日报里提醒 |
| 📉 价格历史 | 本机 SQLite；常态促销识别（30 天内 ≥14 天同价降权） |
| ⛽ 油价趋势 | MBIE 官方周度全国均价（CC BY 4.0），手动下载 CSV 后解析 |
| 🛒 浏览器流程 | SKILL.md 里有 PriceSpy/商家、超市整篮、电费宽带、吃喝机票的手动核查打法，不写爬虫 |

## 快速开始

```bash
git clone https://github.com/WilsonZheng/nz-savings-skill.git
cd nz-savings-skill

PYTHONPATH=src python3 -m nz_savings digest
PYTHONPATH=src python3 -m nz_savings deals --feed groceries --limit 10
PYTHONPATH=src python3 -m nz_savings watch add "airpods" --max-price 250
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --cashback-pct 10
PYTHONPATH=src python3 -m nz_savings unit-price --price 9 --qty 1kg
```

作为 **Muse skill** 使用：把本目录放进自定义 skills 目录，
然后直接问“查本周超市半价”“搜某款数码史低”“看宽带电费返现”，
[SKILL.md](SKILL.md) 会指导 agent 按核价流程走。

## 原则

1. **搜索摘要只是线索，不是价格。** 推荐前必须打开商家页核价。
2. **没好价的日报也是好日报。** 不拿 10% 促销凑数。
3. **隐私默认本机。** 关注清单、历史、缓存都在 `~/.nz-savings/`，
   repo 里只有代码和合成测试数据。一键清除：
   `PYTHONPATH=src python3 -m nz_savings privacy delete-all`。
4. **礼貌抓取是结构性的。** 6 小时缓存、每日请求上限、robots
   检查、真实 User-Agent、被拒自动熔断。

## 测试

测试完全离线（禁用 socket）：

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

真实数据验收的样本量、提取准确率和已知局限，诚实记录在
[docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。

## 免责声明

价格变得快，社区帖子也可能写错，下单前请打开商家页核价。
本工具供个人使用，不构成财务建议。第三方内容归其权利人所有，
见 [SOURCES.md](SOURCES.md)。

## 许可证

本项目代码 [MIT](LICENSE)。数据归各自权利人（MBIE 数据为
CC BY 4.0 NZ，需注明出处）。
