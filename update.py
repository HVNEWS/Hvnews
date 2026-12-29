"""Builds site/news.json from GNews. Needs GNEWS_API_KEY. ANTHROPIC_API_KEY is optional."""
import datetime, json, os, time, urllib.parse, urllib.request

SECTIONS = [
    ("World", "top-headlines", {"category": "world"}),
    ("India", "top-headlines", {"category": "nation", "country": "in"}),
    ("Tamil Nadu", "search", {"q": '"Tamil Nadu"', "sortby": "publishedAt"}),
    ("Technology", "top-headlines", {"category": "technology"}),
    ("Business", "top-headlines", {"category": "business", "country": "in"}),
    ("Sport", "top-headlines", {"category": "sports", "country": "in"}),
    ("Health", "top-headlines", {"category": "health"}),
    ("Entertainment", "top-headlines", {"category": "entertainment", "country": "in"}),
]

def get_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def summarise(title, text):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return text
    body = {"model": "claude-haiku-5-5", "max_tokens": 200, "messages": [{"role": "user", "content":
        "Summarise this news item in 2 simple sentences of your own. Use only the facts given. "
        f"Reply with the summary only.\nHeadline: {title}\nText: {text}"}]}
    try:
        r = get_json("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                     {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        return "".join(b.get("text", "") for b in r["content"]).strip() or text
    except Exception as e:
        print("AI summary failed:", e)
        return text

def main():
    key = os.environ["GNEWS_API_KEY"]
    stories = []
    for name, endpoint, params in SECTIONS:
        query = urllib.parse.urlencode({**params, "lang": "en", "max": 4, "apikey": key})
        try:
            articles = get_json(f"https://gnews.io/api/v4/{endpoint}?{query}")["articles"]
        except Exception as e:
            print(name, "failed:", e)
            continue
        for a in articles:
            stories.append({"section": name, "title": a["title"], "link": a["url"],
                            "image": a.get("image") or "", "source": a["source"]["name"],
                            "summary": summarise(a["title"], a.get("description") or "")})
        time.sleep(2)
    if not stories:
        raise SystemExit("No news received, so the old site is left unchanged.")
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    with open("site/news.json", "w", encoding="utf-8") as f:
        json.dump({"updated": datetime.datetime.now(ist).strftime("%d %B %Y, %I:%M %p IST"),
                   "stories": stories}, f, ensure_ascii=False)
    print(len(stories), "stories saved")

if __name__ == "__main__":
    main()
