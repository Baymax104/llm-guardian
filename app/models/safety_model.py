from tortoise import fields

from .base import BaseModel, TimestampMixin


class SafetyModel(BaseModel, TimestampMixin):
    """安全模型：AI 规则专用的 OpenAI 兼容审核模型配置。"""

    user = fields.ForeignKeyField("models.User", related_name="safety_models", description="所属用户")
    name = fields.CharField(max_length=50, description="名称")
    provider = fields.CharField(max_length=32, description="模型提供商 key")
    base_url = fields.CharField(max_length=500, description="Base URL")
    model = fields.CharField(max_length=100, description="模型标识")
    api_key = fields.CharField(max_length=500, description="API Key（不回显）")

    class Meta:
        table = "safety_model"
