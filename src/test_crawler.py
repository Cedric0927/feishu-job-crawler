"""爬虫测试."""

import asyncio
import sys
from pathlib import Path
from typing import Any

from crawler import ByteDanceJobCrawler, save_jobs_to_json

# 设置编码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


async def test_single_page():
    """测试单页抓取."""
    print("=" * 50)
    print("测试单页抓取")
    print("=" * 50)

    crawler = ByteDanceJobCrawler(headless=True)
    jobs = await crawler.fetch_jobs(page=1, limit=10)

    assert len(jobs) > 0, "未获取到任何职位"
    print(f"[OK] 成功获取 {len(jobs)} 个职位")

    # 验证数据结构
    job = jobs[0]
    assert job.title, "职位标题不能为空"
    assert job.job_id, "职位ID不能为空"
    assert job.url, "URL不能为空"
    print("[OK] 数据验证通过")

    # 保存测试数据
    save_jobs_to_json(jobs, "test_output.json")

    return jobs


async def test_multiple_pages():
    """测试多页抓取."""
    print("\n" + "=" * 50)
    print("测试多页抓取")
    print("=" * 50)

    crawler = ByteDanceJobCrawler(headless=True)
    jobs = await crawler.fetch_multiple_pages(start_page=1, end_page=2, limit=10)

    assert len(jobs) > 0, "未获取到任何职位"
    print(f"[OK] 成功获取 {len(jobs)} 个职位（2页）")

    return jobs


async def main():
    """运行所有测试."""
    try:
        await test_single_page()
        # await test_multiple_pages()
        print("\n" + "=" * 50)
        print("所有测试通过!")
        print("=" * 50)
    except Exception as e:
        print(f"\n[FAIL] 测试失败: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
