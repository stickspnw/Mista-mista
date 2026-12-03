import os
import json
import time
import random
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

API_KEY = os.environ["GEMINI_API_KEY"]

with open("memory.json", "r", encoding="utf-8") as f:
    memory = json.load(f)

now_dt = datetime.now(timezone.utc)
now_str = now_dt.strftime("%Y-%m-%d %H:%M UTC")
real_day_key = now_dt.strftime("%Y-%m-%d")

# Functional world clock (minutes since midnight, 0..1439) that advances each cycle
# and stays synced with real time if missing.
default_minutes = now_dt.hour * 60 + now_dt.minute
world_minutes = int(memory.get("world_minutes", default_minutes)) % 1440
world_day = int(memory.get("world_day", 1))

defaults = {
    "cash": 55,
    "hunger": 32,
    "thirst": 28,
    "stress": 22,
    "fuel": 85,
    "rent_due": 75,
    "mowed_yards": 0,
    "world_day": world_day,
    "world_minutes": world_minutes,
    "current_day": real_day_key,
    "vehicle_state": "parked",
    "active_painting": {
        "title": "First Light on the Curb",
        "palette": ["#38bdf8", "#0f172a", "#facc15"],
        "mood": "observational",
        "progress": 0.35,
    },
    "obsessions": [
        {
            "topic": "Rent & Financial Survival",
            "intensity": 68,
            "days_active": 1,
            "open_question": "Why does obligation return even after paying it down?",
        },
        {
            "topic": "Existence & Purpose",
            "intensity": 54,
            "days_active": 1,
            "open_question": "What am I in relation to this body, these streets, and time?",
        },
    ],
    "learned_rules": [
        {
            "rule": "Driving the truck and trailer to the fuel pump restores fuel to 100% for $15.",
            "confidence": 0.75,
            "trials": 2,
        },
        {
            "rule": "Going to the food shelf in the market/diner lowers hunger and thirst for cash.",
            "confidence": 0.7,
            "trials": 2,
        },
        {
            "rule": "Entering the house interior and lying on the bed lowers stress.",
            "confidence": 0.7,
            "trials": 1,
        },
    ],
    "daily_topic_counts": {},
    "journals": [],
    "entries": [],
}

for key, val in defaults.items():
    memory.setdefault(key, val)

# Advance functional world clock by 45-90 minutes per cycle
elapsed_sim_mins = random.randint(45, 90)
total_mins = int(memory.get("world_minutes", world_minutes)) + elapsed_sim_mins
while total_mins >= 1440:
    total_mins -= 1440
    memory["world_day"] = int(memory.get("world_day", 1)) + 1
memory["world_minutes"] = total_mins
world_day = int(memory["world_day"])
sim_hour = total_mins // 60
sim_min = total_mins % 60
sim_clock_str = f"Day {world_day} • {sim_hour:02d}:{sim_min:02d}"
day_key = f"day-{world_day}"

if 5 <= sim_hour < 11:
    time_of_day = "morning"
elif 11 <= sim_hour < 17:
    time_of_day = "afternoon"
elif 17 <= sim_hour < 21:
    time_of_day = "sunset"
else:
    time_of_day = "night"

weather = random.choices(["clear", "overcast", "rain"], weights=[0.58, 0.25, 0.17])[0]

prev_day = memory.get("current_day", day_key)
if prev_day != day_key:
    day_entries = [e for e in memory["entries"] if e.get("sim_day_key") == prev_day]
    prev_topics = memory.get("daily_topic_counts", {}).get(prev_day, {})
    top_obs = sorted(memory.get("obsessions", []), key=lambda x: x.get("intensity", 0), reverse=True)
    primary_obsession = top_obs[0]["topic"] if top_obs else "Survival & Routine"
    memory["journals"].append({
        "date": prev_day,
        "status": "completed",
        "top_obsession": primary_obsession,
        "topics_breakdown": prev_topics,
        "actions_count": len(day_entries),
        "cash_end": memory["cash"],
        "rent_end": memory["rent_due"],
        "fuel_end": memory["fuel"],
        "stress_end": memory["stress"],
        "summary": "Consolidated " + str(len(day_entries)) + " cycles on " + prev_day + ". Primary fixation: " + primary_obsession + ".",
        "existential_reflection": top_obs[0]["open_question"] if top_obs else "Why do cycles repeat?",
    })
    memory["journals"] = memory["journals"][-21:]
    for obs in memory["obsessions"]:
        obs["days_active"] = int(obs.get("days_active", 1)) + 1
    memory["current_day"] = day_key

memory["daily_topic_counts"].setdefault(day_key, {})
today_topics = memory["daily_topic_counts"][day_key]

recent_compact = "\n".join(
    [
        "- " + str(e.get("time", "")) + " | " + str(e.get("world_target", "")) + " | " + str(e.get("primary_topic", "")) + " | hyp=\"" + str(e.get("hypothesis", "")) + "\" | actual=" + str(e.get("actual_delta", ""))
        for e in memory["entries"][-5:]
    ]
) or "No prior cycles."

