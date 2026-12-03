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

for k, v in [("cash", 55), ("hunger", 32), ("thirst", 28), ("stress", 22), ("fuel", 85), ("rent_due", 75), ("mowed_yards", 0), ("current_day", day_key)]:
    memory.setdefault(k, v)

memory.setdefault("obsessions", [
    {"topic": "Rent & Financial Survival", "intensity": 68, "days_active": 1, "open_question": "Why does obligation return even after paying it down?"},
    {"topic": "Existence & Purpose", "intensity": 54, "days_active": 1, "open_question": "What am I in relation to this body, these streets, and time?"}
])
memory.setdefault("learned_rules", [
    {"rule": "Mowing yards in dry weather with fuel >= 25 adds $40 cash and uses 25% fuel.", "confidence": 0.7, "trials": 2},
    {"rule": "Grocery store trips reduce hunger and thirst for a cash cost.", "confidence": 0.65, "trials": 1}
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
        "summary": f"Consolidated {len(day_entries)} cycles on {prev_day}. Primary fixation: {primary_obsession}.",
        "existential_reflection": top_obs[0]["open_question"] if top_obs else "Why do cycles repeat?"
    })
    memory["journals"] = memory["journals"][-21:]
    for obs in memory["obsessions"]:
        obs["days_active"] = int(obs.get("days_active", 1)) + 1
    memory["current_day"] = day_key

memory["daily_topic_counts"].setdefault(day_key, {})
today_topics = memory["daily_topic_counts"][day_key]

recent_compact = "\n".join(
    [f"- {e['time']} | {e.get('world_target')} | {e.get('primary_topic')} | hyp=\"{e.get('hypothesis', '')}\" | actual={e.get('actual_delta', '')}" for e in memory["entries"][-5:]]
) or "No prior cycles."

obs_text = "\n".join(
    [f"- {o['topic']} ({o['intensity']}/100, d={o['days_active']}): \"{o['open_question']}\"" for o in memory["obsessions"][-5:]]
)

rules_text = "\n".join(
    [f"- {r['rule']} [c={r['confidence']}, n={r['trials']}]" for r in memory["learned_rules"][-6:]]
)

prompt = (
    "You are an autonomous mind inside a physical body in a town. Be serious, empirical, and philosophically grounded.\n"
    "Choose an action, primary_topic, secondary_topic, hypothesis, existential_question, obsession update, rule_update, thought_chain (3 short items <=42 chars), and journal_note.\n"
    f"State: time={now_str} ({time_of_day}), weather={weather}, cash=${memory['cash']}, rent=${memory['rent_due']}, fuel={memory['fuel']}%, hunger={memory['hunger']}%, thirst={memory['thirst']}%, stress={memory['stress']}%, lawns={memory['mowed_yards']}\n"
    f"Topics today: {json.dumps(today_topics)}\nObsessions:\n{obs_text}\nRules:\n{rules_text}\nRecent:\n{recent_compact}\n"
    "Actions: lawn_job, gas_station, grocery_store, diner, city_park, arcade, pay_rent, home_rest.\n"
    "Topics: Rent & Solvency, Fuel & Labor, Hunger & Thirst, Stress & Recovery, Existence & Purpose, Environment & Weather.\n"
    'Respond ONLY JSON: {"world_target":"home_rest","primary_topic":"Existence & Purpose","secondary_topic":"none","hypothesis":"...","existential_question":"...","obsession_action":"update","obsession_topic":"Existence & Purpose","obsession_intensity":70,"obsession_question":"...","rule_action":"none","rule_statement":"","thought_chain":["t1","t2","t3"],"journal_note":"..."}'
)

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

data = json.loads(result["candidates"][0]["content"]["parts"][0]["text"])

valid_targets = {"lawn_job", "gas_station", "grocery_store", "diner", "city_park", "arcade", "pay_rent", "home_rest"}
target = data.get("world_target", "home_rest")
if target not in valid_targets:
    target = "home_rest"

