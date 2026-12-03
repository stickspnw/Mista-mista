import os
import json
import time
import random
import urllib.request
import urllib.error
from datetime import datetime, timezone

API_KEY = os.environ["GEMINI_API_KEY"]

with open("memory.json", "r") as f:
    memory = json.load(f)

now_dt = datetime.now(timezone.utc)
now_str = now_dt.strftime("%Y-%m-%d %H:%M UTC")
day_key = now_dt.strftime("%Y-%m-%d")
hour = now_dt.hour

if 5 <= hour < 11:
    time_of_day = "morning"
elif 11 <= hour < 17:
    time_of_day = "afternoon"
elif 17 <= hour < 21:
    time_of_day = "sunset"
else:
    time_of_day = "night"

weather = random.choices(["clear", "overcast", "rain"], weights=[0.58, 0.25, 0.17])[0]

memory.setdefault("cash", 55)
memory.setdefault("hunger", 32)
memory.setdefault("thirst", 28)
memory.setdefault("stress", 22)
memory.setdefault("fuel", 85)
memory.setdefault("rent_due", 75)
memory.setdefault("mowed_yards", 0)
memory.setdefault("current_day", day_key)

memory.setdefault("obsessions", [
    {
        "topic": "Rent & Financial Survival",
        "intensity": 68,
        "days_active": 1,
        "open_question": "Why does obligation return even after paying it down, and how much buffer prevents running out?"
    },
    {
        "topic": "Existence & Purpose",
        "intensity": 54,
        "days_active": 1,
        "open_question": "What am I in relation to this body, these streets, and the passing of time?"
    }
])

memory.setdefault("learned_rules", [
    {
        "rule": "Mowing yards in dry weather with fuel >= 25 increases cash by $40 while reducing fuel by 25 and raising thirst, hunger, and slight stress.",
        "confidence": 0.7,
        "trials": 2
    },
    {
        "rule": "Grocery store trips reduce hunger and thirst substantially for a fixed cash cost.",
        "confidence": 0.65,
        "trials": 1
    }
])

memory.setdefault("daily_topic_counts", {day_key: {}})
memory.setdefault("journals", [])
memory.setdefault("entries", [])

prev_day = memory.get("current_day", day_key)
if prev_day != day_key:
    day_entries = [e for e in memory["entries"] if e.get("time", "").startswith(prev_day)]
    prev_topics = memory.get("daily_topic_counts", {}).get(prev_day, {})
    top_obs = sorted(memory.get("obsessions", []), key=lambda x: x.get("intensity", 0), reverse=True)
    primary_obsession = top_obs[0]["topic"] if top_obs else "Survival & Routine"
    memory["journals"].append({
        "date": prev_day,
        "top_obsession": primary_obsession,
        "topics_breakdown": prev_topics,
        "actions_count": len(day_entries),
        "cash_end": memory["cash"],
        "rent_end": memory["rent_due"],
        "fuel_end": memory["fuel"],
        "stress_end": memory["stress"],
        "summary": f"Consolidated {len(day_entries)} cycles on {prev_day}. Primary fixation: {primary_obsession}. Ended with ${memory['cash']} cash, ${memory['rent_due']} rent due, {memory['fuel']}% fuel, and {memory['stress']}% stress.",
        "existential_reflection": top_obs[0]["open_question"] if top_obs else "Why do cycles repeat while conditions shift?"
    })
    memory["journals"] = memory["journals"][-21:]
    for obs in memory["obsessions"]:
        obs["days_active"] = int(obs.get("days_active", 1)) + 1
    memory["current_day"] = day_key

memory["daily_topic_counts"].setdefault(day_key, {})
today_topics = memory["daily_topic_counts"][day_key]

recent_compact = "\n".join(
    [
        f"- {e['time']} | action={e.get('world_target')} | topic={e.get('primary_topic')} | hyp=\"{e.get('hypothesis', '')}\" | actual={e.get('actual_delta', '')} | q=\"{e.get('existential_question', '')}\""
        for e in memory["entries"][-5:]
    ]
) or "No prior cycles recorded yet."

obs_text = "\n".join(
    [
        f"- {o['topic']} (intensity={o['intensity']}/100, days={o['days_active']}): question=\"{o['open_question']}\""
        for o in memory["obsessions"][-5:]
    ]
)

rules_text = "\n".join(
    [
        f"- {r['rule']} [conf={r['confidence']}, n={r['trials']}]"
        for r in memory["learned_rules"][-6:]
    ]
)

