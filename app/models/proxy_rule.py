from tortoise import fields

from .base import BaseModel


class ProxyRule(BaseModel):
    """代理-规则多对多绑定（显式中间表，便于替换/级联清理/计数）。"""

    proxy = fields.ForeignKeyField("models.Proxy", related_name="rule_bindings", description="代理")
    rule = fields.ForeignKeyField("models.SafetyRule", related_name="proxy_bindings", description="规则")

    class Meta:
        table = "proxy_rule"
        unique_together = (("proxy", "rule"),)