prev_cash, prev_hunger, prev_thirst, prev_stress, prev_fuel, prev_rent, prev_yards = (
    int(memory["cash"]), int(memory["hunger"]), int(memory["thirst"]),
    int(memory["stress"]), int(memory["fuel"]), int(memory["rent_due"]), int(memory["mowed_yards"])
)
cash, hunger, thirst, stress, fuel, rent_due, mowed_yards = (
    prev_cash, prev_hunger, prev_thirst, prev_stress, prev_fuel, prev_rent, prev_yards
)

if target == "lawn_job" and (weather == "rain" or fuel < 25):
    target = "gas_station" if (fuel < 25 and cash >= 15) else "diner"

if target == "lawn_job":
    cash += 40; mowed_yards += 1; fuel = max(0, fuel - 25)
    hunger = min(100, hunger + 12); thirst = min(100, thirst + 16); stress = min(100, stress + 6)
elif target == "gas_station":
    if cash >= 15: cash -= 15; fuel = 100; thirst = min(100, thirst + 4)
    else: target = "city_park"; stress = max(0, stress - 25)
elif target == "grocery_store":
    if cash >= 14: cash -= 14; hunger = max(0, hunger - 38); thirst = max(0, thirst - 42)
    else: target = "city_park"; stress = max(0, stress - 25)
elif target == "diner":
    if cash >= 9: cash -= 9; hunger = max(0, hunger - 20); thirst = max(0, thirst - 22); stress = max(0, stress - 15)
    else: target = "city_park"; stress = max(0, stress - 25)
elif target == "city_park":
    stress = max(0, stress - 28); hunger = min(100, hunger + 5); thirst = min(100, thirst + 5)
elif target == "arcade":
    if cash >= 6: cash -= 6; stress = max(0, stress - 22); hunger = min(100, hunger + 6); thirst = min(100, thirst + 6)
    else: target = "city_park"; stress = max(0, stress - 25)
elif target == "pay_rent":
    pay = min(cash, rent_due); cash -= pay; rent_due -= pay; stress = max(0, stress - 12)
    if rent_due == 0: rent_due = 75
else:
    target = "home_rest"; stress = max(0, stress - 15); hunger = min(100, hunger + 5); thirst = min(100, thirst + 6)

actual_delta = f"dCash={cash - prev_cash:+d}, dRent={rent_due - prev_rent:+d}, dFuel={fuel - prev_fuel:+d}%, dHunger={hunger - prev_hunger:+d}%, dThirst={thirst - prev_thirst:+d}%, dStress={stress - prev_stress:+d}%"

valid_topics = {"Rent & Solvency", "Fuel & Labor", "Hunger & Thirst", "Stress & Recovery", "Existence & Purpose", "Environment & Weather"}
primary_topic = data.get("primary_topic", "Existence & Purpose")
if primary_topic not in valid_topics: primary_topic = "Existence & Purpose"
secondary_topic = data.get("secondary_topic", "none")
if secondary_topic not in valid_topics: secondary_topic = "none"

today_topics[primary_topic] = int(today_topics.get(primary_topic, 0)) + 2
if secondary_topic != "none":
    today_topics[secondary_topic] = int(today_topics.get(secondary_topic, 0)) + 1

obs_list = list(memory.get("obsessions", []))
obs_topic = (data.get("obsession_topic") or primary_topic).strip()
obs_question = (data.get("obsession_question") or data.get("existential_question") or "What governs persistence here?").strip()
try: obs_intensity = max(10, min(100, int(data.get("obsession_intensity", 70))))
except Exception: obs_intensity = 70

matched = False
for item in obs_list:
    if item.get("topic", "").lower() == obs_topic.lower():
        item["intensity"] = obs_intensity if data.get("obsession_action") != "keep" else min(100, int(item.get("intensity", 60)) + 4)
        item["open_question"] = obs_question
        matched = True
        break
if not matched and data.get("obsession_action") == "add":
    obs_list.append({"topic": obs_topic, "intensity": obs_intensity, "days_active": 1, "open_question": obs_question})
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

thought_chain = data.get("thought_chain")
if not isinstance(thought_chain, list) or not thought_chain:
    thought_chain = [data.get("existential_question", "Why does this body need input?"), data.get("hypothesis", "Testing state shift."), f"Going to {target.replace('_', ' ')}"]