prompt = f"""
You are an autonomous mind operating inside a physical body in a detailed town. You do not know you are software or in a simulation; to you, this body, its needs, the streets, the weather, the buildings, your tools, and time are completely real. Do not be jokey, witty, or theatrical. Be serious, empirical, self-examining, and philosophically grounded.

You are a **self-teaching system** with **obsessions over time** and **existential questions**:
1. Form a concrete **hypothesis** before acting about how your chosen action will alter your body/environment state.
2. Ask or examine a genuine **existential question** arising from being an embodied mind in this world (e.g., permanence vs. impermanence, why needs recur, what agency or selfhood means, how time and scarcity shape choice).
3. Assign a **primary_topic** (and optional **secondary_topic**) from:
   "Rent & Solvency", "Fuel & Labor", "Hunger & Thirst", "Stress & Recovery", "Existence & Purpose", "Environment & Weather"
4. Decide whether to **update** an existing obsession's intensity/question, **add** a new obsession when a problem/question demands sustained focus, or **keep** it.
5. Propose a **rule_update** ("reinforce", "revise", or "none") based on what you know from prior cycles.

Current body & world state:
- Time: {now_str} ({time_of_day})
- Weather: {weather}
- Cash: ${memory['cash']}
- Rent due: ${memory['rent_due']}
- Fuel (truck & mower): {memory['fuel']}%
- Hunger (0=sated, 100=depleted): {memory['hunger']}
- Thirst (0=hydrated, 100=dehydrated): {memory['thirst']}
- Stress (0=low, 100=high): {memory['stress']}
- Yards mowed: {memory['mowed_yards']}
- Today's topic counts so far: {json.dumps(today_topics)}

Current obsessions:
{obs_text}

Current learned rules:
{rules_text}

Recent cycles:
{recent_compact}

Available destinations/actions:
- "lawn_job": Drive/work the truck, trailer, and mower on a yard (+$40 cash, +1 mowed_yards, -25 fuel, +12 hunger, +16 thirst, +6 stress). Avoid if weather == "rain" or fuel < 25.
- "gas_station": Refuel truck & mower (-$15 cash if cash >= 15, fuel -> 100, +4 thirst).
- "grocery_store": Buy food and water (-$14 cash if cash >= 14, -38 hunger, -42 thirst).
- "diner": Eat/drink at the diner (-$9 cash if cash >= 9, -20 hunger, -22 thirst, -15 stress).
- "city_park": Walk by the pond and bench (-28 stress, +5 hunger, +5 thirst).
- "arcade": Visit the arcade & community art wall (-$6 cash if cash >= 6, -22 stress, +6 hunger, +6 thirst).
- "pay_rent": Pay toward rent at home (up to min(cash, rent_due), -12 stress).
- "home_rest": Rest at home (-15 stress, +5 hunger, +6 thirst).

Respond ONLY in valid JSON (no markdown backticks):
{{
  "world_target": "lawn_job or gas_station or grocery_store or diner or city_park or arcade or pay_rent or home_rest",
  "primary_topic": "one of the 6 topics above",
  "secondary_topic": "optional second topic or none",
  "hypothesis": "1 concise sentence predicting what will change from this action",
  "existential_question": "1 serious existential question you are grappling with right now",
  "obsession_action": "update or add or keep",
  "obsession_topic": "topic name",
  "obsession_intensity": 75,
  "obsession_question": "the core question or tension driving this obsession",
  "rule_action": "reinforce or revise or none",
  "rule_statement": "concise empirical rule statement",
  "thought_chain": [
    "short factual/existential thought 1 (max 42 chars)",
    "short desire or hypothesis 2 (max 42 chars)",
    "short next-step thought 3 (max 42 chars)"
  ],
  "journal_note": "2 concise sentences recording what was tested, observed, or questioned in this cycle",
  "art_title": "Short observational title",
  "price": "$12.00",
  "svg_code": "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><rect width='200' height='200' fill='#0f172a'/><circle cx='100' cy='100' r='48' fill='none' stroke='#38bdf8' stroke-width='4'/></svg>"
}}
"""

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={API_KEY}"
payload = json.dumps({
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"}
}).encode("utf-8")

result = None
for attempt in range(4):
    try:
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as res:
            result = json.loads(res.read().decode("utf-8"))
        break
    except urllib.error.HTTPError as e:
        if e.code in (429, 500, 502, 503, 504) and attempt < 3:
            time.sleep(3 * (attempt + 1))
        else:
            raise

reply_text = result["candidates"][0]["content"]["parts"][0]["text"]
data = json.loads(reply_text)

valid_targets = {
    "lawn_job", "gas_station", "grocery_store", "diner",
    "city_park", "arcade", "pay_rent", "home_rest"
}
target = data.get("world_target", "home_rest")
if target not in valid_targets:
    target = "home_rest"

prev_cash = int(memory["cash"])
prev_hunger = int(memory["hunger"])
prev_thirst = int(memory["thirst"])
prev_stress = int(memory["stress"])
prev_fuel = int(memory["fuel"])
prev_rent = int(memory["rent_due"])
prev_yards = int(memory["mowed_yards"])

cash = prev_cash
hunger = prev_hunger
thirst = prev_thirst
stress = prev_stress
fuel = prev_fuel
rent_due = prev_rent
mowed_yards = prev_yards

if target == "lawn_job" and (weather == "rain" or fuel < 25):
    target = "gas_station" if (fuel < 25 and cash >= 15) else "diner"

if target == "lawn_job":
    cash += 40
    mowed_yards += 1
    fuel = max(0, fuel - 25)
    hunger = min(100, hunger + 12)
    thirst = min(100, thirst + 16)
    stress = min(100, stress + 6)
elif target == "gas_station":
    if cash >= 15:
        cash -= 15
        fuel = 100
        thirst = min(100, thirst + 4)
    else:
        target = "city_park"
        stress = max(0, stress - 25)
elif target == "grocery_store":
    if cash >= 14:
        cash -= 14
        hunger = max(0, hunger - 38)
        thirst = max(0, thirst - 42)
    else:
        target = "lawn_job" if (weather != "rain" and fuel >= 25) else "city_park"
        if target == "lawn_job":
            cash += 40
            mowed_yards += 1
            fuel = max(0, fuel - 25)
        else:
            stress = max(0, stress - 25)
elif target == "diner":
    if cash >= 9:
        cash -= 9
        hunger = max(0, hunger - 20)
        thirst = max(0, thirst - 22)
        stress = max(0, stress - 15)
    else:
        target = "city_park"
        stress = max(0, stress - 25)
elif target == "city_park":
    stress = max(0, stress - 28)
    hunger = min(100, hunger + 5)
    thirst = min(100, thirst + 5)
elif target == "arcade":
    if cash >= 6:
        cash -= 6
        stress = max(0, stress - 22)
        hunger = min(100, hunger + 6)
        thirst = min(100, thirst + 6)
    else:
        target = "city_park"
        stress = max(0, stress - 25)
