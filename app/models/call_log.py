from tortoise import fields

from .base import BaseModel, TimestampMixin
from .enums import CallOutcome


class CallLog(BaseModel, TimestampMixin):
    """代理调用明细：网关链路埋点落库，仅记元数据不存消息体。

    proxy_name / blocked_rule_name 为名称快照，代理或规则删除后统计仍可读。
    """

    user = fields.ForeignKeyField("models.User", related_name="call_logs", on_delete=fields.CASCADE)
    proxy_id = fields.IntField(description="代理 ID（名称快照冗余，删除后保留）")
    proxy_name = fields.CharField(max_length=50, description="代理名称快照")
    api_key_id = fields.IntField(null=True, description="调用所用 API Key ID")
    stream = fields.BooleanField(default=False, description="是否流式请求")
    outcome = fields.CharEnumField(CallOutcome, max_length=20, description="调用结果")
    blocked_rule_id = fields.IntField(null=True, description="首条违规规则 ID（拦截时）")
    blocked_rule_name = fields.CharField(max_length=64, null=True, description="首条违规规则名称快照")
    duration_ms = fields.IntField(description="耗时（毫秒）")
    error_message = fields.CharField(max_length=200, null=True, description="上游错误摘要（仅 upstream_error）")

    class Meta:
        table = "call_log"
        indexes = [("user_id", "created_at")]
