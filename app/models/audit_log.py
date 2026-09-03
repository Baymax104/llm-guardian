from tortoise import fields

from .base import BaseModel, TimestampMixin


class AuditLog(BaseModel, TimestampMixin):
    user_id = fields.IntField(description="用户ID", db_index=True)
    username = fields.CharField(max_length=64, default="", description="用户名称", db_index=True)
    module = fields.CharField(max_length=64, default="", description="功能模块", db_index=True)
    summary = fields.CharField(max_length=128, default="", description="请求描述", db_index=True)
    method = fields.CharField(max_length=10, default="", description="请求方法", db_index=True)
    path = fields.CharField(max_length=255, default="", description="请求路径", db_index=True)
    status = fields.IntField(default=-1, description="状态码", db_index=True)
    response_time = fields.IntField(default=0, description="响应时间(单位ms)", db_index=True)
    request_args = fields.JSONField(null=True, description="请求参数")
    response_body = fields.JSONField(null=True, description="返回数据")
    ip_address = fields.CharField(max_length=64, default="", description="IP地址", db_index=True)
    user_agent = fields.CharField(max_length=512, default="", description="用户代理", db_index=True)
    operation_type = fields.CharField(max_length=32, default="", description="操作类型", db_index=True)
    log_level = fields.CharField(max_length=16, default="info", description="日志级别", db_index=True)
    is_deleted = fields.BooleanField(default=False, description="是否已删除", db_index=True)

    class Meta:
        table = "audit_log"
        indexes = [
            # Create compound indexes to improve query performance.
            ("created_at", "username"),
            ("created_at", "module"),
            ("created_at", "status"),
            ("created_at", "operation_type"),
            ("created_at", "log_level"),
        ]

    async def to_dict(self):
        """Convert the model to a dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "module": self.module,
            "summary": self.summary,
            "method": self.method,
            "path": self.path,
            "status": self.status,
            "response_time": self.response_time,
            "request_args": self.request_args,
            "response_body": self.response_body,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "operation_type": self.operation_type,
            "log_level": self.log_level,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
        }