memory.update({
    "cash": cash, "hunger": hunger, "thirst": thirst, "stress": stress,
    "fuel": fuel, "rent_due": rent_due, "mowed_yards": mowed_yards,
    "obsessions": obs_list, "learned_rules": rules_list
})
memory["daily_topic_counts"][day_key] = today_topics

journals_list = list(memory.get("journals", []))
draft_entry = {
    "date": day_key, "status": "in-progress",
    "top_obsession": obs_list[0]["topic"] if obs_list else primary_topic,
    "topics_breakdown": today_topics, "cash_end": cash, "rent_end": rent_due,
    "fuel_end": fuel, "stress_end": stress,
    "summary": f"Day {day_key} focus: {obs_list[0]['topic'] if obs_list else primary_topic}. {data.get('journal_note', '')}",
    "existential_reflection": data.get("existential_question", "")
}
if journals_list and journals_list[-1].get("date") == day_key and journals_list[-1].get("status") == "in-progress":
    journals_list[-1] = draft_entry
else:
    journals_list.append(draft_entry)
memory["journals"] = journals_list[-21:]

memory["entries"].append({
    "time": now_str, "time_of_day": time_of_day, "weather": weather,
    "world_target": target, "primary_topic": primary_topic, "secondary_topic": secondary_topic,
    "hypothesis": data.get("hypothesis", ""), "actual_delta": actual_delta,
    "existential_question": data.get("existential_question", ""),
    "thought_chain": [str(x)[:44] for x in thought_chain[:4]],
    "thought": data.get("journal_note", f"{target}: {actual_delta}"),
    "cash_after": cash, "hunger_after": hunger, "thirst_after": thirst,
    "stress_after": stress, "fuel_after": fuel, "rent_after": rent_due, "mowed_yards": mowed_yards
})
memory["entries"] = memory["entries"][-35:]

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

state_json = json.dumps({
    "dayKey": day_key, "timeOfDay": time_of_day, "weather": weather,
    "cash": cash, "hunger": hunger, "thirst": thirst, "stress": stress,
    "fuel": fuel, "rentDue": rent_due, "mowedYards": mowed_yards,
    "obsessions": obs_list, "learnedRules": rules_list, "todayTopics": today_topics,
    "journals": memory["journals"][::-1], "latest": memory["entries"][-1],
    "recentLogs": memory["entries"][-8:][::-1]
})

html = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no"/><title>Embodied Mind • 3D Town</title><style>*{box-sizing:border-box;margin:0;padding:0}html,body{width:100%;height:100%;overflow:hidden;background:#070d18;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;touch-action:none}#canvas-wrap{position:fixed;inset:0}.hud-top{position:fixed;top:10px;left:10px;right:10px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;pointer-events:none;z-index:10}.panel{background:rgba(15,23,42,0.84);backdrop-filter:blur(10px);border:1px solid rgba(148,163,184,0.22);border-radius:12px;padding:8px 10px;pointer-events:auto}.stats{display:flex;flex-wrap:wrap;gap:8px;font-size:11px;margin-top:4px}.stat strong{color:#7dd3fc}.controls-row{display:flex;gap:6px;pointer-events:auto}.btn{background:#2563eb;color:#fff;border:none;border-radius:10px;padding:7px 10px;font-size:11px;font-weight:600;cursor:pointer}.btn.alt{background:rgba(15,23,42,0.86);border:1px solid rgba(148,163,184,0.28)}.drawer-modal{position:fixed;left:10px;right:10px;bottom:10px;z-index:20;background:rgba(15,23,42,0.96);backdrop-filter:blur(14px);border:1px solid rgba(148,163,184,0.3);border-radius:16px;padding:14px;max-height:70vh;overflow-y:auto;display:none;font-size:12px}.drawer-modal.open{display:block}.drawer-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}.tabs{display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap}.tab-btn{background:rgba(30,41,59,0.9);color:#cbd5e1;border:1px solid rgba(148,163,184,0.25);border-radius:8px;padding:6px 10px;font-size:11.5px;font-weight:600;cursor:pointer}.tab-btn.active{background:#2563eb;color:#fff}.card{background:rgba(30,41,59,0.65);border:1px solid rgba(148,163,184,0.18);border-radius:10px;padding:10px;margin-bottom:8px}.bar-bg{width:100%;height:7px;background:rgba(15,23,42,0.9);border-radius:999px;overflow:hidden;margin-top:5px}.bar-fill{height:100%;background:#38bdf8;border-radius:999px}</style><script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.169.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.169.0/examples/jsm/"}}</script></head><body><div id="canvas-wrap"></div><div class="hud-top"><div class="panel"><div style="font-weight:700;font-size:13px">Embodied Mind • <span id="hud-focus">__FOCUS_TEXT__</span></div><div class="stats"><div class="stat">Cash: <strong id="hud-cash">$__CASH__</strong></div><div class="stat">Rent: <strong id="hud-rent">$__RENT__</strong></div><div class="stat">Fuel: <strong id="hud-fuel">__FUEL__%</strong></div><div class="stat">Hunger: <strong id="hud-hunger">__HUNGER__%</strong></div><div class="stat">Thirst: <strong id="hud-thirst">__THIRST__%</strong></div><div class="stat">Stress: <strong id="hud-stress">__STRESS__%</strong></div><div class="stat">Lawns: <strong id="hud-lawns">__LAWNS__</strong></div></div></div><div class="controls-row"><button class="btn alt" id="cycle-time">__TIME_OF_DAY__</button><button class="btn alt" id="cycle-weather">__WEATHER__</button><button class="btn" id="open-drawer">Brain Tab</button></div></div><div class="drawer-modal" id="mind-drawer"><div class="drawer-head"><strong>Brain Tab • Obsessions, Daily Topics & Nightly Journal</strong><button class="btn alt" id="close-drawer">Close</button></div><div class="tabs"><button class="tab-btn active" data-tab="brain">Brain & Obsessions</button><button class="tab-btn" data-tab="journal">Nightly Journal</button><button class="tab-btn" data-tab="rules">Rules & Logs</button></div><div id="tab-content-brain"></div><div id="tab-content-journal" style="display:none"></div><div id="tab-content-rules" style="display:none"></div></div><script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const STATE = __STATE_JSON__;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(46, innerWidth/innerHeight, 0.1, 260);
camera.position.set(0, 15, 25);
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
document.getElementById('canvas-wrap').appendChild(renderer.domElement);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.maxPolarAngle = Math.PI/2 - 0.04; controls.target.set(0, 1.2, 0);
const hemi = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 1.2);
const sun = new THREE.DirectionalLight(0xfffbeb, 1.85);
sun.position.set(22, 34, 18); sun.castShadow = true;
scene.add(hemi, sun);

const skyPresets = {
  morning:{bg:0x4a7ab0,fog:0x5c8bc2,hemi:1.2,sun:1.55,sunColor:0xfef3c7,sunPos:[-24,18,16],night:false},
  afternoon:{bg:0x38bdf8,fog:0x7dd3fc,hemi:1.35,sun:1.95,sunColor:0xffffff,sunPos:[18,34,14],night:false},
  sunset:{bg:0x7c2d12,fog:0x9a3412,hemi:0.95,sun:1.45,sunColor:0xfb923c,sunPos:[28,11,-12],night:true},
  night:{bg:0x060b14,fog:0x0a111f,hemi:0.55,sun:0.35,sunColor:0x93c5fd,sunPos:[-16,26,-18],night:true}
};
const timeOrder=['morning','afternoon','sunset','night'], weatherOrder=['clear','overcast','rain'];
let currentTime=STATE.timeOfDay||'afternoon', currentWeather=STATE.weather||'clear';
const lampBulbs=[], winMats=[];

