"""增强版字节跳动招聘爬虫，带反爬措施."""

import asyncio
import random
import time
from typing import List, Optional, Callable

from playwright.async_api import async_playwright, Page, Browser, Playwright, ViewportSize

from models import JobPosition
from database import JobDatabase


class AntiCrawlerConfig:
    """反爬配置."""

    # 请求间隔（秒）
    MIN_DELAY = 2.0
    MAX_DELAY = 5.0

    # 页面加载超时（毫秒）
    PAGE_TIMEOUT = 60000

    # 重试配置
    MAX_RETRIES = 3
    RETRY_DELAY = 5.0

    # User-Agent 列表
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    ]

    # 视口大小列表
    VIEWPORTS = [
        {"width": 1920, "height": 1080},
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
        {"width": 1536, "height": 864},
        {"width": 1280, "height": 720},
    ]


class ByteDanceEnhancedCrawler:
    """增强版字节跳动招聘爬虫."""

    BASE_URL = "https://jobs.bytedance.com/experienced/position"

    def __init__(
        self,
        headless: bool = True,
        db_path: str = "jobs.db",
        on_progress: Optional[Callable[[int, int, int], None]] = None,
    ):
        self.headless = headless
        self.db = JobDatabase(db_path)
        self.on_progress = on_progress
        self.config = AntiCrawlerConfig()
        self._browser: Optional[Browser] = None
        self._playwright: Optional[Playwright] = None
        self._stop_requested = False

    def _get_random_delay(self) -> float:
        """获取随机延迟时间."""
        return random.uniform(self.config.MIN_DELAY, self.config.MAX_DELAY)

    def _get_random_user_agent(self) -> str:
        """获取随机 User-Agent."""
        return random.choice(self.config.USER_AGENTS)

    def _get_random_viewport(self) -> dict:
        """获取随机视口大小."""
        return random.choice(self.config.VIEWPORTS)

    async def _init_browser(self) -> None:
        """初始化浏览器."""
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-web-security",
                    "--disable-features=IsolateOrigins,site-per-process",
                ],
            )

    async def _close_browser(self) -> None:
        """关闭浏览器."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    async def _create_page(self) -> Page:
        """创建新页面，设置反爬参数."""
        await self._init_browser()

        if self._browser is None:
            raise RuntimeError("浏览器初始化失败")

        viewport_data = self._get_random_viewport()
        viewport = {"width": viewport_data["width"], "height": viewport_data["height"]}
        context = await self._browser.new_context(
            viewport=viewport,  # type: ignore
            user_agent=self._get_random_user_agent(),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )

        # 注入脚本隐藏自动化特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            window.chrome = { runtime: {} };
        """)

        page = await context.new_page()
        page.set_default_timeout(self.config.PAGE_TIMEOUT)
        return page

    def _build_url(
        self,
        page: int = 1,
        limit: int = 10,
        keywords: str = "",
        location: str = "",
    ) -> str:
        """构建请求URL."""
        params = {
            "keywords": keywords,
            "category": "",
            "location": location,
            "project": "",
            "type": "",
            "job_hot_flag": "",
            "current": str(page),
            "limit": str(limit),
            "functionCategory": "",
            "tag": "",
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.BASE_URL}?{query}"

    async def _extract_jobs(self, page: Page) -> List[JobPosition]:
        """从页面提取职位信息."""
        jobs: List[JobPosition] = []

        # 等待职位列表加载
        try:
            await page.wait_for_selector(
                'a[href*="/experienced/position/"]',
                timeout=10000,
                state="visible",
            )
        except Exception:
            print("等待职位列表超时，可能没有职位数据")
            return jobs

        # 提取所有职位链接
        job_elements = await page.query_selector_all('a[href*="/experienced/position/"]')

        for element in job_elements:
            if self._stop_requested:
                break

            try:
                href = await element.get_attribute("href")
                text = await element.inner_text()

                if not href or "职位 ID" not in text:
                    continue

                lines = [line.strip() for line in text.split("\n") if line.strip()]
                if len(lines) < 2:
                    continue

                title = lines[0]

                # 解析元信息
                location = ""
                job_type = "正式"
                category = ""
                job_id = ""
                description = ""

                for line in lines[1:]:
                    if "职位 ID" in line:
                        job_id = line.split("职位 ID：")[-1].strip()[:20]
                    elif line in ["北京", "上海", "深圳", "杭州", "成都", "广州", "西安", "武汉", "南京"]:
                        location = line
                    elif line in ["正式", "实习"]:
                        job_type = line
                    elif " - " in line and not category:
                        category = line
                    elif (line.startswith("1、") or "负责" in line or "承担" in line) and len(line) > 10:
                        description = line[:500]  # 限制长度

                if job_id:  # 确保有 job_id
                    job = JobPosition(
                        title=title[:200],
                        location=location,
                        job_type=job_type,
                        category=category,
                        job_id=job_id,
                        description=description,
                        url=f"https://jobs.bytedance.com{href}",
                    )
                    jobs.append(job)

            except Exception as e:
                print(f"解析职位出错: {e}")
                continue

        return jobs

    async def fetch_page_with_retry(
        self,
        page_num: int,
        limit: int = 10,
        keywords: str = "",
        location: str = "",
    ) -> List[JobPosition]:
        """带重试机制的页面抓取."""
        url = self._build_url(page_num, limit, keywords, location)

        for attempt in range(self.config.MAX_RETRIES):
            if self._stop_requested:
                return []

            try:
                print(f"正在抓取第 {page_num} 页 (尝试 {attempt + 1}/{self.config.MAX_RETRIES})...")

                page = await self._create_page()

                try:
                    # 随机延迟
                    delay = self._get_random_delay()
                    print(f"等待 {delay:.1f} 秒...")
                    await asyncio.sleep(delay)

                    # 访问页面
                    response = await page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=self.config.PAGE_TIMEOUT,
                    )

                    if response and response.status != 200:
                        print(f"页面返回状态码: {response.status}")
                        if response.status in [429, 503]:
                            # 被限流，等待更长时间
                            wait_time = self.config.RETRY_DELAY * (attempt + 1)
                            print(f"可能被限流，等待 {wait_time} 秒后重试...")
                            await asyncio.sleep(wait_time)
                            continue

                    # 等待页面加载完成
                    await asyncio.sleep(2)

                    # 提取数据
                    jobs = await self._extract_jobs(page)
                    print(f"第 {page_num} 页成功提取 {len(jobs)} 个职位")
                    return jobs

                finally:
                    await page.context.close()

            except Exception as e:
                print(f"第 {page_num} 页抓取失败: {e}")
                if attempt < self.config.MAX_RETRIES - 1:
                    wait_time = self.config.RETRY_DELAY * (attempt + 1)
                    print(f"{wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"第 {page_num} 页重试次数用尽，跳过")
                    return []

        return []

    async def crawl_all_jobs(
        self,
        start_page: int = 1,
        max_pages: Optional[int] = None,
        limit: int = 10,
        keywords: str = "",
        location: str = "",
        save_interval: int = 5,
    ) -> int:
        """
        爬取所有职位.

        Args:
            start_page: 起始页码
            max_pages: 最大页数（None 表示不限制）
            limit: 每页数量
            keywords: 搜索关键词
            location: 地点筛选
            save_interval: 每爬取多少页保存一次

        Returns:
            爬取的职位总数
        """
        print("=" * 60)
        print("开始爬取字节跳动职位数据")
        print("=" * 60)

        total_jobs = 0
        page_num = start_page
        empty_count = 0  # 连续空页计数
        max_empty = 3    # 连续空页停止

        try:
            while True:
                if self._stop_requested:
                    print("\n收到停止信号，正在保存数据...")
                    break

                if max_pages and page_num > max_pages:
                    print(f"\n已达到最大页数限制 ({max_pages})")
                    break

                # 抓取一页
                jobs = await self.fetch_page_with_retry(
                    page_num=page_num,
                    limit=limit,
                    keywords=keywords,
                    location=location,
                )

                if not jobs:
                    empty_count += 1
                    if empty_count >= max_empty:
                        print(f"\n连续 {max_empty} 页无数据，认为已到达末尾")
                        break
                else:
                    empty_count = 0
                    # 保存到数据库
                    success, failed = self.db.save_jobs(jobs)
                    total_jobs += success
                    print(f"本页保存成功: {success}, 失败: {failed}")

                # 进度回调
                if self.on_progress:
                    self.on_progress(page_num, len(jobs), total_jobs)

                # 显示统计
                if page_num % save_interval == 0:
                    db_count = self.db.get_job_count()
                    print(f"\n[进度] 已爬取 {page_num} 页，数据库共 {db_count} 条记录\n")

                page_num += 1

        except KeyboardInterrupt:
            print("\n用户中断，正在保存数据...")

        finally:
            await self._close_browser()

        # 最终统计
        print("\n" + "=" * 60)
        print("爬取完成!")
        print(f"总爬取页数: {page_num - 1}")
        print(f"数据库总记录: {self.db.get_job_count()}")
        print("=" * 60)

        return total_jobs

    def stop(self) -> None:
        """请求停止爬虫."""
        self._stop_requested = True
        print("\n已发送停止信号，将在当前页面完成后停止...")

    def get_statistics(self) -> None:
        """显示统计数据."""
        print("\n" + "=" * 60)
        print("数据统计")
        print("=" * 60)

        total = self.db.get_job_count()
        print(f"\n职位总数: {total}")

        # 按地点统计
        print("\n按地点分布:")
        location_stats = self.db.get_stats_by_location()
        for loc, count in location_stats[:10]:
            print(f"  {loc}: {count}")

        # 按类别统计
        print("\n按类别分布:")
        category_stats = self.db.get_stats_by_category()
        for cat, count in category_stats[:10]:
            print(f"  {cat}: {count}")


async def main():
    """主函数 - 全量爬取."""

    def on_progress(page: int, page_jobs: int, total: int):
        """进度回调."""
        if page % 10 == 0:
            print(f"[回调] 第 {page} 页完成，本页 {page_jobs} 条，累计 {total} 条")

    crawler = ByteDanceEnhancedCrawler(
        headless=True,
        db_path="bytedance_jobs.db",
        on_progress=on_progress,
    )

    try:
        # 爬取所有职位（max_pages=None 表示不限制页数）
        await crawler.crawl_all_jobs(
            start_page=1,
            max_pages=None,  # 设置为具体数字可限制页数，如 100
            limit=10,
            save_interval=5,
        )

        # 显示统计
        crawler.get_statistics()

        # 导出到 JSON
        crawler.db.export_to_json("all_jobs.json")

    except Exception as e:
        print(f"爬取过程中出错: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
