"""使用示例."""

import asyncio
from crawler import ByteDanceJobCrawler, save_jobs_to_json


async def demo():
    """演示如何使用爬虫."""
    crawler = ByteDanceJobCrawler(headless=True)

    print("示例1: 抓取第1页职位")
    print("-" * 50)
    jobs = await crawler.fetch_jobs(page=1, limit=10)
    for job in jobs[:3]:
        print(f"职位: {job.title}")
        print(f"ID: {job.job_id}")
        print(f"链接: {job.url}")
        print()

    print("\n示例2: 保存到JSON文件")
    print("-" * 50)
    save_jobs_to_json(jobs, "demo_output.json")

    print("\n示例3: 抓取多页（第1-2页）")
    print("-" * 50)
    all_jobs = await crawler.fetch_multiple_pages(
        start_page=1,
        end_page=2,
        limit=10
    )
    print(f"共抓取 {len(all_jobs)} 个职位")
    save_jobs_to_json(all_jobs, "multi_page_output.json")


if __name__ == "__main__":
    asyncio.run(demo())
