# Bilibili Crawler

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

> 一个基于 Python 的 Bilibili 数据采集爬虫项目，从基础同步请求到异步高并发，从 CSV 到 SQLite，从原始 API 到 WBI 签名，完整展示了爬虫开发的全链路演进过程。

---

## 项目概览

本项目记录了 **Bilibili 爬虫** 从 v1 到 v3 的完整升级历程，每个版本都对应不同的技术栈和能力层级：

| 版本 | 名称 | 核心技术 | 特点 | 抓取速度 |
|------|------|---------|------|---------|
| **v1** | 基础同步版 | requests + CSV | 简单直接，单线程串行 | 1.76s/请求 |
| **v2** | 工程化版 | 类封装 + SQLite + matplotlib | 配置分离、数据库存储、可视化 | 同 v1 |
| **v3** | 异步高级版 | aiohttp + WBI 签名 + 并发 | 异步并发、签名认证、搜索接口 | **0.02s/请求** |

---

## 目录结构

```
bilibili-crawler/
├── v1_sync/                # v1: 基础同步版
│   └── bilibili_ranking.py   # 同步 requests + CSV 导出
├── v2_enhanced/            # v2: 工程化版
│   ├── config.py             # 配置分离（Headers、URL、重试参数）
│   ├── crawler.py            # 爬虫类（Session 复用 + 指数退避重试）
│   ├── storage.py            # SQLite 存储（建表、插入、统计查询）
│   ├── visualize.py          # matplotlib 图表生成（柱状图 + 饼图 + HTML 报告）
│   └── main.py               # 统一入口：抓取 → 存储 → 统计 → 可视化
├── v3_async/               # v3: 异步高级版（含 WBI 签名）
│   ├── crawler_async.py      # aiohttp 异步爬虫 + 自动 WBI 签名
│   ├── wbi_sign.py           # WBI 签名生成器（密钥获取 + 混合 + MD5 签名）
│   ├── storage.py            # SQLite 存储（复用 v2）
│   ├── main.py               # 入口：排行榜 + 并发详情 + 统计
│   ├── compare.py            # 同步 vs 异步性能对比脚本
│   └── test_wbi.py           # WBI 签名功能测试
└── README.md                 # 本文件
```

---

## 快速开始

### 环境要求

- Python 3.9+
- requests / aiohttp / matplotlib

```bash
pip install requests aiohttp matplotlib
```

### 各版本运行方式

#### v1 - 基础同步版

```bash
cd v1_sync
python bilibili_ranking.py
```

输出：终端打印 Top 5，同时保存 `bilibili_ranking.csv`（100 条数据）。

#### v2 - 工程化版

```bash
cd v2_enhanced
python main.py
```

输出：
- 终端：数据摘要 + 分区排行
- 文件：`bilibili.db`（SQLite）、`top_play.png`（播放量排行柱状图）、`category_pie.png`（分区分布饼图）、`report.html`（完整 HTML 报告）

#### v3 - 异步高级版

```bash
cd v3_async
python main.py
```

输出：
- 终端：100 条排行榜 + 20 个视频详情（并发，约 0.7s 完成）+ 数据摘要
- 文件：`bilibili.db`（SQLite）

#### v3 - 性能对比测试

```bash
cd v3_async
python compare.py
```

输出：同步 35s vs 异步 0.37s 的实测对比，提速 **95.7 倍**。

#### v3 - WBI 签名测试

```bash
cd v3_async
python test_wbi.py
```

输出：密钥获取、排行榜（已签名）、搜索（已签名）、视频详情（无需签名）的完整测试。

---

## 版本演进详解

### v1 - 基础同步版

**目标**：跑通 B站排行榜 API，导出 CSV。

**核心代码**：
- `requests.get()` 单请求获取排行榜
- `enumerate()` 生成排名（因为 API 已移除 rank 字段）
- `.get()` 防御式取值，防止 API 字段变更崩溃
- `csv.DictWriter` 导出数据

**踩过的坑**：
- B站 API 字段变更（`rank` 被移除）→ 用 `enumerate()` 代替
- Windows 控制台 emoji 输出崩溃 → 添加 `io.TextIOWrapper` UTF-8 编码修复

---

### v2 - 工程化版

**目标**：从"能跑"到"工程化"——配置分离、数据库存储、可视化。

**核心改进**：

