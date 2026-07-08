import os
import json
import re
from flask import Flask, render_template, request, jsonify
import feedparser
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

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
    """
    try:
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
        response = model.generate_content(prompt)
        raw = response.text.strip()
        raw = extract_json(raw)

        tags = json.loads(raw)

        # 念のため：数が合わなければフォールバック
        if not isinstance(tags, list) or len(tags) != len(titles):
            return ["ニュース"] * len(titles)

        # 念のため：文字列化
        tags = [str(t).strip() if str(t).strip() else "ニュース" for t in tags]
        return tags

    except Exception as e:
        print(f"Gemini Error: {e}")
        return ["ニュース"] * len(titles)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_news', methods=['POST'])
def get_news():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    category = data.get('category')
    if not isinstance(category, str):
        return jsonify({"error": "Invalid category"}), 400

    rss_url = RSS_FEEDS.get(category)
    if not rss_url:
        return jsonify({"error": "Invalid category"}), 400

    feed = feedparser.parse(rss_url)

    # 最新10件
    entries = feed.entries[:10]
    titles = [e.title for e in entries]

    # ★ Geminiは1回だけ呼び出す
    tags = generate_tags_with_gemini(titles)

    news_list = []
    for entry, tag in zip(entries, tags):
        news_list.append({
            "title": entry.title,
            "link": entry.link,
            "tag": tag
        })

    return jsonify({"news": news_list})

if __name__ == '__main__':
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    app.run(debug=debug, port=5000)
