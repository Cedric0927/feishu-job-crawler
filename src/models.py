"""数据模型定义."""

from pydantic import BaseModel, Field


class JobPosition(BaseModel):
    """职位信息模型."""

    title: str = Field(description="职位标题")
    location: str = Field(description="工作地点")
    job_type: str = Field(default="正式", description="工作类型")
    category: str = Field(description="职位类别")
    job_id: str = Field(description="职位ID")
    description: str = Field(default="", description="职位描述")
    url: str = Field(description="详情链接")
