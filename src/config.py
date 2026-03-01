"""配置管理模块."""

import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class CrawlerConfig:
    """爬虫配置."""

    # 目标网站配置
    company_name: str = "Example Company"
    base_url: str = "https://example.jobs.feishu.cn"

    # 浏览器配置
    headless: bool = True
    browser_type: str = "chromium"  # chromium, firefox, webkit

    # 反爬配置
    min_delay: float = 2.0
    max_delay: float = 5.0
    page_timeout: int = 30000
    max_retries: int = 3

    # 爬取配置
    max_pages: int = 10
    jobs_per_page: int = 10
    save_interval: int = 5

    # 数据库配置
    db_path: str = "jobs.db"

    # 输出配置
    output_dir: str = "./output"
    export_format: str = "json"  # json, csv, both

    @classmethod
    def from_env(cls) -> "CrawlerConfig":
        """从环境变量加载配置."""
        return cls(
            company_name=os.getenv("CRAWLER_COMPANY", cls.company_name),
            base_url=os.getenv("CRAWLER_URL", cls.base_url),
            headless=os.getenv("CRAWLER_HEADLESS", "true").lower() == "true",
            min_delay=float(os.getenv("CRAWLER_MIN_DELAY", cls.min_delay)),
            max_delay=float(os.getenv("CRAWLER_MAX_DELAY", cls.max_delay)),
            max_pages=int(os.getenv("CRAWLER_MAX_PAGES", cls.max_pages)),
            db_path=os.getenv("CRAWLER_DB_PATH", cls.db_path),
            output_dir=os.getenv("CRAWLER_OUTPUT_DIR", cls.output_dir),
        )


# 预配置的公司列表
PRESET_COMPANIES = {
    "bytedance": {
        "name": "字节跳动",
        "url": "https://jobs.bytedance.com/experienced/position",
    },
    "zhipu": {
        "name": "智谱AI",
        "url": "https://zhipu-ai.jobs.feishu.cn/index/",
    },
}


def get_preset_config(company_key: str) -> Optional[CrawlerConfig]:
    """获取预设公司配置."""
    if company_key in PRESET_COMPANIES:
        preset = PRESET_COMPANIES[company_key]
        return CrawlerConfig(
            company_name=preset["name"],
            base_url=preset["url"],
        )
    return None
