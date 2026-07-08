"""Tests for app.extract_json."""


def test_plain_json_is_returned_unchanged(app_mod):
    assert app_mod.extract_json('["AI", "宇宙"]') == '["AI", "宇宙"]'


def test_strips_leading_and_trailing_whitespace(app_mod):
    assert app_mod.extract_json('   ["AI"]   ') == '["AI"]'


def test_removes_json_code_fences(app_mod):
    raw = '```json\n["AI", "株価"]\n```'
    assert app_mod.extract_json(raw) == '["AI", "株価"]'


def test_removes_trailing_fence_without_language(app_mod):
    raw = '```json\n["AI"]```'
    assert app_mod.extract_json(raw) == '["AI"]'


def test_leaves_non_json_fence_language_prefix(app_mod):
    # Only a leading ```json prefix is stripped; a bare ``` fence is not.
    raw = '```\n["AI"]\n```'
    assert app_mod.extract_json(raw) == '```\n["AI"]'


def test_handles_surrounding_whitespace_around_fences(app_mod):
    raw = '  ```json  \n ["AI", "地震"] \n ```  '
    assert app_mod.extract_json(raw) == '["AI", "地震"]'
