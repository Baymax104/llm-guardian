from tortoise import fields

from .base import BaseModel, TimestampMixin


class RateLimitBucket(BaseModel, TimestampMixin):
    bucket_key = fields.CharField(max_length=255, unique=True, description="限流桶键", db_index=True)
    count = fields.IntField(default=0, description="窗口内请求次数")
    expires_at = fields.BigIntField(description="过期时间戳", db_index=True)

    class Meta:
        table = "rate_limit_bucket"
