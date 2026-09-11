from enum import Enum


class EnumBase(Enum):
    @classmethod
    def get_member_values(cls):
        return [item.value for item in cls._member_map_.values()]

    @classmethod
    def get_member_names(cls):
        return [name for name in cls._member_names_]


class StrEnum(str, Enum):
    """StrEnum implementation compatible with Python 3.10."""
    pass


class MethodType(StrEnum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class SafetyRuleType(StrEnum):
    """安全规则类型（值与前端 SafetyRuleType 一致）"""

    WORD_LIST = "word_list"
    PATTERN = "pattern"
    LENGTH = "length"
    JSON = "json"
    AI = "ai"


class RuleTarget(StrEnum):
    """规则判定对象：模型输入 / 模型输出"""

    INPUT = "input"
    OUTPUT = "output"


class WordMatchMode(StrEnum):
    """词表匹配模式：任一命中 / 全部命中"""

    ANY = "any"
    ALL = "all"


class ViolateOn(StrEnum):
    """违规判定方向：命中违规 / 未命中违规（白名单）"""

    HIT = "hit"
    MISS = "miss"


class PatternSource(StrEnum):
    """模式匹配来源：预定义 / 自定义正则"""

    PREDEFINED = "predefined"
    CUSTOM = "custom"


class PatternPreset(StrEnum):
    """预定义模式：邮箱 / URL / IP"""

    EMAIL = "email"
    URL = "url"
    IP = "ip"


class AiIntensity(StrEnum):
    """AI 规则判定强度：宽松 / 标准 / 严格"""

    LOOSE = "loose"
    STANDARD = "standard"
    STRICT = "strict"


class CallOutcome(StrEnum):
    """代理调用结果：成功 / 被安全规则拦截 / 上游错误"""

    SUCCESS = "success"
    BLOCKED = "blocked"
    UPSTREAM_ERROR = "upstream_error"






