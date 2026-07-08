"""Tests for app.generate_tags_with_gemini."""


def _response(text):
    class _Resp:
        def __init__(self, t):
            self.text = t

    return _Resp(text)


def test_returns_parsed_tags(app_mod, mock_model):
    titles = ["新型AIが登場", "株価が急落"]
    mock_model.generate_content.return_value = _response('["AI", "株価"]')

    tags = app_mod.generate_tags_with_gemini(titles)

    assert tags == ["AI", "株価"]
    mock_model.generate_content.assert_called_once()


def test_parses_tags_wrapped_in_code_fence(app_mod, mock_model):
    titles = ["地震発生"]
    mock_model.generate_content.return_value = _response('```json\n["地震"]\n```')

    assert app_mod.generate_tags_with_gemini(titles) == ["地震"]


def test_fallback_when_tag_count_mismatches(app_mod, mock_model):
    titles = ["a", "b", "c"]
    mock_model.generate_content.return_value = _response('["only-one"]')

    assert app_mod.generate_tags_with_gemini(titles) == ["ニュース", "ニュース", "ニュース"]


def test_fallback_when_response_is_not_a_list(app_mod, mock_model):
    titles = ["a", "b"]
    mock_model.generate_content.return_value = _response('{"not": "a list"}')

    assert app_mod.generate_tags_with_gemini(titles) == ["ニュース", "ニュース"]


def test_fallback_on_invalid_json(app_mod, mock_model):
    titles = ["a"]
    mock_model.generate_content.return_value = _response("not json at all")

    assert app_mod.generate_tags_with_gemini(titles) == ["ニュース"]


def test_fallback_when_model_raises(app_mod, mock_model):
    titles = ["a", "b"]
    mock_model.generate_content.side_effect = RuntimeError("boom")

    assert app_mod.generate_tags_with_gemini(titles) == ["ニュース", "ニュース"]


def test_non_string_tags_are_coerced_to_string(app_mod, mock_model):
    titles = ["a", "b"]
    mock_model.generate_content.return_value = _response("[1, 2]")

    assert app_mod.generate_tags_with_gemini(titles) == ["1", "2"]


def test_blank_tags_replaced_with_default(app_mod, mock_model):
    titles = ["a", "b"]
    mock_model.generate_content.return_value = _response('["", "  "]')

    assert app_mod.generate_tags_with_gemini(titles) == ["ニュース", "ニュース"]


def test_empty_titles_returns_empty_list(app_mod, mock_model):
    mock_model.generate_content.return_value = _response("[]")

    assert app_mod.generate_tags_with_gemini([]) == []
