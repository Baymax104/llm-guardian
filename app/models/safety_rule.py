from tortoise import fields

from .base import BaseModel, TimestampMixin
from .enums import RuleTarget, SafetyRuleType


class SafetyRule(BaseModel, TimestampMixin):
    """安全规则：基础规则（word_list/pattern/length/json）与 AI 规则（ai）。"""

    user = fields.ForeignKeyField("models.User", related_name="safety_rules", description="所属用户")
    name = fields.CharField(max_length=50, description="规则名称（用户内唯一）")
    rule_type = fields.CharEnumField(SafetyRuleType, description="规则类型", db_index=True)
    target = fields.CharEnumField(RuleTarget, description="判定对象（输入/输出）")
    enabled = fields.BooleanField(default=True, description="启停状态")
    config = fields.JSONField(description="规则参数配置（按 rule_type 判别校验）")

    class Meta:
        table = "safety_rule"
        unique_together = (("user", "name"),)
