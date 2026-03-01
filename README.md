# Feishu Job Crawler

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

出于想学习了解一下大厂的招聘需求和招聘情况，快速使用AI搭建了一个基于飞书招聘的爬虫框架。可以获取到公司的岗位列表和岗位信息。

帮助更多求职者更好了解行情。

## 特性

- 🎯 **通用性强** - 支持所有使用飞书招聘系统的公司
- 🛡️ **反爬措施** - 内置随机延迟、User-Agent轮换
- 💾 **数据持久化** - SQLite 存储，支持断点续传
- 🔧 **易于使用** - 命令行工具，一行命令即可运行

## 快速开始

### 安装

```bash
# 克隆仓库
git clone <repository-url>
cd feishu-job-crawler

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装浏览器
playwright install chromium
```

### 使用

```bash
# 查看帮助
python crawler.py --help

# 抓取字节跳动职位
python crawler.py preset bytedance --max-pages 2

# 抓取智谱AI职位
python crawler.py preset zhipu --max-pages 5

# 自定义目标
python crawler.py custom "MyCompany" "https://mycompany.jobs.feishu.cn"
```

### 编程使用

```python
import asyncio
from src.feishu_crawler import FeishuJobCrawler

async def main():
    crawler = FeishuJobCrawler(
        company_name="字节跳动",
        base_url="https://jobs.bytedance.com/experienced/position",
    )
    jobs = await crawler.crawl_all(max_pages=5)
    print(f"共抓取 {len(jobs)} 个职位")

asyncio.run(main())
```

## 支持的公司

- 字节跳动 (jobs.bytedance.com)
- 智谱AI (zhipu-ai.jobs.feishu.cn)
- 任何使用 `xxx.jobs.feishu.cn` 的公司

## 项目结构

```
feishu-job-crawler/
├── src/                      # 源代码
│   ├── feishu_crawler.py    # 爬虫核心
│   ├── config.py            # 配置管理
│   └── ...
├── crawler.py               # CLI 入口
├── requirements.txt         # 依赖
├── README.md               # 本文档
└── LICENSE                 # MIT 许可证
```

## 免责声明

⚠️ **本工具仅供学习研究使用**

- 请遵守目标网站的 robots.txt 和服务条款
- 请合理控制爬取频率
- 请勿将爬取的数据用于商业用途
- 使用者需自行承担法律责任

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

[MIT](LICENSE)
