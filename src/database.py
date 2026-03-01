"""SQLite 数据库操作模块."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from models import JobPosition


class JobDatabase:
    """职位数据库管理."""

    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_connection(self):
        """获取数据库连接."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        """初始化数据库表."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    location TEXT,
                    job_type TEXT,
                    category TEXT,
                    description TEXT,
                    url TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建索引
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_jobs_job_id ON jobs(job_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_jobs_location ON jobs(location)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_jobs_category ON jobs(category)
            """)

    def save_job(self, job: JobPosition) -> bool:
        """保存单个职位，如果已存在则更新."""
        with self._get_connection() as conn:
            try:
                conn.execute("""
                    INSERT INTO jobs
                    (job_id, title, location, job_type, category, description, url, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title,
                        location = excluded.location,
                        job_type = excluded.job_type,
                        category = excluded.category,
                        description = excluded.description,
                        url = excluded.url,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    job.job_id,
                    job.title,
                    job.location,
                    job.job_type,
                    job.category,
                    job.description,
                    job.url,
                    datetime.now().isoformat(),
                ))
                return True
            except sqlite3.Error as e:
                print(f"保存职位失败 {job.job_id}: {e}")
                return False

    def save_jobs(self, jobs: List[JobPosition]) -> tuple[int, int]:
        """批量保存职位，返回 (成功数, 失败数)."""
        success = 0
        failed = 0
        for job in jobs:
            if self.save_job(job):
                success += 1
            else:
                failed += 1
        return success, failed

    def get_job_count(self) -> int:
        """获取职位总数."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM jobs")
            return cursor.fetchone()[0]

    def get_job_by_id(self, job_id: str) -> Optional[JobPosition]:
        """根据ID获取职位."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM jobs WHERE job_id = ?",
                (job_id,)
            )
            row = cursor.fetchone()
            if row:
                return JobPosition(
                    title=row["title"],
                    location=row["location"],
                    job_type=row["job_type"],
                    category=row["category"],
                    job_id=row["job_id"],
                    description=row["description"],
                    url=row["url"],
                )
            return None

    def get_all_jobs(self, limit: Optional[int] = None) -> List[JobPosition]:
        """获取所有职位."""
        with self._get_connection() as conn:
            sql = "SELECT * FROM jobs ORDER BY created_at DESC"
            if limit:
                sql += f" LIMIT {limit}"

            cursor = conn.execute(sql)
            rows = cursor.fetchall()

            return [
                JobPosition(
                    title=row["title"],
                    location=row["location"],
                    job_type=row["job_type"],
                    category=row["category"],
                    job_id=row["job_id"],
                    description=row["description"],
                    url=row["url"],
                )
                for row in rows
            ]

    def get_stats_by_location(self) -> List[tuple[str, int]]:
        """按地点统计职位数量."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT location, COUNT(*) as count
                FROM jobs
                WHERE location != ''
                GROUP BY location
                ORDER BY count DESC
            """)
            return [(row["location"], row["count"]) for row in cursor.fetchall()]

    def get_stats_by_category(self) -> List[tuple[str, int]]:
        """按类别统计职位数量."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT category, COUNT(*) as count
                FROM jobs
                WHERE category != ''
                GROUP BY category
                ORDER BY count DESC
            """)
            return [(row["category"], row["count"]) for row in cursor.fetchall()]

    def export_to_json(self, filename: str) -> None:
        """导出所有数据到JSON文件."""
        import json

        jobs = self.get_all_jobs()
        data = [job.model_dump() for job in jobs]

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"已导出 {len(jobs)} 条记录到 {filename}")
