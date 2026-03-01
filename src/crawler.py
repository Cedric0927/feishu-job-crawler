"""字节跳动招聘爬虫实现."""

import asyncio
import json
from typing import List

from playwright.async_api import async_playwright, Page

from models import JobPosition


class ByteDanceJobCrawler:
    """字节跳动招聘爬虫."""

    BASE_URL = "https://jobs.bytedance.com/experienced/position"

    def __init__(self, headless: bool = True):
        self.headless = headless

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
        await page.wait_for_selector('a[href*="/experienced/position/"]', timeout=10000)

        # 提取所有职位链接
        job_elements = await page.query_selector_all('a[href*="/experienced/position/"]')

        for element in job_elements:
            try:
                # 获取链接和文本内容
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
                        job_id = line.split("职位 ID：")[-1].strip()
                    elif line in ["北京", "上海", "深圳", "杭州", "成都", "广州", "西安"]:
                        location = line
                    elif line in ["正式", "实习"]:
                        job_type = line
                    elif " - " in line and not description:
                        category = line
                    elif line.startswith("1、") or "负责" in line:
                        description = line

                job = JobPosition(
                    title=title,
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

    async def fetch_jobs(
        self,
        page: int = 1,
        limit: int = 10,
        keywords: str = "",
        location: str = "",
    ) -> List[JobPosition]:
        """获取职位列表."""
        url = self._build_url(page, limit, keywords, location)
        print(f"正在抓取: {url}")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            page_obj = await browser.new_page()

            try:
                await page_obj.goto(url, wait_until="domcontentloaded", timeout=60000)
                # 等待页面加载
                await asyncio.sleep(3)

                jobs = await self._extract_jobs(page_obj)
                print(f"成功提取 {len(jobs)} 个职位")
                return jobs

            finally:
                await browser.close()

    async def fetch_multiple_pages(
        self,
        start_page: int = 1,
        end_page: int = 5,
        limit: int = 10,
    ) -> List[JobPosition]:
        """获取多页职位."""
        all_jobs: List[JobPosition] = []

        for page_num in range(start_page, end_page + 1):
            jobs = await self.fetch_jobs(page=page_num, limit=limit)
            all_jobs.extend(jobs)
            await asyncio.sleep(1)  # 避免请求过快

        return all_jobs


def save_jobs_to_json(jobs: List[JobPosition], filename: str) -> None:
    """保存职位数据到JSON文件."""
    data = [job.model_dump() for job in jobs]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"数据已保存到: {filename}")


async def main():
    """主函数."""
    crawler = ByteDanceJobCrawler(headless=True)

    # 获取第1页职位
    jobs = await crawler.fetch_jobs(page=1, limit=10)

    # 保存结果
    save_jobs_to_json(jobs, "jobs_page1.json")

    # 可选：获取多页
    # all_jobs = await crawler.fetch_multiple_pages(start_page=1, end_page=3)
    # save_jobs_to_json(all_jobs, "jobs_multi_pages.json")


if __name__ == "__main__":
    asyncio.run(main())