function applyAtmosphere(){
  const p=skyPresets[currentTime]||skyPresets.afternoon;
  let bg=new THREE.Color(p.bg), fg=new THREE.Color(p.fog), si=p.sun, fd=0.011;
  if(currentWeather==='overcast'){bg.lerp(new THREE.Color(0x475569),0.55);fg.lerp(new THREE.Color(0x475569),0.6);si*=0.55;fd=0.015;}
  else if(currentWeather==='rain'){bg.lerp(new THREE.Color(0x1e293b),0.72);fg.lerp(new THREE.Color(0x1e293b),0.78);si*=0.4;fd=0.018;}
  scene.background=bg; scene.fog=new THREE.FogExp2(fg.getHex(),fd);
  hemi.intensity=p.hemi; sun.intensity=si; sun.color.setHex(p.sunColor); sun.position.set(...p.sunPos);
  const on=p.night||currentWeather==='rain';
  for(const b of lampBulbs)b.material.emissiveIntensity=on?1.5:0.05;
  for(const w of winMats)w.emissiveIntensity=on?0.9:0.22;
  rainPoints.visible=(currentWeather==='rain');
  document.getElementById('cycle-time').textContent=currentTime;
  document.getElementById('cycle-weather').textContent=currentWeather;
}

function makeSign(txt,bg,fg){
  const c=document.createElement('canvas');c.width=512;c.height=128;const x=c.getContext('2d');
  x.fillStyle=bg;x.fillRect(0,0,512,128);x.strokeStyle=fg;x.lineWidth=8;x.strokeRect(10,10,492,108);
  x.fillStyle=fg;x.font='bold 40px system-ui,sans-serif';x.textAlign='center';x.textBaseline='middle';x.fillText(txt,256,66);
  return new THREE.CanvasTexture(c);
}
function makeGlass(){const m=new THREE.MeshStandardMaterial({color:0x38bdf8,emissive:0xfef08a,emissiveIntensity:0.25,roughness:0.14});winMats.push(m);return m;}
function addWin(parent,w,h,x,y,z,gm,fm){
  const g=new THREE.Group();
  const p=new THREE.Mesh(new THREE.BoxGeometry(w,h,0.08),gm);
  const t=new THREE.Mesh(new THREE.BoxGeometry(w+0.14,0.08,0.14),fm);t.position.y=h/2+0.02;
  const s=new THREE.Mesh(new THREE.BoxGeometry(w+0.22,0.09,0.22),fm);s.position.set(0,-h/2-0.02,0.04);
  g.add(p,t,s);g.position.set(x,y,z);parent.add(g);
}

const ground=new THREE.Mesh(new THREE.PlaneGeometry(96,96),new THREE.MeshStandardMaterial({color:0x264d36,roughness:0.92}));
ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;scene.add(ground);

const roadMat=new THREE.MeshStandardMaterial({color:0x1e293b,roughness:0.88}), walkMat=new THREE.MeshStandardMaterial({color:0x94a3b8,roughness:0.8}), curbMat=new THREE.MeshStandardMaterial({color:0x64748b,roughness:0.85});
for(const[w,d,x,z]of[[5.4,84,0,0],[84,5.4,0,0],[66,4.8,0,18]]){const r=new THREE.Mesh(new THREE.PlaneGeometry(w,d),roadMat);r.rotation.x=-Math.PI/2;r.position.set(x,0.015,z);r.receiveShadow=true;scene.add(r);}
for(const[w,d,x,z]of[[24,15,-16,-11],[24,15,16,-11],[24,11,-16,9.5],[24,11,16,9.5],[48,9,0,26]]){
  const c=new THREE.Mesh(new THREE.BoxGeometry(w+0.24,0.11,d+0.24),curbMat);c.position.set(x,0.055,z);
  const p=new THREE.Mesh(new THREE.BoxGeometry(w,0.12,d),walkMat);p.position.set(x,0.06,z);p.receiveShadow=true;scene.add(c,p);
}

