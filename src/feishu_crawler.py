"""通用飞书招聘爬虫 - 支持任意使用飞书招聘系统的公司."""

import asyncio
import random
import re
from typing import List, Optional, Callable
from dataclasses import dataclass
from urllib.parse import urljoin

from playwright.async_api import async_playwright, Page, Browser


@dataclass
class JobPosition:
    """职位数据类."""
    title: str
    location: str
    job_type: str
    category: str
    job_id: str
    description: str
    url: str
    company: str = ""


class FeishuJobCrawler:
    """
    通用飞书招聘爬虫.

    支持所有使用飞书招聘系统的公司，包括：
    - 字节跳动 (jobs.bytedance.com)
    - 智谱 AI (zhipu-ai.jobs.feishu.cn)
    - 其他使用飞书招聘的公司
    """

    def __init__(
        self,
        company_name: str,
        base_url: str,
        headless: bool = True,
        delay_range: tuple = (2.0, 5.0),
    ):
        self.company_name = company_name
        self.base_url = base_url.rstrip('/')
        self.headless = headless
        self.delay_range = delay_range
        self._browser: Optional[Browser] = None
        self._playwright = None

    def _get_random_delay(self) -> float:
        """获取随机延迟."""
        return random.uniform(self.delay_range[0], self.delay_range[1])

    async def _init_browser(self) -> None:
        """初始化浏览器."""
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-web-security",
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
        """创建页面."""
        await self._init_browser()

        context = await self._browser.new_context(
            viewport=random.choice([
                {"width": 1920, "height": 1080},
                {"width": 1366, "height": 768},
                {"width": 1440, "height": 900},
            ]),
            user_agent=random.choice([
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ]),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )

        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
            window.chrome = { runtime: {} };
        """)

        page = await context.new_page()
        page.set_default_timeout(30000)
        return page

    def _detect_page_type(self, url: str) -> str:
        """检测页面类型."""
        if 'bytedance' in url:
            return 'bytedance'
        elif 'feishu' in url:
            return 'feishu'
        return 'generic'

    async def _wait_for_content(self, page: Page) -> None:
        """等待页面内容加载."""
        page_type = self._detect_page_type(self.base_url)

        # 等待职位列表出现
        selectors = [
            'a[href*="/position/"]',
            'a[href*="/job/"]',
            '[class*="job-item"]',
            '[class*="position"]',
        ]

        for selector in selectors:
            try:
                await page.wait_for_selector(selector, timeout=5000)
                return
            except:
                continue

        # 如果没找到，等待网络空闲
        await page.wait_for_load_state('networkidle')
        await asyncio.sleep(2)

    async def _extract_jobs(self, page: Page) -> List[JobPosition]:
        """提取职位信息."""
        jobs: List[JobPosition] = []

        # 尝试多种选择器
        selectors = [
            'a[href*="/position/"]',
            'a[href*="/job/"]',
            '[class*="job-list"] a',
            '[class*="position-list"] a',
        ]

        elements = []
        for selector in selectors:
            elements = await page.query_selector_all(selector)
            if elements:
                break

        for element in elements:
            try:
                href = await element.get_attribute("href")
                text = await element.inner_text()

                if not text or len(text.strip()) < 5:
                    continue

                # 解析文本
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                if len(lines) < 1:
                    continue

                title = lines[0]

                # 尝试提取各种信息
                location = ""
                job_type = "正式"
                category = ""
                job_id = ""
                description = ""

                # 从链接提取 job_id
                if href:
                    job_id_match = re.search(r'/position/(\d+)', href)
                    if job_id_match:
                        job_id = job_id_match.group(1)

                # 从文本提取信息
                for line in lines[1:]:
                    # 常见地点
                    if any(city in line for city in ['北京', '上海', '深圳', '杭州', '广州', '成都']):
                        location = line.strip()
                    # 职位类型
                    elif '全职' in line or '正式' in line:
                        job_type = line.strip()
                    elif '实习' in line:
                        job_type = '实习'
                    # 描述
                    elif len(line) > 20:
                        description = line[:300]

                # 构建完整 URL
                if href:
                    if href.startswith('http'):
                        full_url = href
                    else:
                        full_url = urljoin(self.base_url, href)
                else:
                    full_url = self.base_url

                job = JobPosition(
                    title=title[:200],
                    location=location,
                    job_type=job_type,
                    category=category,
                    job_id=job_id,
                    description=description,
                    url=full_url,
                    company=self.company_name,
                )
                jobs.append(job)

            except Exception as e:
                continue

        return jobs

    async def crawl_page(self, page_num: int = 1, limit: int = 10) -> List[JobPosition]:
        """爬取单页."""
        # 构建URL（支持分页）
        if '?' in self.base_url:
            url = f"{self.base_url}&current={page_num}&limit={limit}"
        else:
            url = f"{self.base_url}?current={page_num}&limit={limit}"

        print(f"[{self.company_name}] 正在爬取第 {page_num} 页...")

        delay = self._get_random_delay()
        print(f"等待 {delay:.1f} 秒...")
        await asyncio.sleep(delay)

        page = await self._create_page()
        jobs = []

        try:
            await page.goto(url, wait_until="domcontentloaded")
            await self._wait_for_content(page)

            jobs = await self._extract_jobs(page)
            print(f"[{self.company_name}] 第 {page_num} 页提取到 {len(jobs)} 个职位")

        except Exception as e:
            print(f"[{self.company_name}] 爬取失败: {e}")

        finally:
            await page.context.close()

        return jobs

    async def crawl_all(self, max_pages: int = 5) -> List[JobPosition]:
        """爬取多页."""
        all_jobs: List[JobPosition] = []

        print(f"\n{'='*60}")
        print(f"开始爬取 {self.company_name} 的招聘信息")
        print(f"{'='*60}\n")

        for page_num in range(1, max_pages + 1):
            jobs = await self.crawl_page(page_num)

            if not jobs:
                print(f"[{self.company_name}] 第 {page_num} 页无数据，停止爬取")
                break

            all_jobs.extend(jobs)
            print(f"[{self.company_name}] 累计: {len(all_jobs)} 个职位\n")

        await self._close_browser()

        print(f"{'='*60}")
        print(f"{self.company_name} 爬取完成")
        print(f"总计: {len(all_jobs)} 个职位")
        print(f"{'='*60}\n")

        return all_jobs


async def main():
    """测试多个公司."""

    # 定义要爬取的公司列表
    companies = [
        {
            'name': '字节跳动',
            'url': 'https://jobs.bytedance.com/experienced/position',
        },
        {
            'name': '智谱 AI',
            'url': 'https://zhipu-ai.jobs.feishu.cn/index/',
        },
    ]

    all_results = {}

    for company in companies:
        crawler = FeishuJobCrawler(
            company_name=company['name'],
            base_url=company['url'],
            headless=True,
        )

        jobs = await crawler.crawl_all(max_pages=2)  # 每家公司爬2页测试
        all_results[company['name']] = jobs

        # 保存到 JSON
        import json
        filename = f"{company['name'].replace(' ', '_')}_jobs.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump([job.__dict__ for job in jobs], f, ensure_ascii=False, indent=2)
        print(f"已保存到: {filename}\n")

    # 汇总统计
    print("\n" + "="*60)
    print("汇总统计")
    print("="*60)
    for name, jobs in all_results.items():
        print(f"{name}: {len(jobs)} 个职位")


if __name__ == "__main__":
    asyncio.run(main())
