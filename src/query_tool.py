"""数据查询工具."""

import argparse
import json
from database import JobDatabase


def show_stats(db: JobDatabase) -> None:
    """显示统计信息."""
    total = db.get_job_count()
    print(f"\n数据库中共有 {total} 条职位记录\n")

    if total == 0:
        return

    print("按地点分布 (Top 10):")
    print("-" * 40)
    location_stats = db.get_stats_by_location()
    for loc, count in location_stats[:10]:
        print(f"  {loc:10s} : {count:4d}")

    print("\n按类别分布 (Top 10):")
    print("-" * 40)
    category_stats = db.get_stats_by_category()
    for cat, count in category_stats[:10]:
        print(f"  {cat:20s} : {count:4d}")


def search_jobs(db: JobDatabase, keyword: str = "", location: str = "", limit: int = 20) -> None:
    """搜索职位."""
    jobs = db.get_all_jobs(limit=limit * 2)  # 获取更多，然后筛选

    results = []
    for job in jobs:
        match = True
        if keyword and keyword.lower() not in job.title.lower():
            match = False
        if location and location != job.location:
            match = False
        if match:
            results.append(job)
        if len(results) >= limit:
            break

    print(f"\n找到 {len(results)} 条记录:\n")
    print("-" * 80)
    for job in results:
        print(f"职位: {job.title}")
        print(f"地点: {job.location}")
        print(f"类别: {job.category}")
        print(f"ID: {job.job_id}")
        print(f"链接: {job.url}")
        print("-" * 80)


def export_data(db: JobDatabase, filename: str) -> None:
    """导出数据."""
    db.export_to_json(filename)


def main():
    """主函数."""
    parser = argparse.ArgumentParser(description="字节跳动职位数据查询工具")
    parser.add_argument("--db", default="bytedance_jobs.db", help="数据库文件路径")
    parser.add_argument("--stats", action="store_true", help="显示统计信息")
    parser.add_argument("--search", help="搜索关键词")
    parser.add_argument("--location", help="地点筛选")
    parser.add_argument("--limit", type=int, default=20, help="显示数量限制")
    parser.add_argument("--export", help="导出到JSON文件")

    args = parser.parse_args()

    db = JobDatabase(args.db)

    if args.export:
        export_data(db, args.export)
    elif args.search or args.location:
        search_jobs(db, args.search or "", args.location or "", args.limit)
    else:
        show_stats(db)


if __name__ == "__main__":
    main()
