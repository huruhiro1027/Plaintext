import os
import json
import re
import logging
from flask import Flask, render_template, request, jsonify
import feedparser
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise ValueError("API Keyが見つかりません。.envファイルにGOOGLE_API_KEYを設定してください。")

genai.configure(api_key=api_key)
model = genai.GenerativeModel('gemini-2.0')

RSS_FEEDS = {
    "it": "https://news.yahoo.co.jp/rss/topics/it.xml",
    "science": "https://news.yahoo.co.jp/rss/topics/science.xml",
    "economy": "https://news.yahoo.co.jp/rss/topics/business.xml",
    "sports": "https://news.yahoo.co.jp/rss/topics/sports.xml"
}


class TagGenerationError(Exception):
    """Geminiによるタグ生成に失敗したことを表す例外"""


def extract_json(text: str) -> str:
    """
    Geminiの出力が ```json ... ``` みたいになっても取り出せるようにする
    """
    # コードブロック除去
    text = re.sub(r"^```json\s*", "", text.strip())
    text = re.sub(r"\s*```$", "", text.strip())
    return text.strip()


def generate_tags_with_gemini(titles):
    """
    Gemini APIを1回だけ呼んで、タイトル一覧に対するタグ一覧を返す
    return: list[str]
    raises: TagGenerationError  API呼び出しや応答の解析に失敗した場合
    """
    if not titles:
        return []

    joined = "\n".join([f"{i+1}. {t}" for i, t in enumerate(titles)])

    prompt = f"""
次のニュースタイトルそれぞれに対して、1単語の短い日本語タグ（名詞）を付けてください。
例: AI, 宇宙, 株価, 災害, スマホ, サッカー, 地震

ルール:
- 必ず「JSON配列」だけを返すこと（余計な文章は禁止）
- 配列の要素数はタイトル数と同じにすること
- 各要素は1単語の名詞（最大6文字くらい）で出力

タイトル一覧:
{joined}
"""
    try:
        response = model.generate_content(prompt)
    except Exception as e:
        logger.exception("Gemini APIの呼び出しに失敗しました")
        raise TagGenerationError("Gemini APIの呼び出しに失敗しました") from e

    raw = extract_json((response.text or "").strip())

    try:
        tags = json.loads(raw)
    except (json.JSONDecodeError, ValueError) as e:
        logger.error("Geminiの応答をJSONとして解析できませんでした: %r", raw)
        raise TagGenerationError("Geminiの応答を解析できませんでした") from e

    if not isinstance(tags, list) or len(tags) != len(titles):
        logger.error(
            "Geminiの応答が想定と異なります (期待:%d件, 実際:%r)", len(titles), tags
        )
        raise TagGenerationError("Geminiの応答が想定と異なります")

    # 各要素を文字列化し、空文字はフォールバック
    return [str(t).strip() if str(t).strip() else "ニュース" for t in tags]


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/get_news', methods=['POST'])
def get_news():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "リクエストボディが不正です。JSONを送信してください。"}), 400

    category = data.get('category')

    rss_url = RSS_FEEDS.get(category)
    if not rss_url:
        return jsonify({"error": "Invalid category"}), 400

    feed = feedparser.parse(rss_url)

    # フィード取得・解析エラーを検知して伝播させる
    status = feed.get("status")
    if status is not None and status >= 400:
        logger.error("RSSフィードの取得に失敗しました (status=%s, url=%s)", status, rss_url)
        return jsonify({"error": "ニュースフィードの取得に失敗しました"}), 502

    if feed.bozo:
        logger.error("RSSフィードの解析に失敗しました (url=%s): %s", rss_url, feed.bozo_exception)
        return jsonify({"error": "ニュースフィードの解析に失敗しました"}), 502

    # 最新10件
    entries = feed.entries[:10]
    if not entries:
        return jsonify({"news": []})

    titles = [e.title for e in entries]

    # ★ Geminiは1回だけ呼び出す。失敗時はデフォルトタグにフォールバックする
    try:
        tags = generate_tags_with_gemini(titles)
    except TagGenerationError:
        tags = ["ニュース"] * len(titles)

    news_list = []
    for entry, tag in zip(entries, tags):
        news_list.append({
            "title": entry.title,
            "link": entry.link,
            "tag": tag
        })

    return jsonify({"news": news_list})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