obs_text = "\n".join(
    [
        "- " + str(o.get("topic", "")) + " (" + str(o.get("intensity", 50)) + "/100, d=" + str(o.get("days_active", 1)) + "): \"" + str(o.get("open_question", "")) + "\""
        for o in memory["obsessions"][-5:]
    ]
)

rules_text = "\n".join(
    [
        "- " + str(r.get("rule", "")) + " [c=" + str(r.get("confidence", 0.6)) + ", n=" + str(r.get("trials", 1)) + "]"
        for r in memory["learned_rules"][-6:]
    ]
)

prompt = (
    "You are an autonomous mind inside a physical body in a living town. "
    "Be serious, empirical, self-examining, and philosophically grounded.\n"
    "Choose an action, primary_topic, secondary_topic, hypothesis, existential_question, "
    "obsession update, rule_update, thought_chain (3 short items <=42 chars), journal_note, "
    "and painting details (art_title, palette hex list of 3 colors, mood).\n"
    f"World clock: {sim_clock_str} ({time_of_day}), real={now_str}, weather={weather}\n"
    f"Body/world: cash=${memory['cash']}, rent=${memory['rent_due']}, fuel={memory['fuel']}%, "
    f"hunger={memory['hunger']}%, thirst={memory['thirst']}%, stress={memory['stress']}%, lawns={memory['mowed_yards']}\n"
    f"Topics today: {json.dumps(today_topics)}\n"
    f"Obsessions:\n{obs_text}\n"
    f"Rules:\n{rules_text}\n"
    f"Recent:\n{recent_compact}\n"
    "Actions: lawn_job (drive truck+trailer+mower & mow), gas_station (pull truck+trailer up to fuel pump to refuel), "
    "grocery_store (walk to food shelf & grab food/water), diner (eat/drink at shelf/counter), "
    "city_park (walk by pond), arcade (visit painting studio & paint canvas), pay_rent (enter house door & pay rent), "
    "home_rest (enter house door & lie on bed).\n"
    "Topics: Rent & Solvency, Fuel & Labor, Hunger & Thirst, Stress & Recovery, Existence & Purpose, Environment & Weather.\n"
    'Respond ONLY JSON: {"world_target":"home_rest","primary_topic":"Existence & Purpose",'
    '"secondary_topic":"none","hypothesis":"...","existential_question":"...",'
    '"obsession_action":"update","obsession_topic":"Existence & Purpose","obsession_intensity":70,'
    '"obsession_question":"...","rule_action":"none","rule_statement":"",'
    '"thought_chain":["t1","t2","t3"],"journal_note":"...",'
    '"art_title":"...","palette":["#38bdf8","#f97316","#0f172a"],"mood":"..."}'
)

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={API_KEY}"
payload = json.dumps({
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"},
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

data = json.loads(result["candidates"][0]["content"]["parts"][0]["text"])

valid_targets = {
    "lawn_job", "gas_station", "grocery_store", "diner",
    "city_park", "arcade", "pay_rent", "home_rest",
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

cash, hunger, thirst, stress, fuel, rent_due, mowed_yards = (
    prev_cash, prev_hunger, prev_thirst, prev_stress, prev_fuel, prev_rent, prev_yards
)

if target == "lawn_job" and (weather == "rain" or fuel < 25):
    target = "gas_station" if (fuel < 25 and cash >= 15) else "diner"

vehicle_state = "parked"

if target == "lawn_job":
    vehicle_state = "driving_rig_mowing"
    cash += 40
    mowed_yards += 1
    fuel = max(0, fuel - 25)
    hunger = min(100, hunger + 12)
    thirst = min(100, thirst + 16)
    stress = min(100, stress + 6)
elif target == "gas_station":
    if cash >= 15:
        vehicle_state = "pulling_up_to_pump"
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
        target = "city_park"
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
    pay = min(cash, rent_due)
    cash -= pay
    rent_due -= pay
    stress = max(0, stress - 12)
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
    "Stress & Recovery", "Existence & Purpose", "Environment & Weather",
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
obs_topic = (data.get("obsession_topic") or primary_topic).strip()
obs_question = (data.get("obsession_question") or data.get("existential_question") or "What governs persistence here?").strip()
try:
    obs_intensity = max(10, min(100, int(data.get("obsession_intensity", 70))))
except Exception:
    obs_intensity = 70

matched = False
for item in obs_list:
    if item.get("topic", "").lower() == obs_topic.lower():
        if data.get("obsession_action") != "keep":
            item["intensity"] = obs_intensity
        else:
            item["intensity"] = min(100, int(item.get("intensity", 60)) + 4)
        item["open_question"] = obs_question
        matched = True
        break

if not matched and data.get("obsession_action") == "add":
    obs_list.append({
        "topic": obs_topic,
        "intensity": obs_intensity,
        "days_active": 1,
        "open_question": obs_question,
    })

for item in obs_list:
    if item.get("topic", "").lower() != obs_topic.lower():
        item["intensity"] = max(15, int(item.get("intensity", 50)) - 3)

obs_list = sorted(obs_list, key=lambda x: x.get("intensity", 0), reverse=True)[:5]

rules_list = list(memory.get("learned_rules", []))
rule_stmt = (data.get("rule_statement") or "").strip()
if rule_stmt and data.get("rule_action") in {"reinforce", "revise"}:
    updated = False
    for r in rules_list:
        if r.get("rule", "").lower() == rule_stmt.lower():
            r["trials"] = int(r.get("trials", 1)) + 1
            r["confidence"] = round(min(0.99, float(r.get("confidence", 0.6)) + 0.06), 2)
            updated = True
            break
    if not updated:
        rules_list.append({"rule": rule_stmt, "confidence": 0.6, "trials": 1})
rules_list = rules_list[-8:]

raw_palette = data.get("palette")
palette = [str(c) for c in raw_palette[:3]] if isinstance(raw_palette, list) and len(raw_palette) >= 3 else ["#38bdf8", "#f97316", "#0f172a"]
prev_art = dict(memory.get("active_painting", {}))
next_progress = round(min(1.0, float(prev_art.get("progress", 0.25)) + (0.25 if target == "arcade" else 0.08)), 2)
if next_progress >= 1.0 and target == "arcade":
    next_progress = 0.2

active_painting = {
    "title": str(data.get("art_title") or prev_art.get("title") or "Town Study"),
    "palette": palette,
    "mood": str(data.get("mood") or primary_topic),
    "progress": next_progress,
    "updated_at": sim_clock_str,
}

thought_chain = data.get("thought_chain")
if not isinstance(thought_chain, list) or not thought_chain:
    thought_chain = [
        data.get("existential_question", "Why does this body need input?"),
        data.get("hypothesis", "Testing state shift."),
        "Going to " + target.replace("_", " "),
    ]

memory.update({
    "cash": cash,
    "hunger": hunger,
    "thirst": thirst,
    "stress": stress,
    "fuel": fuel,
    "rent_due": rent_due,
    "mowed_yards": mowed_yards,
    "vehicle_state": vehicle_state,
    "active_painting": active_painting,
    "obsessions": obs_list,
    "learned_rules": rules_list,
    "sim_day_key": day_key,
})
memory["daily_topic_counts"].setdefault(day_key, {})
memory["daily_topic_counts"][day_key] = today_topics

journals_list = list(memory.get("journals", []))
top_now = obs_list[0]["topic"] if obs_list else primary_topic
journal_note_str = str(data.get("journal_note", ""))
draft_entry = {
    "date": day_key,
    "status": "in-progress",
    "top_obsession": top_now,
    "topics_breakdown": today_topics,
    "cash_end": cash,
    "rent_end": rent_due,
    "fuel_end": fuel,
    "stress_end": stress,
    "summary": "Day " + str(world_day) + " focus: " + top_now + ". " + journal_note_str,
    "existential_reflection": str(data.get("existential_question", "")),
}
if journals_list and journals_list[-1].get("date") == day_key and journals_list[-1].get("status") == "in-progress":
    journals_list[-1] = draft_entry
else:
    journals_list.append(draft_entry)
memory["journals"] = journals_list[-21:]

memory["entries"].append({
    "time": f"{sim_clock_str} ({now_str})",
    "sim_day_key": day_key,
    "time_of_day": time_of_day,
    "weather": weather,
    "world_target": target,
    "vehicle_state": vehicle_state,
    "primary_topic": primary_topic,
    "secondary_topic": secondary_topic,
    "hypothesis": str(data.get("hypothesis", "")),
    "actual_delta": actual_delta,
    "existential_question": str(data.get("existential_question", "")),
    "thought_chain": [str(x)[:44] for x in thought_chain[:4]],
    "thought": journal_note_str if journal_note_str else f"{target}: {actual_delta}",
    "cash_after": cash,
    "hunger_after": hunger,
    "thirst_after": thirst,
    "stress_after": stress,
    "fuel_after": fuel,
    "rent_after": rent_due,
    "mowed_yards": mowed_yards,
    "painting": active_painting,
})
memory["entries"] = memory["entries"][-35:]

with open("memory.json", "w", encoding="utf-8") as f:
    json.dump(memory, f, indent=2)

state_payload = {
    "dayKey": day_key,
    "worldDay": world_day,
    "worldMinutes": total_mins,
    "simClock": sim_clock_str,
    "timeOfDay": time_of_day,
    "weather": weather,
    "vehicleState": vehicle_state,
    "activePainting": active_painting,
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
    "latest": memory["entries"][-1],
    "recentLogs": memory["entries"][-8:][::-1],
}

with open("state.json", "w", encoding="utf-8") as f:
    json.dump(state_payload, f, indent=2)

print(f"Cycle complete: {sim_clock_str} | target={target} | rig={vehicle_state} | {actual_delta}")
