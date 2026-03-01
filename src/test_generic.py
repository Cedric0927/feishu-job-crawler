"""测试现有爬虫代码的通用性 - 智谱 AI 招聘页."""

import asyncio
import random
from typing import List, Optional

from playwright.async_api import async_playwright, Page


class GenericJobCrawler:
    """通用招聘爬虫（基于字节跳动代码改造）."""

    def __init__(self, base_url: str, headless: bool = True):
        self.base_url = base_url
        self.headless = headless
        self._browser = None
        self._playwright = None

    async def _init_browser(self) -> None:
        """初始化浏览器."""
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled"],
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
        """创建新页面."""
        await self._init_browser()
        context = await self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            locale="zh-CN",
        )
        page = await context.new_page()
        page.set_default_timeout(30000)
        return page

    async def crawl(self) -> List[dict]:
        """爬取职位."""
        print(f"正在测试爬取: {self.base_url}")

        page = await self._create_page()
        jobs = []

        try:
            # 访问页面
            await page.goto(self.base_url, wait_until="domcontentloaded")
            await asyncio.sleep(3)

            # 尝试多种常见的职位列表选择器
            selectors = [
                # 通用链接选择器
                'a[href*="job"]',
                'a[href*="position"]',
                'a[href*="detail"]',
                # 包含职位相关的
                '[class*="job"]',
                '[class*="position"]',
                '[class*="list"]',
                # 飞书招聘常见选择器
                '.job-item',
                '.position-item',
                '[data-job-id]',
            ]

            found = False
            for selector in selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    if elements:
                        print(f"找到 {len(elements)} 个元素，选择器: {selector}")
                        found = True

                        # 尝试提取文本
                        for i, el in enumerate(elements[:10]):
                            try:
                                text = await el.inner_text()
                                href = await el.get_attribute('href')
                                if text and len(text.strip()) > 5:
                                    jobs.append({
                                        'text': text.strip()[:200],
                                        'href': href,
                                        'selector': selector,
                                    })
                            except:
                                pass
                        break
                except:
                    continue

            if not found:
                print("未找到职位列表元素，页面结构可能完全不同")
                # 获取页面标题和部分内容用于分析
                title = await page.title()
                print(f"页面标题: {title}")

                # 获取所有链接
                all_links = await page.query_selector_all('a')
                print(f"页面共有 {len(all_links)} 个链接")

                # 输出前几个链接的文本
                for i, link in enumerate(all_links[:5]):
                    try:
                        text = await link.inner_text()
                        href = await link.get_attribute('href')
                        if text and len(text.strip()) > 2:
                            print(f"  链接 {i+1}: {text.strip()[:50]} -> {href}")
                    except:
                        pass

        finally:
            await page.context.close()
            await self._close_browser()

        return jobs


async def main():
    """测试智谱 AI 招聘页."""

    # 测试字节跳动（对照组）
    print("=" * 60)
    print("测试 1: 字节跳动招聘页（已验证有效）")
    print("=" * 60)
    crawler1 = GenericJobCrawler("https://jobs.bytedance.com/experienced/position")
    jobs1 = await crawler1.crawl()
    print(f"提取到 {len(jobs1)} 条数据")

    await asyncio.sleep(2)

    # 测试智谱 AI
    print("\n" + "=" * 60)
    print("测试 2: 智谱 AI 招聘页")
    print("=" * 60)
    crawler2 = GenericJobCrawler("https://zhipu-ai.jobs.feishu.cn/index/")
    jobs2 = await crawler2.crawl()
    print(f"提取到 {len(jobs2)} 条数据")

    if jobs2:
        print("\n提取到的职位示例:")
        for job in jobs2[:5]:
            print(f"  - {job['text'][:80]}...")
            print(f"    链接: {job['href']}")


if __name__ == "__main__":
    asyncio.run(main())
