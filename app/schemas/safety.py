"""安全模块（LLM Guardian 1.0）schema：代理 / API Key / 安全规则 / 安全模型。

请求形状与前端 `web/src/types/api.ts` 中预留的契约一一对应；
`config` 为按 `rule_type` 判别的结构，判别校验在 Service 层执行
（对象内无判别字段，无法使用 Pydantic discriminated union）。
"""

import jsonschema
import warnings
from jsonschema.validators import validator_for
from pydantic import BaseModel, Field, field_validator


class ProxyCreate(BaseModel):
    name: str = Field(description="名称")
    slug: str = Field(description="调用标识（用户内唯一）")
    provider: str = Field(description="模型提供商 key")
    base_url: str = Field(description="上游 Base URL")
    upstream_model: str = Field(description="上游模型标识")
    enabled: bool = Field(default=True, description="启停状态")
    upstream_api_key: str | None = Field(None, description="上游 API Key（编辑留空=保持不变）")

    def create_dict(self) -> dict:
        return self.model_dump(exclude={"upstream_api_key"}) | {"upstream_api_key": self.upstream_api_key or ""}


class ProxyUpdate(ProxyCreate):
    id: int


class ProxyStatusUpdate(BaseModel):
    proxy_id: int
    enabled: bool


class ProxyBindingsUpdate(BaseModel):
    proxy_id: int
    rule_ids: list[int] = Field(default_factory=list)


class ApiKeyCreate(BaseModel):
    name: str = Field(description="名称")


class WordListConfig(BaseModel):
    words: list[str] = Field(description="词表（每行一词）")
    match_mode: str = Field("any", description="匹配模式 any/all")
    violate_on: str = Field("hit", description="违规判定方向 hit/miss")

    @field_validator("words")
    @classmethod
    def strip_words(cls, value: list[str]) -> list[str]:
        return [word for word in (item.strip() for item in value) if word]


class PatternPredefinedConfig(BaseModel):
    source: str = Field("predefined", description="模式来源 predefined/custom")
    preset: str = Field(description="预定义模式 email/url/ip")
    violate_on: str = Field("hit")


class PatternCustomConfig(BaseModel):
    source: str = Field("custom")
    regex: str = Field(description="自定义正则表达式")
    violate_on: str = Field("hit")

    @field_validator("regex")
    @classmethod
    def validate_regex(cls, value: str) -> str:
        import re

        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"无效的正则表达式: {exc}") from exc
        return value


class LengthConfig(BaseModel):
    max_length: int = Field(gt=0, description="最大字符数")
    violate_on: str = Field("hit")


# 字段名 schema 与前端契约/spec 对齐；遮蔽 BaseModel.schema() 的 UserWarning 无实际影响（该 API 未被使用）
with warnings.catch_warnings():
    warnings.simplefilter("ignore", UserWarning)

    class JsonConfig(BaseModel):
        violate_on: str = Field("hit")
        schema: dict | None = Field(None, description="JSON Schema（缺省/空对象 = 仅格式校验）")

        @field_validator("schema")
        @classmethod
        def validate_schema(cls, value: dict | None) -> dict | None:
            # 空对象视为未配置（仅格式校验）；非空时校验 schema 自身合法性
            if not value:
                return None
            validator = validator_for(value)
            try:
                validator.check_schema(value)
            except jsonschema.SchemaError as exc:
                raise ValueError(f"无效的 JSON Schema: {exc.message}") from exc
            return value


class AiConfig(BaseModel):
    model_id: int = Field(description="绑定的安全模型 ID")
    intensity: str = Field("standard", description="判定强度 loose/standard/strict")
    prompt: str = Field(min_length=1, description="规则提示词")


class SafetyRuleCreate(BaseModel):
    name: str = Field(description="规则名称（用户内唯一）")
    rule_type: str = Field(description="规则类型 word_list/pattern/length/json/ai")
    target: str = Field(description="判定对象 input/output")
    enabled: bool = Field(default=True, description="启停状态")
    config: dict = Field(description="规则参数配置（按 rule_type 判别校验）")


class SafetyRuleUpdate(SafetyRuleCreate):
    id: int


class SafetyRuleStatusUpdate(BaseModel):
    rule_id: int
    enabled: bool


class SafetyModelCreate(BaseModel):
    name: str = Field(description="名称")
    provider: str = Field(description="模型提供商 key")
    base_url: str = Field(description="Base URL")
    model: str = Field(description="模型标识")
    api_key: str | None = Field(None, description="API Key（编辑留空=保持不变）")

    def create_dict(self) -> dict:
        return self.model_dump(exclude={"api_key"}) | {"api_key": self.api_key or ""}


class SafetyModelUpdate(SafetyModelCreate):
    id: int
