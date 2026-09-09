from tortoise import fields

from .base import BaseModel, TimestampMixin


class Proxy(BaseModel, TimestampMixin):
    """模型代理配置：调用方经代理端点以 slug 定位该配置转发上游。"""

    user = fields.ForeignKeyField("models.User", related_name="proxies", description="所属用户")
    name = fields.CharField(max_length=50, description="名称")
    slug = fields.CharField(max_length=64, description="调用标识（请求体 model 参数取值，用户内唯一）", db_index=True)
    provider = fields.CharField(max_length=32, description="模型提供商 key")
    base_url = fields.CharField(max_length=500, description="上游 Base URL")
    upstream_api_key = fields.CharField(max_length=500, description="上游 API Key（不回显）")
    upstream_model = fields.CharField(max_length=100, description="上游模型标识（转发时替换 model 参数）")
    enabled = fields.BooleanField(default=True, description="启停状态")

    class Meta:
        table = "proxy"
        unique_together = (("user", "slug"),)
