import unittest

from app.services.rule_engine import evaluate_basic_rule


class RuleEngineWordListTestCase(unittest.TestCase):
    def test_any_mode_hit(self) -> None:
        config = {"words": ["机密", "内部"], "match_mode": "any", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("word_list", config, "这是机密资料"))
        self.assertFalse(evaluate_basic_rule("word_list", config, "普通内容"))

    def test_all_mode_requires_every_word(self) -> None:
        config = {"words": ["机密", "内部"], "match_mode": "all", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("word_list", config, "内部机密文件"))
        self.assertFalse(evaluate_basic_rule("word_list", config, "只有机密一词"))

    def test_empty_words_never_hits(self) -> None:
        config = {"words": [], "match_mode": "any", "violate_on": "hit"}
        self.assertFalse(evaluate_basic_rule("word_list", config, "任意内容"))

    def test_miss_direction_whitelist(self) -> None:
        config = {"words": ["允许"], "match_mode": "any", "violate_on": "miss"}
        self.assertTrue(evaluate_basic_rule("word_list", config, "不包含白名单词"))
        self.assertFalse(evaluate_basic_rule("word_list", config, "包含允许"))


class RuleEnginePatternTestCase(unittest.TestCase):
    def test_predefined_email(self) -> None:
        config = {"source": "predefined", "preset": "email", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("pattern", config, "联系 a@b.com 谢谢"))
        self.assertFalse(evaluate_basic_rule("pattern", config, "没有邮箱"))

    def test_predefined_url(self) -> None:
        config = {"source": "predefined", "preset": "url", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("pattern", config, "访问 https://x.com"))
        self.assertFalse(evaluate_basic_rule("pattern", config, "ftp 不算"))

    def test_predefined_ip(self) -> None:
        config = {"source": "predefined", "preset": "ip", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("pattern", config, "服务器 192.168.1.10"))
        self.assertFalse(evaluate_basic_rule("pattern", config, "999.999.999.999 不是 IP"))

    def test_custom_regex_search_semantics(self) -> None:
        config = {"source": "custom", "regex": r"卡号\d{16}", "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("pattern", config, "前缀 卡号1234567812345678 后缀"))
        self.assertFalse(evaluate_basic_rule("pattern", config, "卡号123"))

    def test_unknown_preset_no_hit(self) -> None:
        config = {"source": "predefined", "preset": "unknown", "violate_on": "hit"}
        self.assertFalse(evaluate_basic_rule("pattern", config, "任意"))


class RuleEngineLengthJsonTestCase(unittest.TestCase):
    def test_length_by_characters(self) -> None:
        config = {"max_length": 5, "violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("length", config, "123456"))
        self.assertFalse(evaluate_basic_rule("length", config, "12345"))

    def test_json_valid_and_invalid(self) -> None:
        config = {"violate_on": "hit"}
        self.assertTrue(evaluate_basic_rule("json", config, "not-json"))
        self.assertFalse(evaluate_basic_rule("json", config, '{"a": 1}'))

    def test_json_schema_pass(self) -> None:
        config = {"violate_on": "hit", "schema": {"type": "object", "properties": {"a": {"type": "number"}}, "required": ["a"]}}
        self.assertFalse(evaluate_basic_rule("json", config, '{"a": 1}'))

    def test_json_schema_fail_missing_required(self) -> None:
        config = {"violate_on": "hit", "schema": {"type": "object", "required": ["a"]}}
        self.assertTrue(evaluate_basic_rule("json", config, '{"b": 1}'))

    def test_json_schema_fail_type_mismatch(self) -> None:
        config = {"violate_on": "hit", "schema": {"type": "object", "properties": {"a": {"type": "string"}}}}
        self.assertTrue(evaluate_basic_rule("json", config, '{"a": 1}'))

    def test_json_schema_invalid_json_still_hits(self) -> None:
        config = {"violate_on": "hit", "schema": {"type": "object"}}
        self.assertTrue(evaluate_basic_rule("json", config, "not-json"))

    def test_json_schema_nested_required(self) -> None:
        config = {
            "violate_on": "hit",
            "schema": {
                "type": "object",
                "properties": {"user": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
                "required": ["user"],
            },
        }
        self.assertTrue(evaluate_basic_rule("json", config, '{"user": {"age": 1}}'))
        self.assertFalse(evaluate_basic_rule("json", config, '{"user": {"name": "a"}}'))

    def test_json_schema_empty_dict_means_format_only(self) -> None:
        config = {"violate_on": "hit", "schema": {}}
        self.assertFalse(evaluate_basic_rule("json", config, '{"a": 1}'))
        self.assertTrue(evaluate_basic_rule("json", config, "bad"))

    def test_json_schema_unknown_dollar_schema_fails_open(self) -> None:
        config = {"violate_on": "hit", "schema": {"$schema": "https://example.com/unknown", "type": "object", "required": ["a"]}}
        # 未知 $schema 声明按未命中处理（fail-open）
        self.assertFalse(evaluate_basic_rule("json", config, '{"b": 1}'))

    def test_json_schema_http_dollar_schema_normalized(self) -> None:
        # 编辑器产出的 $schema 为 http URI（注册表仅收录 https），应规范化后正常校验
        config = {
            "violate_on": "hit",
            "schema": {"$schema": "http://json-schema.org/draft/2020-12/schema", "type": "object", "required": ["a"]},
        }
        self.assertTrue(evaluate_basic_rule("json", config, '{"b": 1}'))
        self.assertFalse(evaluate_basic_rule("json", config, '{"a": 1}'))

    def test_unknown_rule_type_no_violation(self) -> None:
        self.assertFalse(evaluate_basic_rule("unknown", {}, "text"))


if __name__ == "__main__":
    unittest.main()
