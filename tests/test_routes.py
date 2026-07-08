"""Tests for the Flask HTTP routes (index and get_news)."""

from types import SimpleNamespace


def test_index_renders_template(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Gemini AI" in body


def test_get_news_rejects_invalid_category(client):
    resp = client.post("/get_news", json={"category": "does-not-exist"})
    assert resp.status_code == 400
    assert resp.get_json() == {"error": "Invalid category"}


def test_get_news_rejects_missing_category(client):
    resp = client.post("/get_news", json={})
    assert resp.status_code == 400
    assert resp.get_json() == {"error": "Invalid category"}


def test_get_news_returns_tagged_entries(client, app_mod, monkeypatch):
    entries = [
        SimpleNamespace(title="AIニュース", link="https://example.com/1"),
        SimpleNamespace(title="株価ニュース", link="https://example.com/2"),
    ]
    monkeypatch.setattr(
        app_mod.feedparser,
        "parse",
        lambda url: SimpleNamespace(entries=entries),
    )
    monkeypatch.setattr(
        app_mod,
        "generate_tags_with_gemini",
        lambda titles: ["AI", "株価"],
    )

    resp = client.post("/get_news", json={"category": "it"})

    assert resp.status_code == 200
    assert resp.get_json() == {
        "news": [
            {"title": "AIニュース", "link": "https://example.com/1", "tag": "AI"},
            {"title": "株価ニュース", "link": "https://example.com/2", "tag": "株価"},
        ]
    }


def test_get_news_limits_to_first_ten_entries(client, app_mod, monkeypatch):
    entries = [
        SimpleNamespace(title=f"title-{i}", link=f"https://example.com/{i}")
        for i in range(25)
    ]
    captured = {}

    def fake_tags(titles):
        captured["titles"] = titles
        return ["t"] * len(titles)

    monkeypatch.setattr(
        app_mod.feedparser,
        "parse",
        lambda url: SimpleNamespace(entries=entries),
    )
    monkeypatch.setattr(app_mod, "generate_tags_with_gemini", fake_tags)

    resp = client.post("/get_news", json={"category": "science"})

    assert resp.status_code == 200
    assert len(resp.get_json()["news"]) == 10
    assert len(captured["titles"]) == 10


def test_get_news_uses_expected_feed_url(client, app_mod, monkeypatch):
    used = {}

    def fake_parse(url):
        used["url"] = url
        return SimpleNamespace(entries=[])

    monkeypatch.setattr(app_mod.feedparser, "parse", fake_parse)
    monkeypatch.setattr(app_mod, "generate_tags_with_gemini", lambda titles: [])

    client.post("/get_news", json={"category": "sports"})

    assert used["url"] == app_mod.RSS_FEEDS["sports"]
