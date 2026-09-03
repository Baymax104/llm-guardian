from tortoise import fields

from .base import BaseModel, TimestampMixin


class User(BaseModel, TimestampMixin):
    username = fields.CharField(max_length=20, unique=True, description="用户名称", db_index=True)
    nickname = fields.CharField(max_length=30, null=True, description="昵称", db_index=True)
    avatar = fields.CharField(max_length=500, null=True, description="头像地址")
    email = fields.CharField(max_length=255, null=True, unique=True, description="邮箱", db_index=True)
    phone = fields.CharField(max_length=20, null=True, description="电话", db_index=True)
    password = fields.CharField(max_length=128, null=True, description="密码")
    is_active = fields.BooleanField(default=True, description="是否激活", db_index=True)
    is_superuser = fields.BooleanField(default=False, description="是否为超级管理员", db_index=True)
    last_login = fields.DatetimeField(null=True, description="最后登录时间", db_index=True)
    session_version = fields.IntField(default=0, description="会话版本", db_index=True)
    refresh_token_jti = fields.CharField(max_length=32, null=True, description="当前刷新令牌标识", db_index=True)
    roles = fields.ManyToManyField("models.Role", related_name="user_roles")

    class Meta:
        table = "user"