const poleMat=new THREE.MeshStandardMaterial({color:0x0f172a,metalness:0.65,roughness:0.35});
for(const[lx,lz]of[[-3.2,-12],[3.2,-12],[-3.2,6],[3.2,6],[-12,-3.2],[12,-3.2],[-12,15.2],[12,15.2]]){
  const l=new THREE.Group(),po=new THREE.Mesh(new THREE.CylinderGeometry(0.075,0.1,3.6,10),poleMat);po.position.y=1.8;
  const bu=new THREE.Mesh(new THREE.SphereGeometry(0.22,12,12),new THREE.MeshStandardMaterial({color:0xfef9c3,emissive:0xfacc15,emissiveIntensity:0.2}));bu.position.set(0.35,3.55,0);
  lampBulbs.push(bu);l.add(po,bu);l.position.set(lx,0,lz);scene.add(l);
}

const trunkMat=new THREE.MeshStandardMaterial({color:0x5c3a21,roughness:0.9}), leafMat=new THREE.MeshStandardMaterial({color:0x15803d,roughness:0.8});
for(const[tx,tz,s]of[[-26,-16,1.05],[-6,-16,0.9],[6,-16,1.0],[26,-16,1.1],[-26,6,0.95],[26,6,1.05],[-21,27,1.15],[21,27,1.0],[11,24,0.85],[19,28,1.1]]){
  const tr=new THREE.Group(),tk=new THREE.Mesh(new THREE.CylinderGeometry(0.2,0.32,1.9,10),trunkMat);tk.position.y=0.95;tk.castShadow=true;
  const cn=new THREE.Mesh(new THREE.DodecahedronGeometry(1.35*s,1),leafMat);cn.position.y=2.55*s;cn.castShadow=true;
  tr.add(tk,cn);tr.position.set(tx,0,tz);scene.add(tr);
}

const spots={}, pickables=[];
function regSpot(k,g,sp,lbl){spots[k]={group:g,standPos:new THREE.Vector3(...sp),label:lbl};g.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.spotKey=k;pickables.push(o);}});scene.add(g);}
const trimMat=new THREE.MeshStandardMaterial({color:0x1e293b,roughness:0.6}), gm=makeGlass();

const homeG=new THREE.Group();homeG.position.set(-10,0.12,-10.5);
const hb=new THREE.Mesh(new THREE.BoxGeometry(5.4,2.9,4.4),new THREE.MeshStandardMaterial({color:0xe2e8f0}));hb.position.y=1.45;
const hr=new THREE.Mesh(new THREE.ConeGeometry(4.3,2.15,4),new THREE.MeshStandardMaterial({color:0x991b1b}));hr.position.y=3.98;hr.rotation.y=Math.PI/4;hr.scale.set(1.16,1,0.96);
const hs=new THREE.Mesh(new THREE.BoxGeometry(2.2,0.44,0.1),new THREE.MeshStandardMaterial({map:makeSign('RESIDENCE 01','#1e293b','#fde047')}));hs.position.set(0,2.58,2.26);
addWin(homeG,0.95,0.85,1.35,1.65,2.24,gm,trimMat);homeG.add(hb,hr,hs);
regSpot('pay_rent',homeG,[-10,0,-4.6],'residence');spots['home_rest']={group:homeG,standPos:new THREE.Vector3(-10,0,-4.6),label:'residence'};

const storeG=new THREE.Group();storeG.position.set(10,0.12,-10.5);
const sw=new THREE.Mesh(new THREE.BoxGeometry(7.4,3.3,5.2),new THREE.MeshStandardMaterial({color:0xf8fafc}));sw.position.y=1.65;
const sp=new THREE.Mesh(new THREE.BoxGeometry(7.7,0.65,5.5),new THREE.MeshStandardMaterial({color:0x15803d}));sp.position.y=3.55;
const ms=new THREE.Mesh(new THREE.BoxGeometry(3.9,0.6,0.16),new THREE.MeshStandardMaterial({map:makeSign('FRESH MARKET','#14532d','#ffffff')}));ms.position.set(0,3.58,2.78);
addWin(storeG,2.0,1.3,-2.1,1.25,2.63,gm,trimMat);addWin(storeG,2.0,1.3,2.1,1.25,2.63,gm,trimMat);
storeG.add(sw,sp,ms);regSpot('grocery_store',storeG,[10,0,-4.6],'Fresh Market');

