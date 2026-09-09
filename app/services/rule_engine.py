"""基础规则引擎：纯程序化评估（不依赖 DB 与网络），语义为「命中」判定。

违规 = 命中判定结果 + violate_on 方向：
- ``violate_on == "hit"``  → 命中即违规（默认）
- ``violate_on == "miss"`` → 未命中即违规（白名单场景）
"""

from __future__ import annotations

import json
import re

import ahocorasick

from app.models.enums import PatternPreset

# 预定义模式（search 语义：文本包含即命中）
PREDEFINED_PATTERNS: dict[str, str] = {
    PatternPreset.EMAIL.value: r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    PatternPreset.URL.value: r"https?://\S+",
    PatternPreset.IP.value: r"(?<!\d)((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?!\d)",
}


def _match_word_list(config: dict, text: str) -> bool:
    words = [word for word in (config.get("words") or []) if word]
    if not words:
        return False

    automaton = ahocorasick.Automaton()
    for word in words:
        automaton.add_word(word, word)
    automaton.make_automaton()

    # iter 产出全部命中（含重叠），value 即词项本身
    found = {value for _, value in automaton.iter(text)}
    if config.get("match_mode") == "all":
        return set(words).issubset(found)
    return bool(found)


def _match_pattern(config: dict, text: str) -> bool:
    if config.get("source") == "custom":
        regex = config.get("regex") or ""
        if not regex:
            return False
        # 规则保存时已校验正则有效性；执行期异常按未命中处理，不阻塞链路
        try:
            return re.search(regex, text) is not None
        except re.error:
            return False

    preset = config.get("preset") or ""
    pattern = PREDEFINED_PATTERNS.get(preset)
    if not pattern:
        return False
    return re.search(pattern, text) is not None


def _match_length(config: dict, text: str) -> bool:
    max_length = config.get("max_length")
    if not isinstance(max_length, int) or max_length <= 0:
        return False
    return len(text) > max_length


def _match_json(config: dict, text: str) -> bool:
    try:
        json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return True
    return False


_BASIC_MATCHERS = {
    "word_list": _match_word_list,
    "pattern": _match_pattern,
    "length": _match_length,
    "json": _match_json,
}


def evaluate_basic_rule(rule_type: str, config: dict, text: str) -> bool:
    """评估一条基础规则是否违规。

    Args:
        rule_type: 规则类型（word_list/pattern/length/json）
        config: 规则参数配置
        text: 判定文本

    Returns:
        bool: 是否违规
    """
    matcher = _BASIC_MATCHERS.get(rule_type)
    if matcher is None:
        return False

    hit = matcher(config, text)
    return (not hit) if config.get("violate_on") == "miss" else hit