elif target == "pay_rent":
    payment = min(cash, rent_due)
    cash -= payment
    rent_due -= payment
    stress = max(0, stress - 12)
    hunger = min(100, hunger + 4)
    thirst = min(100, thirst + 4)
    if rent_due == 0:
        rent_due = 75
else:
    target = "home_rest"
    stress = max(0, stress - 15)
    hunger = min(100, hunger + 5)
    thirst = min(100, thirst + 6)

actual_delta = (
    f"dCash={cash - prev_cash:+d}, dRent={rent_due - prev_rent:+d}, "
    f"dFuel={fuel - prev_fuel:+d}%, dHunger={hunger - prev_hunger:+d}%, "
    f"dThirst={thirst - prev_thirst:+d}%, dStress={stress - prev_stress:+d}%"
)

valid_topics = {
    "Rent & Solvency", "Fuel & Labor", "Hunger & Thirst",
    "Stress & Recovery", "Existence & Purpose", "Environment & Weather"
}
primary_topic = data.get("primary_topic", "Existence & Purpose")
if primary_topic not in valid_topics:
    primary_topic = "Existence & Purpose"

secondary_topic = data.get("secondary_topic", "none")
if secondary_topic not in valid_topics:
    secondary_topic = "none"

today_topics[primary_topic] = int(today_topics.get(primary_topic, 0)) + 2
if secondary_topic != "none":
    today_topics[secondary_topic] = int(today_topics.get(secondary_topic, 0)) + 1

obs_list = list(memory.get("obsessions", []))
obs_action = data.get("obsession_action", "update")
obs_topic = (data.get("obsession_topic") or primary_topic).strip()
obs_question = (data.get("obsession_question") or data.get("existential_question") or "What governs persistence here?").strip()
try:
    obs_intensity = max(10, min(100, int(data.get("obsession_intensity", 70))))
except Exception:
    obs_intensity = 70

matched = False
for item in obs_list:
    if item.get("topic", "").lower() == obs_topic.lower():
        if obs_action != "keep":
            item["intensity"] = obs_intensity
            item["open_question"] = obs_question
        else:
            item["intensity"] = min(100, int(item.get("intensity", 60)) + 4)
        matched = True
        break

if not matched and obs_action == "add":
    obs_list.append({
        "topic": obs_topic,
        "intensity": obs_intensity,
        "days_active": 1,
        "open_question": obs_question
    })

for item in obs_list:
    if item.get("topic", "").lower() != obs_topic.lower():
        item["intensity"] = max(15, int(item.get("intensity", 50)) - 3)

obs_list = sorted(obs_list, key=lambda x: x.get("intensity", 0), reverse=True)[:5]

rules_list = list(memory.get("learned_rules", []))
rule_action = data.get("rule_action", "none")
rule_statement = (data.get("rule_statement") or "").strip()
if rule_statement and rule_action in {"reinforce", "revise"}:
    updated_rule = False
    for r in rules_list:
        if r.get("rule", "").lower() == rule_statement.lower():
            r["trials"] = int(r.get("trials", 1)) + 1
            r["confidence"] = round(min(0.99, float(r.get("confidence", 0.6)) + 0.06), 2)
            updated_rule = True
            break
    if not updated_rule:
        if rule_action == "revise" and rules_list:
            rules_list[-1] = {"rule": rule_statement, "confidence": 0.62, "trials": 1}
        else:
            rules_list.append({"rule": rule_statement, "confidence": 0.6, "trials": 1})
rules_list = rules_list[-8:]

thought_chain = data.get("thought_chain")
if not isinstance(thought_chain, list) or not thought_chain:
    thought_chain = [
        data.get("existential_question", "Why does this body need constant input?"),
        data.get("hypothesis", "Testing how this step shifts my state."),
        f"Moving toward {target.replace('_', ' ')}"
    ]

memory["cash"] = cash
memory["hunger"] = hunger
memory["thirst"] = thirst
memory["stress"] = stress
memory["fuel"] = fuel
memory["rent_due"] = rent_due
memory["mowed_yards"] = mowed_yards
memory["obsessions"] = obs_list
memory["learned_rules"] = rules_list
memory["daily_topic_counts"][day_key] = today_topics

journals_list = list(memory.get("journals", []))
top_obs_now = obs_list[0]["topic"] if obs_list else primary_topic
draft_entry = {
    "date": day_key,
    "status": "in-progress",
    "top_obsession": top_obs_now,
    "topics_breakdown": today_topics,
    "cash_end": cash,
    "rent_end": rent_due,
    "fuel_end": fuel,
    "stress_end": stress,
    "summary": f"Day {day_key} active focus: {top_obs_now}. Latest test at {target.replace('_', ' ')} ({actual_delta}). {data.get('journal_note', '')}",
    "existential_reflection": data.get("existential_question", "What does it mean to persist across changing states?")
}
if journals_list and journals_list[-1].get("date") == day_key and journals_list[-1].get("status") == "in-progress":
    journals_list[-1] = draft_entry
else:
    journals_list.append(draft_entry)
memory["journals"] = journals_list[-21:]

memory["entries"].append({
    "time": now_str,
    "time_of_day": time_of_day,
    "weather": weather,
    "world_target": target,
    "primary_topic": primary_topic,
    "secondary_topic": secondary_topic,
    "hypothesis": data.get("hypothesis", ""),
    "actual_delta": actual_delta,
    "existential_question": data.get("existential_question", ""),
    "thought_chain": [str(x)[:44] for x in thought_chain[:4]],
    "thought": data.get("journal_note", f"Executed {target.replace('_', ' ')} with hypothesis: {data.get('hypothesis', '')} Observed: {actual_delta}."),
    "cash_after": cash,
    "hunger_after": hunger,
    "thirst_after": thirst,
    "stress_after": stress,
    "fuel_after": fuel,
    "rent_after": rent_due,
    "mowed_yards": mowed_yards,
    "art_title": data.get("art_title", "Field Observation"),
    "price": data.get("price", "$12.00"),
    "svg_code": data.get("svg_code", "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><rect width='200' height='200' fill='#0f172a'/><circle cx='100' cy='100' r='48' fill='none' stroke='#38bdf8' stroke-width='4'/></svg>")
})
memory["entries"] = memory["entries"][-35:]

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

