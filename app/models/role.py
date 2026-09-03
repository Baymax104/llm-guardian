from tortoise import fields

from .base import BaseModel, TimestampMixin


class Role(BaseModel, TimestampMixin):
    name = fields.CharField(max_length=20, unique=True, description="角色名称", db_index=True)
    desc = fields.CharField(max_length=500, null=True, description="角色描述")
    menu_paths = fields.JSONField(default=list, description="菜单权限路径")
    api_ids = fields.JSONField(default=list, description="API权限ID列表")

    class Meta:
        table = "role"