| 改进点 | 实现方式 | 效果 |
|--------|---------|------|
| 配置分离 | `dataclass` + `config.py` | 参数集中管理，不改代码即可调整 |
| 类封装 | `BilibiliCrawler` 类 | 代码可复用、可测试 |
| Session 复用 | `requests.Session()` | TCP 连接复用，效率更高 |
| 指数退避重试 | `2^attempt + jitter` | 遇到限流自动重试，不崩溃 |
| SQLite 存储 | `sqlite3` + `Row` 工厂 | 支持 SQL 查询、去重、增量更新 |
| 数据可视化 | `matplotlib` 水平柱状图 + 饼图 | 直观展示数据分布 |
| HTML 报告 | 内联 base64 图表 + 表格 | 浏览器直接打开查看完整报告 |

---

### v3 - 异步高级版

**目标**：从"工程化"到"高性能"——异步并发 + WBI 签名解锁更多 API。

#### 异步核心原理

```
同步：请求1 → 等待 → 请求2 → 等待 → 请求3 → 等待（串行，CPU 干等）
异步：请求1 → 请求2 → 请求3（并发，同时在路上，CPU 处理其他任务）
```

**三个核心概念**：

| 概念 | 作用 | 代码对应 |
|------|------|---------|
| `async` / `await` | 声明协程，遇到 I/O 挂起 | `async def get_video_info(...)` |
| `asyncio.gather()` | 并发启动所有任务，等待全部完成 | `await asyncio.gather(*tasks)` |
| `Semaphore` | 限制并发数，防止被封 | `asyncio.Semaphore(10)` |

**实测性能**：

| 模式 | 20 个视频详情 | 耗时 | 平均/请求 |
|------|-------------|------|----------|
| 同步 (requests) | 串行 | 35.16s | 1.76s |
| 异步 (aiohttp) | 并发 10 | **0.37s** | **0.02s** |
| **提速倍数** | | **95.7x** | |

#### WBI 签名原理

B站 2023 年起对部分 API 增加了签名验证，只有"带正确签名的请求"才能访问。

**签名流程**：

```
1. 获取密钥：请求 nav 接口 → 提取 img_key + sub_key
2. 混合密钥：拼接 → 用固定索引表重新排列 → mixin_key（32 位）
3. 参数排序：移除空值 → 添加时间戳 wts → 按 key 字典序排序 → 查询字符串
4. 生成签名：排序字符串 + mixin_key + wts → MD5 → w_rid
5. 附加请求：URL 参数中附加 w_rid=...&wts=...
```

**自动签名**：`crawler_async.py` 在 `_request()` 中自动判断 URL 是否需要签名，若需要则自动调用 `WBISigner.encode()`，用户无感知。

**新解锁的 API**：
- 搜索接口 (`x/web-interface/search/all`)：必须带签名
- 排行榜：可选签名（未签名也能访问，但签名后更稳定）

---

## 技术栈

- **HTTP 请求**：requests（同步）/ aiohttp（异步）
- **数据存储**：CSV → SQLite3
- **数据可视化**：matplotlib
- **并发控制**：asyncio + Semaphore
- **安全认证**：WBI 签名（MD5 + 密钥混淆）
- **开发模式**：面向对象、配置分离、防御式编程

---

## 免责声明

本项目仅用于 **学习与研究**，通过 Bilibili 公开 API 获取数据。请遵守：

- [Bilibili 用户协议](https://www.bilibili.com/blackboard/account-useragreement.html)
- [Robots 协议](https://www.bilibili.com/robots.txt)
- 合理控制请求频率，不要对服务器造成压力

严禁将本项目用于任何未经授权的数据抓取或商业用途。

---

## 更新日志

### v3.0.0 (2026-06-25)
- 新增异步爬虫 `crawler_async.py`（aiohttp + asyncio）
- 新增 WBI 签名模块 `wbi_sign.py`（自动签名，无需手动处理）
- 新增搜索接口 `search_all()`（需签名）
- 新增性能对比脚本 `compare.py`（同步 vs 异步，95.7 倍提速）
- 新增 WBI 测试脚本 `test_wbi.py`

### v2.0.0 (2026-06-25)
- 工程化重构：配置分离 `config.py`、类封装 `crawler.py`
- 新增 SQLite 存储 `storage.py`（替代 CSV）
- 新增 matplotlib 可视化 `visualize.py`（柱状图 + 饼图 + HTML 报告）
- 新增指数退避重试机制
- 统一入口 `main.py`

### v1.0.0 (2026-06-25)
- 初始版本：基础同步请求 + CSV 导出
- 支持 Bilibili 排行榜 API
- 防御式取值（`.get()`）防止 API 字段变更崩溃
- Windows UTF-8 编码修复

---

## 致谢

- [Bilibili API 文档](https://github.com/SocialSisterYi/bilibili-API-collect)
- [aiohttp](https://docs.aiohttp.org/)
- [requests](https://requests.readthedocs.io/)

---

**作者**：AI 助手 WorkBuddy 协助开发

**许可证**：MIT