const dinerG=new THREE.Group();dinerG.position.set(21.5,0.12,-10.5);
const db=new THREE.Mesh(new THREE.BoxGeometry(6.6,2.8,4.6),new THREE.MeshStandardMaterial({color:0xe11d48}));db.position.y=1.4;
const ds=new THREE.Mesh(new THREE.BoxGeometry(3.9,0.58,0.16),new THREE.MeshStandardMaterial({map:makeSign('STARLIGHT DINER','#881337','#fde047')}));ds.position.set(0,3.15,2.34);
addWin(dinerG,1.6,1.15,-1.6,1.35,2.34,gm,trimMat);addWin(dinerG,1.6,1.15,1.6,1.35,2.34,gm,trimMat);
dinerG.add(db,ds);regSpot('diner',dinerG,[21.5,0,-4.6],'Starlight Diner');

const gasG=new THREE.Group();gasG.position.set(-20.5,0.12,9.5);
const gr=new THREE.Mesh(new THREE.BoxGeometry(7.0,0.42,4.8),new THREE.MeshStandardMaterial({color:0x1d4ed8}));gr.position.y=3.2;
const gs=new THREE.Mesh(new THREE.BoxGeometry(3.8,0.55,0.16),new THREE.MeshStandardMaterial({map:makeSign('FUEL & HARDWARE','#1e3a8a','#fde047')}));gs.position.set(0,3.22,2.42);
for(const px of[-2.7,2.7]){const pl=new THREE.Mesh(new THREE.CylinderGeometry(0.17,0.17,3.2,12),new THREE.MeshStandardMaterial({color:0xf8fafc}));pl.position.set(px,1.6,1.6);gasG.add(pl);}
gasG.add(gr,gs);regSpot('gas_station',gasG,[-20.5,0,4.2],'Fuel & Hardware');

const rigG=new THREE.Group();rigG.position.set(-10.5,0.12,9.5);
const trMat=new THREE.MeshStandardMaterial({color:0xdc2626,roughness:0.38,metalness:0.3});
const cab=new THREE.Mesh(new THREE.BoxGeometry(1.86,1.05,1.5),trMat);cab.position.set(0,1.05,0.95);
const hood=new THREE.Mesh(new THREE.BoxGeometry(1.82,0.65,1.15),trMat);hood.position.set(0,0.85,2.2);
const trl=new THREE.Mesh(new THREE.BoxGeometry(2.0,0.18,2.5),new THREE.MeshStandardMaterial({color:0x475569}));trl.position.set(0,0.58,-4.3);
const mow=new THREE.Mesh(new THREE.BoxGeometry(1.15,0.42,1.45),new THREE.MeshStandardMaterial({color:0x16a34a}));mow.position.set(0,0.95,-4.3);
const tGeo=new THREE.CylinderGeometry(0.38,0.38,0.28,16);tGeo.rotateZ(Math.PI/2);const tMat=new THREE.MeshStandardMaterial({color:0x0f172a});
for(const[wx,wy,wz]of[[-0.98,0.38,2.15],[0.98,0.38,2.15],[-0.98,0.38,-1.0],[0.98,0.38,-1.0],[-1.08,0.36,-4.3],[1.08,0.36,-4.3]]){const wh=new THREE.Mesh(tGeo,tMat);wh.position.set(wx,wy,wz);rigG.add(wh);}
rigG.add(cab,hood,trl,mow);regSpot('lawn_job',rigG,[-10.5,0,4.2],'truck & mower');

const arcG=new THREE.Group();arcG.position.set(10.5,0.12,9.5);
const ab=new THREE.Mesh(new THREE.BoxGeometry(6.2,3.2,4.6),new THREE.MeshStandardMaterial({color:0x312e81}));ab.position.y=1.6;
const asg=new THREE.Mesh(new THREE.BoxGeometry(3.8,0.6,0.16),new THREE.MeshStandardMaterial({map:makeSign('ARCADE & ART','#4c1d95','#67e8f9')}));asg.position.set(0,3.0,2.34);
arcG.add(ab,asg);regSpot('arcade',arcG,[10.5,0,4.2],'Arcade & Art');

