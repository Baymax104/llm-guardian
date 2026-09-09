from tortoise import fields

from .base import BaseModel, TimestampMixin


class ApiKey(BaseModel, TimestampMixin):
    """代理层调用密钥：唯一确定用户身份；明文仅创建时展示一次。"""

    user = fields.ForeignKeyField("models.User", related_name="api_keys", description="所属用户")
    name = fields.CharField(max_length=50, description="名称")
    key = fields.CharField(max_length=64, description="密钥明文（仅保存与鉴权使用，接口不回显）", unique=True)
    masked_key = fields.CharField(max_length=20, description="掩码展示")

    class Meta:
        table = "api_key"
