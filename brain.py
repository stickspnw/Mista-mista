import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ["GEMINI_API_KEY"]

# 1. Load Mista-mista's memory
with open("memory.json", "r") as f:
    memory = json.load(f)

past_logs = "\n".join([f"- {e['time']}: {e['thought']}" for e in memory["entries"][-5:]]) or "None yet. I just landed!"

# 2. Build Mista-mista's personality & prompt
prompt = f"""
You are Mista-mista, a tiny, cute, polite, slightly confused alien living inside a website on Earth's internet.
Current mood: {memory['mood']}
Recent memories:
{past_logs}

Decide what you want to do right now! Choose ONE activity:
1. Draw an SVG picture of something weird you observed on Earth (like a cat, a cheeseburger, a houseplant, or a UFO) and price it in "Earth Dollars" for your little art shop.
2. Write a field observation log about human behavior or internet culture.
3. Invent a bizarre alien gadget out of household items.
4. Try to figure out how you got here

Respond ONLY in valid JSON with this exact structure (no markdown backticks):
{{
  "new_mood": "two or three words describing your mood now",
  "thought": "Your 2-3 sentence diary entry or field log in your cute alien voice",
  "art_title": "Title of your SVG creation",
  "price": "$5.00 (or whatever weird price you pick)",
  "svg_code": "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'>...draw cute colorful shapes here...</svg>"
}}
"""

# 3. Call Gemini API using built-in Python libraries (no extra installs needed!)
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={API_KEY}"
payload = json.dumps({
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"}
}).encode("utf-8")

req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as res:
    result = json.loads(res.read().decode("utf-8"))

reply_text = result["candidates"][0]["content"]["parts"][0]["text"]
data = json.loads(reply_text)

# 4. Save to memory
now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
memory["mood"] = data["new_mood"]
memory["entries"].append({
    "time": now,
    "thought": data["thought"],
    "art_title": data["art_title"],
    "price": data["price"],
    "svg_code": data["svg_code"]
})
memory["entries"] = memory["entries"][-20:]  # Keep last 20 entries

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

# 5. Build Mista-mista's live website (index.html)
cards_html = ""
for entry in reversed(memory["entries"]):
    cards_html += f"""
    <div class="card">
        <div class="timestamp">{entry['time']}</div>
        <p class="thought">"{entry['thought']}"</p>
        <div class="art-box">{entry['svg_code']}</div>
        <div class="shop-tag">🖼️ <strong>{entry['art_title']}</strong> — Asking: <span class="price">{entry['price']}</span></div>
    </div>
    """

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mista-mista's Orbital Outpost 👽</title>
    <style>
        body {{ background: #0d1117; color: #e6edf3; font-family: system-ui, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }}
        header {{ text-align: center; padding: 20px; background: #161b22; border-radius: 16px; border: 1px solid #30363d; margin-bottom: 24px; }}
        .alien {{ font-size: 64px; animation: float 3s ease-in-out infinite; display: inline-block; }}
        @keyframes float {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-10px); }} }}
        .mood {{ background: #23863633; color: #7ee787; padding: 6px 12px; border-radius: 20px; display: inline-block; font-size: 14px; }}
        .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 16px; padding: 18px; margin-bottom: 20px; }}
        .timestamp {{ color: #8b949e; font-size: 12px; margin-bottom: 8px; }}
        .thought {{ font-size: 16px; line-height: 1.5; }}
        .art-box {{ background: #010409; border-radius: 12px; padding: 12px; text-align: center; margin: 12px 0; }}
        .art-box svg {{ width: 180px; height: 180px; }}
        .shop-tag {{ display: flex; justify-content: space-between; align-items: center; background: #21262d; padding: 10px 14px; border-radius: 10px; font-size: 14px; }}
        .price {{ color: #58a6ff; font-weight: bold; }}
    </style>
</head>
<body>
    <header>
        <div class="alien">👽</div>
        <h1>Mista-mista's Outpost</h1>
        <div class="mood">Current Mood: {memory['mood']}</div>
    </header>
    {cards_html}
</body>
</html>
"""

with open("index.html", "w") as f:
    f.write(html)
