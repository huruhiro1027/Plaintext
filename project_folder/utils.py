import re

DEFAULT_TAG = "ニュース"


def extract_json(text: str) -> str:
    """
    Geminiの出力が ```json ... ``` のように囲まれていても中身を取り出せるようにする。
    """
    text = text.strip()
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def build_fallback_tags(count: int) -> list[str]:
    """
    タグ生成に失敗した場合に使う、既定タグのリストを返す。
    """
    return [DEFAULT_TAG] * count


def normalize_tag(value) -> str:
    """
    タグを文字列化して前後の空白を除去し、空なら既定タグを返す。
    """
    text = str(value).strip()
    return text if text else DEFAULT_TAG
