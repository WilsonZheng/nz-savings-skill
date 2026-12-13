<div align="center">

# NZ Savings Skill

**免费、合规优先的新西兰本地折扣雷达与比价工具包。**

[![CI](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/WilsonZheng/nz-savings-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![No Paid APIs](https://img.shields.io/badge/APIs-No%20Paid%20APIs-brightgreen.svg)](#设计原则)

[English](README.md) | [简体中文](README.zh-CN.md)

</div>

## 为什么做

新西兰消费者与 AI 助手常缺乏零成本、合规的本地折扣追踪工具。**NZ Savings Skill** 仅使用官方 RSS（Cheapies.nz）与手动下载的开放数据 CSV（MBIE 油价），内置礼貌抓取、熔断保护与透明评分。

## 功能一览

| 功能 | 命令 | 说明 |
| :--- | :--- | :--- |
| 折扣雷达 | `nz-savings deals` | 拉取、解析并按品类阈值评分 Cheapies.nz RSS |
| 每日摘要 | `nz-savings digest` | 合并 `deals` + `groceries` + `fuel` 去重并匹配关注列表 |
| 油价解析 | `nz-savings fuel --csv` | 解析手动下载的 MBIE（CC BY 4.0 NZ）周度油价 CSV |
| 到手价计算 | `nz-savings landed` | `item + shipping + tax - promo`（返现单独列出不扣减） |
| 单价换算 | `nz-savings unit-price` | 将 `500g`/`1kg`/`750ml`/`2L`/`6 pack` 归一化为 `$/100g`、`$/100ml`、`$/each` |
| 关注列表 | `nz-savings watch` | 保存在 `~/.nz-savings` 的本地关键词与目标价监控 |
| 隐私清理 | `nz-savings privacy delete-all` | 一键清除本地 SQLite 观测记录、缓存与关注列表 |

## 快速开始

```bash
git clone https://github.com/WilsonZheng/nz-savings-skill.git
cd nz-savings-skill

PYTHONPATH=src python3 -m nz_savings deals --feed deals --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings digest --min-score 45 --limit 10
PYTHONPATH=src python3 -m nz_savings unit-price --price 5 --qty 500g
```

## 设计原则

1. **合规优先**：仅 HTTPS、检查 `robots.txt`、6 小时缓存、每源每日上限 12 次、遇到 403/429/CAPTCHA 立即熔断不重试。
2. **绝不违规爬虫**：不爬 Grocer、Gaspy、PriceSpy，不跟踪 `/goto/` 跳转。
3. **诚实标注未知**：未知字段保持 `None`（绝不推断为 `0`）；历史低价严格标注为 `"lowest observed in last N days"`。
4. **纯本地状态**：所有 SQLite 观测、缓存与 `watchlist.json` 仅存 `~/.nz-savings`（或 `$NZ_SAVINGS_HOME`）。

## 架构图

```mermaid
flowchart LR
  RSS["Cheapies.nz RSS (5 个订阅源)"] --> Fetcher["PoliteFetcher (6h 缓存, 12次/日, robots.txt)"]
  CSV["手动下载 MBIE 油价 CSV"] --> Sources["sources.py"]
  Fetcher --> Sources
  Sources --> Pricing["pricing.py (NZD 提取, 条件识别, 到手/单价)"]
  Pricing --> Scoring["scoring.py (分品类阈值, 罚分规则)"]
  Scoring --> History["history.py (SQLite + watchlist.json)"]
  History --> CLI["cli.py (deals, digest, fuel, watch, privacy)"]
```

## 测试

```bash
python3 -m compileall -q src tests
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 路线图

- [x] v0.1.0：Cheapies RSS、MBIE 手动 CSV、PoliteFetcher、评分引擎、SQLite 历史、CLI
- [ ] v0.2.0：扩展包装规格解析与更多导出模板

## 免责声明

本工具只支持个人非商业使用。商品价格与库存变化迅速，下单前请务必以商家页面为准。

## 开源协议

[MIT](LICENSE) © 2026 WilsonZheng

MIT 许可证只管代码，数据版权归各个来源，本项目不分发数据。