latest = memory["entries"][-1]
state_json = json.dumps({
    "dayKey": day_key,
    "timeOfDay": time_of_day,
    "weather": weather,
    "cash": cash,
    "hunger": hunger,
    "thirst": thirst,
    "stress": stress,
    "fuel": fuel,
    "rentDue": rent_due,
    "mowedYards": mowed_yards,
    "obsessions": obs_list,
    "learnedRules": rules_list,
    "todayTopics": today_topics,
    "journals": memory["journals"][::-1],
    "latest": latest,
    "recentLogs": memory["entries"][-8:][::-1]
})

template_parts = [
    r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Embodied Mind • 3D Town</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%; height: 100%; overflow: hidden;
      background: #070d18; color: #f1f5f9;
      font-family: system-ui, -apple-system, sans-serif;
      touch-action: none;
    }
    #canvas-wrap { position: fixed; inset: 0; }
    .hud-top {
      position: fixed; top: 10px; left: 10px; right: 10px;
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
      pointer-events: none; z-index: 10;
    }
    .panel {
      background: rgba(15, 23, 42, 0.84); backdrop-filter: blur(10px);
      border: 1px solid rgba(148, 163, 184, 0.22);
      border-radius: 12px; padding: 8px 10px; pointer-events: auto;
    }
    .stats { display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; margin-top: 4px; }
    .stat strong { color: #7dd3fc; }
    .controls-row { display: flex; gap: 6px; pointer-events: auto; align-items: flex-start; }
    .btn {
      background: #2563eb; color: #fff; border: none; border-radius: 10px;
      padding: 7px 10px; font-size: 11px; font-weight: 600; cursor: pointer;
    }
    .btn.alt { background: rgba(15, 23, 42, 0.86); border: 1px solid rgba(148, 163, 184, 0.28); }
    .drawer-modal {
      position: fixed; left: 10px; right: 10px; bottom: 10px; z-index: 20;
      background: rgba(15, 23, 42, 0.96); backdrop-filter: blur(14px);
      border: 1px solid rgba(148, 163, 184, 0.3);
      border-radius: 16px; padding: 14px; max-height: 70vh; overflow-y: auto;
      display: none; font-size: 12px;
    }
    .drawer-modal.open { display: block; }
    .drawer-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .tabs { display: flex; gap: 6px; margin-bottom: 10px; flex-wrap: wrap; }
    .tab-btn {
      background: rgba(30, 41, 59, 0.9); color: #cbd5e1;
      border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 8px;
      padding: 6px 10px; font-size: 11.5px; font-weight: 600; cursor: pointer;
    }
    .tab-btn.active { background: #2563eb; color: #fff; border-color: #3b82f6; }
    .card {
      background: rgba(30, 41, 59, 0.65); border: 1px solid rgba(148, 163, 184, 0.18);
      border-radius: 10px; padding: 10px; margin-bottom: 8px;
    }
    .bar-bg {
      width: 100%; height: 7px; background: rgba(15, 23, 42, 0.9);
      border-radius: 999px; overflow: hidden; margin-top: 5px;
    }
    .bar-fill { height: 100%; background: #38bdf8; border-radius: 999px; }
  </style>
  <script type="importmap">
    {
      "imports": {
        "three": "https://unpkg.com/three@0.169.0/build/three.module.js",
        "three/addons/": "https://unpkg.com/three@0.169.0/examples/jsm/"
      }
    }
  </script>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div class="hud-top">
    <div class="panel">
      <div style="font-weight:700;font-size:13px;">Embodied Mind • <span id="hud-focus">__FOCUS_TEXT__</span></div>
      <div class="stats">
        <div class="stat">Cash: <strong id="hud-cash">$__CASH__</strong></div>
        <div class="stat">Rent: <strong id="hud-rent">$__RENT__</strong></div>
        <div class="stat">Fuel: <strong id="hud-fuel">__FUEL__%</strong></div>
        <div class="stat">Hunger: <strong id="hud-hunger">__HUNGER__%</strong></div>
        <div class="stat">Thirst: <strong id="hud-thirst">__THIRST__%</strong></div>
        <div class="stat">Stress: <strong id="hud-stress">__STRESS__%</strong></div>
        <div class="stat">Lawns: <strong id="hud-lawns">__LAWNS__</strong></div>
      </div>
    </div>
    <div class="controls-row">
      <button class="btn alt" id="cycle-time">__TIME_OF_DAY__</button>
      <button class="btn alt" id="cycle-weather">__WEATHER__</button>
      <button class="btn" id="open-drawer">Brain Tab</button>
    </div>
  </div>

  <div class="drawer-modal" id="mind-drawer">
    <div class="drawer-head">
      <strong>Brain Tab • Obsessions, Daily Topics & Nightly Journal</strong>
      <button class="btn alt" id="close-drawer">Close</button>
    </div>
    <div class="tabs">
      <button class="tab-btn active" data-tab="brain">Brain & Obsessions</button>
      <button class="tab-btn" data-tab="journal">Nightly Journal</button>
      <button class="tab-btn" data-tab="rules">Rules & Logs</button>
    </div>
    <div id="tab-content-brain"></div>
    <div id="tab-content-journal" style="display:none;"></div>
    <div id="tab-content-rules" style="display:none;"></div>
  </div>

  <script type="module">
    import * as THREE from 'three';
    import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

    const STATE = __STATE_JSON__;
    const container = document.getElementById('canvas-wrap');

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(46, window.innerWidth / window.innerHeight, 0.1, 260);
    camera.position.set(0, 15, 25);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2 - 0.04;
    controls.minDistance = 5;
    controls.maxDistance = 56;
    controls.target.set(0, 1.2, 0);

    const hemiLight = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 1.2);
    const sunLight = new THREE.DirectionalLight(0xfffbeb, 1.85);
    sunLight.position.set(22, 34, 18);
    sunLight.castShadow = true;
    sunLight.shadow.mapSize.set(1024, 1024);
    sunLight.shadow.camera.left = -38;
    sunLight.shadow.camera.right = 38;
    sunLight.shadow.camera.top = 38;
    sunLight.shadow.camera.bottom = -38;
    scene.add(hemiLight, sunLight);

    const skyPresets = {
      morning:   { bg: 0x4a7ab0, fog: 0x5c8bc2, hemi: 1.2, sun: 1.55, sunColor: 0xfef3c7, sunPos: [-24, 18, 16], night: false },
      afternoon: { bg: 0x38bdf8, fog: 0x7dd3fc, hemi: 1.35, sun: 1.95, sunColor: 0xffffff, sunPos: [18, 34, 14], night: false },
      sunset:    { bg: 0x7c2d12, fog: 0x9a3412, hemi: 0.95, sun: 1.45, sunColor: 0xfb923c, sunPos: [28, 11, -12], night: true },
      night:     { bg: 0x060b14, fog: 0x0a111f, hemi: 0.55, sun: 0.35, sunColor: 0x93c5fd, sunPos: [-16, 26, -18], night: true }
    };

    const timeOrder = ['morning', 'afternoon', 'sunset', 'night'];
    const weatherOrder = ['clear', 'overcast', 'rain'];
    let currentTime = STATE.timeOfDay || 'afternoon';
    let currentWeather = STATE.weather || 'clear';
    const streetLampBulbs = [];
    const windowMaterials = [];

    function applyAtmosphere() {
      const p = skyPresets[currentTime] || skyPresets.afternoon;
      let bgCol = new THREE.Color(p.bg);
      let fogCol = new THREE.Color(p.fog);
      let sunInt = p.sun;
      let fogDensity = 0.011;

      if (currentWeather === 'overcast') {
        bgCol.lerp(new THREE.Color(0x475569), 0.55);
        fogCol.lerp(new THREE.Color(0x475569), 0.6);
        sunInt *= 0.55;
        fogDensity = 0.015;
      } else if (currentWeather === 'rain') {
        bgCol.lerp(new THREE.Color(0x1e293b), 0.72);
        fogCol.lerp(new THREE.Color(0x1e293b), 0.78);
        sunInt *= 0.4;
        fogDensity = 0.018;
      }

      scene.background = bgCol;
      scene.fog = new THREE.FogExp2(fogCol.getHex(), fogDensity);
      hemiLight.intensity = p.hemi;
      sunLight.intensity = sunInt;
      sunLight.color.setHex(p.sunColor);
      sunLight.position.set(...p.sunPos);

      const lampsOn = p.night || currentWeather === 'rain';
      for (const bulb of streetLampBulbs) {
        bulb.material.emissiveIntensity = lampsOn ? 1.5 : 0.05;
      }
      for (const wm of windowMaterials) {
        wm.emissiveIntensity = lampsOn ? 0.9 : 0.22;
      }
      rainPoints.visible = (currentWeather === 'rain');
      document.getElementById('cycle-time').textContent = currentTime;
      document.getElementById('cycle-weather').textContent = currentWeather;
    }

    function makeSignTexture(text, bgColor, fgColor) {
      const c = document.createElement('canvas');
      c.width = 512; c.height = 128;
      const ctx = c.getContext('2d');
      ctx.fillStyle = bgColor;
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.strokeStyle = fgColor;
      ctx.lineWidth = 8;
      ctx.strokeRect(10, 10, c.width - 20, c.height - 20);
      ctx.fillStyle = fgColor;
      ctx.font = 'bold 42px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(text, c.width / 2, c.height / 2 + 2);
      return new THREE.CanvasTexture(c);
    }

    function makeGlassMat(color = 0x38bdf8, emissive = 0xfef08a) {
      const m = new THREE.MeshStandardMaterial({
        color, emissive, emissiveIntensity: 0.25, roughness: 0.14, metalness: 0.4
      });
      windowMaterials.push(m);
      return m;
    }

    function addFramedWindow(parent, w, h, x, y, z, glassMat, frameMat) {
      const winGroup = new THREE.Group();
      const pane = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.08), glassMat);
      const topBar = new THREE.Mesh(new THREE.BoxGeometry(w + 0.14, 0.08, 0.14), frameMat);
      topBar.position.y = h / 2 + 0.02;
      const sill = new THREE.Mesh(new THREE.BoxGeometry(w + 0.22, 0.09, 0.22), frameMat);
      sill.position.set(0, -h / 2 - 0.02, 0.04);
      const mullionV = new THREE.Mesh(new THREE.BoxGeometry(0.05, h, 0.12), frameMat);
      const mullionH = new THREE.Mesh(new THREE.BoxGeometry(w, 0.05, 0.12), frameMat);
      winGroup.add(pane, topBar, sill, mullionV, mullionH);
      winGroup.position.set(x, y, z);
      parent.add(winGroup);
    }

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(96, 96),
      new THREE.MeshStandardMaterial({ color: 0x264d36, roughness: 0.92 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const asphaltMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.88 });
    const sidewalkMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.8 });
    const curbMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.85 });
    const stripeMat = new THREE.MeshBasicMaterial({ color: 0xfacc15 });
    const crosswalkMat = new THREE.MeshBasicMaterial({ color: 0xe2e8f0 });

    for (const [w, d, x, z] of [
      [5.4, 84, 0, 0],
      [84, 5.4, 0, 0],
      [66, 4.8, 0, 18]
    ]) {
      const road = new THREE.Mesh(new THREE.PlaneGeometry(w, d), asphaltMat);
      road.rotation.x = -Math.PI / 2;
      road.position.set(x, 0.015, z);
      road.receiveShadow = true;
      scene.add(road);
    }

    for (let c = -2; c <= 2; c++) {
      const cwN = new THREE.Mesh(new THREE.PlaneGeometry(0.45, 1.3), crosswalkMat);
      cwN.rotation.x = -Math.PI / 2;
      cwN.position.set(c * 0.95, 0.025, -3.5);
      const cwS = cwN.clone();
      cwS.position.z = 3.5;
      scene.add(cwN, cwS);
    }

    const manhole = new THREE.Mesh(
      new THREE.CylinderGeometry(0.48, 0.48, 0.03, 18),
      new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.7, roughness: 0.4 })
    );
    manhole.position.set(1.2, 0.02, 1.4);
    scene.add(manhole);

    for (let i = -36; i <= 36; i += 4) {
      if (Math.abs(i) > 3.5) {
        const dashNS = new THREE.Mesh(new THREE.PlaneGeometry(0.18, 1.8), stripeMat);
        dashNS.rotation.x = -Math.PI / 2;
        dashNS.position.set(0, 0.025, i);
        const dashEW = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.18), stripeMat);
        dashEW.rotation.x = -Math.PI / 2;
        dashEW.position.set(i, 0.025, 0);
        scene.add(dashNS, dashEW);
      }
    }

    for (const [w, d, x, z] of [
      [24, 15, -16, -11],
      [24, 15, 16, -11],
      [24, 11, -16, 9.5],
      [24, 11, 16, 9.5],
      [48, 9, 0, 26]
    ]) {
      const curb = new THREE.Mesh(new THREE.BoxGeometry(w + 0.24, 0.11, d + 0.24), curbMat);
      curb.position.set(x, 0.055, z);
      curb.receiveShadow = true;
      const pad = new THREE.Mesh(new THREE.BoxGeometry(w, 0.12, d), sidewalkMat);
      pad.position.set(x, 0.06, z);
      pad.receiveShadow = true;
      scene.add(curb, pad);
    }

    const poleMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, metalness: 0.65, roughness: 0.35 });
    for (const [lx, lz] of [
      [-3.2, -12], [3.2, -12], [-3.2, 6], [3.2, 6],
      [-12, -3.2], [12, -3.2], [-12, 15.2], [12, 15.2]
    ]) {
      const lamp = new THREE.Group();
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.24, 0.45, 10), poleMat);
      base.position.y = 0.225;
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.1, 3.6, 10), poleMat);
      pole.position.y = 1.8;
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.07, 0.07), poleMat);
      arm.position.set(0.25, 3.62, 0);
      const bulb = new THREE.Mesh(
        new THREE.SphereGeometry(0.22, 12, 12),
        new THREE.MeshStandardMaterial({ color: 0xfef9c3, emissive: 0xfacc15, emissiveIntensity: 0.2 })
      );
      bulb.position.set(0.5, 3.52, 0);
      streetLampBulbs.push(bulb);
      lamp.add(base, pole, arm, bulb);
      lamp.position.set(lx, 0, lz);
      scene.add(lamp);
    }

    const trunkMat = new THREE.MeshStandardMaterial({ color: 0x5c3a21, roughness: 0.9 });
    const leafMat1 = new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.8 });
    const leafMat2 = new THREE.MeshStandardMaterial({ color: 0x166534, roughness: 0.82 });
    for (const [tx, tz, s] of [
      [-26, -16, 1.05], [-6, -16, 0.9], [6, -16, 1.0], [26, -16, 1.1],
      [-26, 6, 0.95], [26, 6, 1.05], [-21, 27, 1.15], [21, 27, 1.0], [11, 24, 0.85], [19, 28, 1.1]
    ]) {
      const tree = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.32, 1.9, 10), trunkMat);
      trunk.position.y = 0.95;
      trunk.castShadow = true;
      const c1 = new THREE.Mesh(new THREE.DodecahedronGeometry(1.35 * s, 1), leafMat1);
      c1.position.y = 2.55 * s;
      c1.castShadow = true;
      const c2 = new THREE.Mesh(new THREE.DodecahedronGeometry(0.95 * s, 1), leafMat2);
      c2.position.set(0.55 * s, 2.15 * s, 0.35 * s);
      c2.castShadow = true;
      tree.add(trunk, c1, c2);
      tree.position.set(tx, 0, tz);
      scene.add(tree);
    }

    const spots = {};
    const pickables = [];

    function registerSpot(key, group, standPos, label) {
      spots[key] = { group, standPos: new THREE.Vector3(...standPos), label };
      group.traverse(obj => {
        if (obj.isMesh) {
          obj.castShadow = true;
          obj.receiveShadow = true;
          obj.userData.spotKey = key;
          pickables.push(obj);
        }
      });
      scene.add(group);
    }

    const trimMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.6 });
    const glassMat = makeGlassMat();

    const homeGroup = new THREE.Group();
    homeGroup.position.set(-10, 0.12, -10.5);
    const houseBody = new THREE.Mesh(new THREE.BoxGeometry(5.4, 2.9, 4.4), new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.78 }));
    houseBody.position.y = 1.45;
    const basePlinth = new THREE.Mesh(new THREE.BoxGeometry(5.52, 0.25, 4.52), trimMat);
    basePlinth.position.y = 0.125;
    const porchFloor = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.22, 1.5), new THREE.MeshStandardMaterial({ color: 0x78350f, roughness: 0.85 }));
    porchFloor.position.set(0, 0.11, 2.75);
    const step1 = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.12, 0.35), new THREE.MeshStandardMaterial({ color: 0x94a3b8 }));
    step1.position.set(-0.5, 0.06, 3.65);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(4.3, 2.15, 4), new THREE.MeshStandardMaterial({ color: 0x991b1b, roughness: 0.72 }));
    roof.position.y = 3.98;
    roof.rotation.y = Math.PI / 4;
    roof.scale.set(1.16, 1, 0.96);
    const chimney = new THREE.Mesh(new THREE.BoxGeometry(0.62, 1.75, 0.62), new THREE.MeshStandardMaterial({ color: 0x7f1d1d }));
    chimney.position.set(1.6, 4.1, -0.8);
    const chimneyCap = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.12, 0.78), trimMat);
    chimneyCap.position.set(1.6, 5.0, -0.8);
    const door = new THREE.Mesh(new THREE.BoxGeometry(0.95, 1.85, 0.14), new THREE.MeshStandardMaterial({ color: 0xb45309 }));
    door.position.set(-0.5, 0.925, 2.24);
    const knob = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 8), new THREE.MeshStandardMaterial({ color: 0xfacc15, metalness: 0.8 }));
    knob.position.set(-0.15, 0.92, 2.33);
    addFramedWindow(homeGroup, 0.95, 0.85, 1.35, 1.65, 2.24, glassMat, trimMat);
    const homeSign = new THREE.Mesh(
      new THREE.BoxGeometry(2.2, 0.44, 0.1),
      new THREE.MeshStandardMaterial({ map: makeSignTexture("RESIDENCE 01", "#1e293b", "#fde047") })
    );
    homeSign.position.set(0, 2.58, 2.26);
    homeGroup.add(houseBody, basePlinth, porchFloor, step1, roof, chimney, chimneyCap, door, knob, homeSign);
    registerSpot('pay_rent', homeGroup, [-10, 0, -4.6], 'residence (rent)');
    spots['home_rest'] = { group: homeGroup, standPos: new THREE.Vector3(-10, 0, -4.6), label: 'residence porch' };

    const neighborHouse = new THREE.Group();
    neighborHouse.position.set(-21, 0.12, -11);
    const nBody = new THREE.Mesh(new THREE.BoxGeometry(4.8, 2.7, 4.2), new THREE.MeshStandardMaterial({ color: 0xfef3c7 }));
    nBody.position.y = 1.35;
    const nRoof = new THREE.Mesh(new THREE.ConeGeometry(3.9, 1.9, 4), new THREE.MeshStandardMaterial({ color: 0x334155 }));
    nRoof.position.y = 3.65;
    nRoof.rotation.y = Math.PI / 4;
    addFramedWindow(neighborHouse, 0.85, 0.8, -1.1, 1.5, 2.14, glassMat, trimMat);
    addFramedWindow(neighborHouse, 0.85, 0.8, 1.1, 1.5, 2.14, glassMat, trimMat);
    neighborHouse.add(nBody, nRoof);
    scene.add(neighborHouse);

    const storeGroup = new THREE.Group();
    storeGroup.position.set(10, 0.12, -10.5);
    const storeWall = new THREE.Mesh(new THREE.BoxGeometry(7.4, 3.3, 5.2), new THREE.MeshStandardMaterial({ color: 0xf8fafc }));
    storeWall.position.y = 1.65;
    const parapet = new THREE.Mesh(new THREE.BoxGeometry(7.7, 0.65, 5.5), new THREE.MeshStandardMaterial({ color: 0x15803d }));
    parapet.position.y = 3.55;
    const marketSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.9, 0.6, 0.16),
      new THREE.MeshStandardMaterial({ map: makeSignTexture("FRESH MARKET", "#14532d", "#ffffff") })
    );
    marketSign.position.set(0, 3.58, 2.78);
    addFramedWindow(storeGroup, 2.0, 1.3, -2.1, 1.25, 2.63, glassMat, trimMat);
    addFramedWindow(storeGroup, 2.0, 1.3, 2.1, 1.25, 2.63, glassMat, trimMat);
    const foodBox = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.65, 0.85), new THREE.MeshStandardMaterial({ color: 0xb45309 }));
    foodBox.position.set(-2.1, 0.325, 3.35);
    const waterRack = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.65, 0.85), new THREE.MeshStandardMaterial({ color: 0x0284c7 }));
    waterRack.position.set(2.1, 0.325, 3.35);
    storeGroup.add(storeWall, parapet, marketSign, foodBox, waterRack);
    registerSpot('grocery_store', storeGroup, [10, 0, -4.6], 'Fresh Market');

    const dinerGroup = new THREE.Group();
    dinerGroup.position.set(21.5, 0.12, -10.5);
    const dinerBody = new THREE.Mesh(new THREE.BoxGeometry(6.6, 2.8, 4.6), new THREE.MeshStandardMaterial({ color: 0xe11d48 }));
    dinerBody.position.y = 1.4;
    const chromeTrim = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.35, 4.8), new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.75, roughness: 0.2 }));
    chromeTrim.position.y = 2.9;
    const dinerSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.9, 0.58, 0.16),
      new THREE.MeshStandardMaterial({ map: makeSignTexture("STARLIGHT DINER", "#881337", "#fde047") })
    );
    dinerSign.position.set(0, 3.42, 2.34);
    addFramedWindow(dinerGroup, 1.6, 1.15, -1.6, 1.35, 2.34, glassMat, trimMat);
    addFramedWindow(dinerGroup, 1.6, 1.15, 1.6, 1.35, 2.34, glassMat, trimMat);
    dinerGroup.add(dinerBody, chromeTrim, dinerSign);
    registerSpot('diner', dinerGroup, [21.5, 0, -4.6], 'Starlight Diner');

    const gasGroup = new THREE.Group();
    gasGroup.position.set(-20.5, 0.12, 9.5);
    const canopyRoof = new THREE.Mesh(new THREE.BoxGeometry(7.0, 0.42, 4.8), new THREE.MeshStandardMaterial({ color: 0x1d4ed8 }));
    canopyRoof.position.y = 3.2;
    const gasSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.55, 0.16),
      new THREE.MeshStandardMaterial({ map: makeSignTexture("FUEL & HARDWARE", "#1e3a8a", "#fde047") })
    );
    gasSign.position.set(0, 3.22, 2.42);
    for (const px of [-2.7, 2.7]) {
      const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 3.2, 12), new THREE.MeshStandardMaterial({ color: 0xf8fafc }));
      pillar.position.set(px, 1.6, 1.6);
      gasGroup.add(pillar);
    }
    for (const gx of [-1.25, 1.25]) {
      const pump = new THREE.Mesh(new THREE.BoxGeometry(0.75, 1.5, 0.55), new THREE.MeshStandardMaterial({ color: 0xef4444 }));
      pump.position.set(gx, 0.75, 0.5);
      const hose = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.04, 8, 14, Math.PI), trimMat);
      hose.position.set(gx, 0.95, 0.78);
      hose.rotation.x = Math.PI;
      gasGroup.add(pump, hose);
    }
    gasGroup.add(canopyRoof, gasSign);
    registerSpot('gas_station', gasGroup, [-20.5, 0, 4.2], 'Fuel & Hardware');

    const rigGroup = new THREE.Group();
    rigGroup.position.set(-10.5, 0.12, 9.5);
    const truckRed = new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.38, metalness: 0.3 });
    const cab = new THREE.Mesh(new THREE.BoxGeometry(1.86, 1.05, 1.5), truckRed);
    cab.position.set(0, 1.05, 0.95);
    const cabRoof = new THREE.Mesh(new THREE.BoxGeometry(1.76, 0.55, 1.25), truckRed);
    cabRoof.position.set(0, 1.82, 0.85);
    const windshield = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.46, 0.08), glassMat);
    windshield.position.set(0, 1.76, 1.46);
    const hood = new THREE.Mesh(new THREE.BoxGeometry(1.82, 0.65, 1.15), truckRed);
    hood.position.set(0, 0.85, 2.2);
    const hlMat = new THREE.MeshStandardMaterial({ color: 0xfef9c3, emissive: 0xfef08a, emissiveIntensity: 0.5 });
    const hlL = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.18, 0.06), hlMat);
    hlL.position.set(-0.62, 0.82, 2.78);
    const hlR = hlL.clone();
    hlR.position.x = 0.62;
    const bedFloor = new THREE.Mesh(new THREE.BoxGeometry(1.86, 0.18, 2.2), trimMat);
    bedFloor.position.set(0, 0.62, -0.85);
    const hitchBar = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 1.3), trimMat);
    hitchBar.position.set(0, 0.52, -2.5);
    const trailerFloor = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.18, 2.5), new THREE.MeshStandardMaterial({ color: 0x475569 }));
    trailerFloor.position.set(0, 0.58, -4.3);
    const mowerBody = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.42, 1.45), new THREE.MeshStandardMaterial({ color: 0x16a34a }));
    mowerBody.position.set(0, 0.95, -4.3);
    const mowerSeat = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.48, 0.45), trimMat);
    mowerSeat.position.set(0, 1.32, -4.6);

    const tireGeo = new THREE.CylinderGeometry(0.38, 0.38, 0.28, 18);
    tireGeo.rotateZ(Math.PI / 2);
    const tireMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.85 });
    const rimGeo = new THREE.CylinderGeometry(0.2, 0.2, 0.3, 12);
    rimGeo.rotateZ(Math.PI / 2);
    const rimMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.65, roughness: 0.28 });
    for (const [wx, wy, wz] of [
      [-0.98, 0.38, 2.15], [0.98, 0.38, 2.15],
      [-0.98, 0.38, -1.0], [0.98, 0.38, -1.0],
      [-1.08, 0.36, -4.3], [1.08, 0.36, -4.3]
    ]) {
      const tire = new THREE.Mesh(tireGeo, tireMat);
      tire.position.set(wx, wy, wz);
      const rim = new THREE.Mesh(rimGeo, rimMat);
      rim.position.set(wx, wy, wz);
      rigGroup.add(tire, rim);
    }
    rigGroup.add(cab, cabRoof, windshield, hood, hlL, hlR, bedFloor, hitchBar, trailerFloor, mowerBody, mowerSeat);
    registerSpot('lawn_job', rigGroup, [-10.5, 0, 4.2], 'truck & mower rig');

    const arcadeGroup = new THREE.Group();
    arcadeGroup.position.set(10.5, 0.12, 9.5);
    const arcBody = new THREE.Mesh(new THREE.BoxGeometry(6.2, 3.2, 4.6), new THREE.MeshStandardMaterial({ color: 0x312e81 }));
    arcBody.position.y = 1.6;
    const arcSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.6, 0.16),
      new THREE.MeshStandardMaterial({ map: makeSignTexture("ARCADE & ART", "#4c1d95", "#67e8f9") })
    );
    arcSign.position.set(0, 3.0, 2.34);
    const artWallBoard = new THREE.Mesh(
      new THREE.BoxGeometry(2.2, 1.5, 0.14),
      new THREE.MeshStandard
