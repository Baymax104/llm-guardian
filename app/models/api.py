from tortoise import fields

from .base import BaseModel, TimestampMixin
from .enums import MethodType


class Api(BaseModel, TimestampMixin):
    path = fields.CharField(max_length=100, description="API路径", db_index=True)
    method = fields.CharEnumField(MethodType, description="请求方法", db_index=True)
    summary = fields.CharField(max_length=500, description="请求简介", db_index=True)
    tags = fields.CharField(max_length=100, description="API标签", db_index=True)

    class Meta:
        table = "api"
