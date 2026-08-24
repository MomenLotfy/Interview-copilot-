import pytest

from app.services.json_utils import JSONParseError, extract_json_object


class TestExtractJsonObject:
    def test_clean_json(self):
        raw = '{"answer": "hello", "key_points": ["a", "b"]}'
        result = extract_json_object(raw)
        assert result == {"answer": "hello", "key_points": ["a", "b"]}

    def test_json_wrapped_in_markdown_fence(self):
        raw = '```json\n{"answer": "hello"}\n```'
        result = extract_json_object(raw)
        assert result == {"answer": "hello"}

    def test_json_wrapped_in_plain_fence(self):
        raw = '```\n{"answer": "hello"}\n```'
        result = extract_json_object(raw)
        assert result == {"answer": "hello"}

    def test_json_with_surrounding_prose(self):
        raw = 'Sure, here is the JSON:\n{"answer": "hello"}\nLet me know if you need more.'
        result = extract_json_object(raw)
        assert result == {"answer": "hello"}

    def test_invalid_json_raises(self):
        with pytest.raises(JSONParseError):
            extract_json_object("this is not json at all")

    def test_json_array_instead_of_object_raises(self):
        with pytest.raises(JSONParseError):
            extract_json_object('["a", "b", "c"]')

    def test_empty_string_raises(self):
        with pytest.raises(JSONParseError):
            extract_json_object("")

    def test_malformed_json_raises(self):
        with pytest.raises(JSONParseError):
            extract_json_object('{"answer": "hello",}')