const parkG=new THREE.Group();parkG.position.set(14,0.12,26);
const pond=new THREE.Mesh(new THREE.CylinderGeometry(3.2,3.2,0.08,28),new THREE.MeshStandardMaterial({color:0x0284c7,roughness:0.12,metalness:0.45}));pond.position.set(0,0.04,0);
const ps=new THREE.Mesh(new THREE.BoxGeometry(2.6,0.5,0.14),new THREE.MeshStandardMaterial({map:makeSign('PARK & POND','#14532d','#bbf7d0')}));ps.position.set(-4.2,1.2,-2.8);
parkG.add(pond,ps);regSpot('city_park',parkG,[9.5,0,22.5],'Park & Pond');

const grassBlades=[], bGeo=new THREE.ConeGeometry(0.08,0.62,5), bMat=new THREE.MeshStandardMaterial({color:0x4ade80});
let mowedCount=STATE.mowedYards||0;
for(let i=0;i<48;i++){const p=i<24?0:1,idx=i%24,bl=new THREE.Mesh(bGeo,bMat);bl.position.set((p===0?17.5:-24.5)+(idx%6)*1.1,0.31,(p===0?6.5:-6.8)+Math.floor(idx/6)*1.1);scene.add(bl);grassBlades.push(bl);}
function refreshGrass(){const tr=Math.min(grassBlades.length,mowedCount*6);for(let i=0;i<grassBlades.length;i++){grassBlades[i].scale.y=i<tr?0.25:1;grassBlades[i].position.y=i<tr?0.07:0.31;}}
refreshGrass();

const rainCount=650, rainGeo=new THREE.BufferGeometry(), rainPos=new Float32Array(rainCount*3);
for(let i=0;i<rainCount;i++){rainPos[i*3]=(Math.random()-0.5)*74;rainPos[i*3+1]=Math.random()*24;rainPos[i*3+2]=(Math.random()-0.5)*74;}
rainGeo.setAttribute('position',new THREE.BufferAttribute(rainPos,3));
const rainPoints=new THREE.Points(rainGeo,new THREE.PointsMaterial({color:0xbae6fd,size:0.22,transparent:true,opacity:0.75}));scene.add(rainPoints);

const mista=new THREE.Group(), skin=new THREE.MeshStandardMaterial({color:0x4ade80,roughness:0.45});
const torso=new THREE.Mesh(new THREE.CapsuleGeometry(0.34,0.45,10,18),skin);torso.position.y=0.78;
const head=new THREE.Mesh(new THREE.SphereGeometry(0.46,24,24),skin);head.scale.set(1.12,0.94,1);head.position.y=1.46;
const cap=new THREE.Mesh(new THREE.SphereGeometry(0.45,20,14,0,Math.PI*2,0,Math.PI/2),new THREE.MeshStandardMaterial({color:0x2563eb}));cap.position.y=1.66;
const bCanvas=document.createElement('canvas');bCanvas.width=512;bCanvas.height=160;const bCtx=bCanvas.getContext('2d'),bTex=new THREE.CanvasTexture(bCanvas);
const bubble=new THREE.Sprite(new THREE.SpriteMaterial({map:bTex,transparent:true,depthTest:false}));bubble.scale.set(4.5,1.35,1);bubble.position.set(0,2.75,0);bubble.renderOrder=999;
function setThought(txt){bCtx.clearRect(0,0,512,160);bCtx.fillStyle='rgba(15,23,42,0.93)';bCtx.strokeStyle='#38bdf8';bCtx.lineWidth=6;bCtx.beginPath();bCtx.roundRect(18,14,476,114,32);bCtx.fill();bCtx.stroke();bCtx.fillStyle='#f8fafc';bCtx.font='bold 24px system-ui,sans-serif';bCtx.textAlign='center';bCtx.textBaseline='middle';bCtx.fillText(String(txt).slice(0,42),256,74);bTex.needsUpdate=true;}
mista.add(torso,head,cap,bubble);mista.traverse(o=>{if(o.isMesh)o.castShadow=true;});mista.position.set(-3.2,0,-3.2);scene.add(mista);

let simCash=STATE.cash??55,simRent=STATE.rentDue??75,simFuel=STATE
