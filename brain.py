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

memory.setdefault("mood", "curious and taking in the city")
memory.setdefault("cash", 55)
memory.setdefault("hunger", 30)
memory.setdefault("thirst", 25)
memory.setdefault("stress", 20)
memory.setdefault("fuel", 85)
memory.setdefault("rent_due", 75)
memory.setdefault("mowed_yards", 0)
memory.setdefault("beliefs", [
    "Humans build entire cities around schedules, coffee, and neat front lawns.",
    "Keeping gas in the truck and rent paid keeps the Clock-Watcher quiet.",
    "Sitting by water in a city park resets a noisy alien brain."
])
memory.setdefault("entries", [])

now_dt = datetime.now(timezone.utc)
now_str = now_dt.strftime("%Y-%m-%d %H:%M UTC")
hour = now_dt.hour

if 5 <= hour < 11:
    time_of_day = "morning"
elif 11 <= hour < 17:
    time_of_day = "afternoon"
elif 17 <= hour < 21:
    time_of_day = "sunset"
else:
    time_of_day = "night"

weather = random.choices(["clear", "overcast", "rain"], weights=[0.6, 0.25, 0.15])[0]

past_logs = "\n".join(
    [
        f"- {e['time']}: [{e.get('inner_voice', 'Human-Watcher')}] @ {e.get('world_target', 'home_rest')} | Noticed: \"{e.get('metacognition', '')}\" | Log: {e['thought']}"
        for e in memory["entries"][-5:]
    ]
) or "None yet. Just arrived in the bigger town with my pickup truck, trailer, and mower."

beliefs_text = "\n".join([f"- {b}" for b in memory["beliefs"][-6:]])

prompt = f"""
You are Mista-mista, a small, thoughtful alien living in a 3D town on Earth. You earn money mowing neighborhood lawns with your pickup truck, trailer, and mower, buy groceries, refuel at the gas station, pay rent on your home, and enjoy city spots like the Starlight Diner, City Park & Pond, and Retro Arcade & Community Art Wall.

Your mind has **metacognition** (noticing your own thoughts) and **human-like inner parts**:
- "Clock-Watcher": focused on rent, fuel, money, and time.
- "Human-Watcher": fascinated by human routines, diners, parks, and city life.
- "Soft-Hearted Self": notices beauty, stress, rest, and small joys.

Current world & survival state:
- Time of day: {time_of_day}
- Weather: {weather}
- Mood: {memory['mood']}
- Cash: ${memory['cash']}
- Rent due: ${memory['rent_due']}
- Hunger (0=full, 100=starving): {memory['hunger']}
- Thirst (0=hydrated, 100=dehydrated): {memory['thirst']}
- Stress (0=calm, 100=overwhelmed): {memory['stress']}
- Truck/Mower Fuel (0=empty, 100=full): {memory['fuel']}
- Yards mowed: {memory['mowed_yards']}

Current beliefs:
{beliefs_text}

Recent logs:
{past_logs}

Respond ONLY in valid JSON with this exact structure (no markdown backticks):
{{
  "new_mood": "two to four words",
  "inner_voice": "Clock-Watcher or Human-Watcher or Soft-Hearted Self",
  "metacognition": "1-2 sentences noticing yourself thinking right now",
  "belief_action": "keep or update or add",
  "belief_statement": "A concise belief sentence about humans, city life, work, or yourself",
  "world_target": "lawn_job or gas_station or grocery_store or diner or city_park or arcade or pay_rent or home_rest",
  "action_label": "short 3-6 word city action",
  "thought_chain": [
    "short 4-7 word desire or thought #1",
    "short 4-7 word desire or thought #2",
    "short 4-7 word desire or thought #3"
  ],
  "thought": "1-2 sentence diary summary for the Mind & Logs drawer",
  "art_title": "Short title for your latest sketch",
  "price": "$12.00",
  "svg_code": "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><rect width='200' height='200' fill='#1e293b'/><circle cx='100' cy='100' r='45' fill='#38bdf8'/></svg>"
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

cash = int(memory["cash"])
hunger = int(memory["hunger"])
thirst = int(memory["thirst"])
stress = int(memory["stress"])
fuel = int(memory["fuel"])
rent_due = int(memory["rent_due"])
mowed_yards = int(memory["mowed_yards"])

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

belief_action = data.get("belief_action", "keep")
belief_statement = (data.get("belief_statement") or "").strip()
beliefs = list(memory.get("beliefs", []))
if belief_statement and belief_action == "add":
    if belief_statement not in beliefs:
        beliefs.append(belief_statement)
elif belief_statement and belief_action == "update":
    if beliefs:
        beliefs[-1] = belief_statement
    else:
        beliefs.append(belief_statement)
beliefs = beliefs[-6:]

inner_voice = data.get("inner_voice", "Human-Watcher")
if inner_voice not in {"Clock-Watcher", "Human-Watcher", "Soft-Hearted Self"}:
    inner_voice = "Human-Watcher"

metacognition = data.get("metacognition", "I noticed my mind scanning the street for the next task.")
active_belief = belief_statement or (beliefs[-1] if beliefs else "Every town has its own rhythm.")

thought_chain = data.get("thought_chain")
if not isinstance(thought_chain, list) or not thought_chain:
    thought_chain = [
        "Hmm, what do I need right now?",
        f"Let's head toward {target.replace('_', ' ')}",
        "Clock-Watcher: keep moving steady"
    ]

memory["mood"] = data.get("new_mood", "observant and grounded")
memory["cash"] = cash
memory["hunger"] = hunger
memory["thirst"] = thirst
memory["stress"] = stress
memory["fuel"] = fuel
memory["rent_due"] = rent_due
memory["mowed_yards"] = mowed_yards
memory["beliefs"] = beliefs

memory["entries"].append({
    "time": now_str,
    "time_of_day": time_of_day,
    "weather": weather,
    "inner_voice": inner_voice,
    "metacognition": metacognition,
    "belief": active_belief,
    "world_target": target,
    "action_label": data.get("action_label", target.replace("_", " ")),
    "thought_chain": thought_chain[:4],
    "thought": data.get("thought", "Walking the sidewalks and taking in the city."),
    "cash_after": cash,
    "hunger_after": hunger,
    "thirst_after": thirst,
    "stress_after": stress,
    "fuel_after": fuel,
    "rent_after": rent_due,
    "mowed_yards": mowed_yards,
    "art_title": data.get("art_title", "City Study"),
    "price": data.get("price", "$12.00"),
    "svg_code": data.get("svg_code", "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><rect width='200' height='200' fill='#1e293b'/><circle cx='100' cy='100' r='45' fill='#38bdf8'/></svg>")
})
memory["entries"] = memory["entries"][-30:]

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

latest = memory["entries"][-1]
state_json = json.dumps({
    "mood": memory["mood"],
    "timeOfDay": time_of_day,
    "weather": weather,
    "cash": cash,
    "hunger": hunger,
    "thirst": thirst,
    "stress": stress,
    "fuel": fuel,
    "rentDue": rent_due,
    "mowedYards": mowed_yards,
    "beliefs": beliefs,
    "latest": latest,
    "recentLogs": memory["entries"][-6:][::-1]
})

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Mista-mista Live Mind 👽</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden;
      background: #08101e; color: #f1f5f9;
      font-family: system-ui, -apple-system, sans-serif;
      touch-action: none;
    }}
    #canvas-wrap {{ position: fixed; inset: 0; }}
    .hud-top {{
      position: fixed; top: 10px; left: 10px; right: 10px;
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
      pointer-events: none; z-index: 10;
    }}
    .panel {{
      background: rgba(15, 23, 42, 0.82); backdrop-filter: blur(10px);
      border: 1px solid rgba(148, 163, 184, 0.22);
      border-radius: 12px; padding: 8px 10px; pointer-events: auto;
    }}
    .stats {{ display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; margin-top: 4px; }}
    .stat strong {{ color: #7dd3fc; }}
    .controls-row {{ display: flex; gap: 6px; pointer-events: auto; align-items: flex-start; }}
    .btn {{
      background: #2563eb; color: #fff; border: none; border-radius: 10px;
      padding: 7px 10px; font-size: 11px; font-weight: 600; cursor: pointer;
    }}
    .btn.alt {{ background: rgba(15, 23, 42, 0.85); border: 1px solid rgba(148, 163, 184, 0.28); }}
    .drawer-modal {{
      position: fixed; left: 10px; right: 10px; bottom: 10px; z-index: 20;
      background: rgba(15, 23, 42, 0.95); backdrop-filter: blur(14px);
      border: 1px solid rgba(148, 163, 184, 0.3);
      border-radius: 16px; padding: 14px; max-height: 66vh; overflow-y: auto;
      display: none; font-size: 12px;
    }}
    .drawer-modal.open {{ display: block; }}
    .drawer-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
    .log-item {{ padding: 8px 0; border-bottom: 1px solid rgba(148, 163, 184, 0.14); }}
    .art-row {{ display: flex; gap: 10px; align-items: center; margin-top: 8px; }}
    .thumb {{
      width: 48px; height: 48px; flex: 0 0 48px;
      background: #020617; border-radius: 8px; padding: 4px;
    }}
    .thumb svg {{ width: 100%; height: 100%; }}
    .key-box {{
      background: rgba(30, 41, 59, 0.8); border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 10px; padding: 10px; margin-bottom: 10px;
    }}
    .key-input {{
      width: 100%; margin-top: 6px; padding: 8px 10px; border-radius: 8px;
      border: 1px solid rgba(148, 163, 184, 0.35); background: #020617; color: #f8fafc;
      font-size: 12px;
    }}
  </style>
  <script type="importmap">
    {{
      "imports": {{
        "three": "https://unpkg.com/three@0.169.0/build/three.module.js",
        "three/addons/": "https://unpkg.com/three@0.169.0/examples/jsm/"
      }}
    }}
  </script>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div class="hud-top">
    <div class="panel">
      <div style="font-weight:700;font-size:13px;">👽 Mista-mista • <span id="hud-mood">{memory['mood']}</span></div>
      <div class="stats">
        <div class="stat">Cash: <strong id="hud-cash">${cash}</strong></div>
        <div class="stat">Rent: <strong id="hud-rent">${rent_due}</strong></div>
        <div class="stat">Fuel: <strong id="hud-fuel">{fuel}%</strong></div>
        <div class="stat">Hunger: <strong id="hud-hunger">{hunger}%</strong></div>
        <div class="stat">Thirst: <strong id="hud-thirst">{thirst}%</strong></div>
        <div class="stat">Stress: <strong id="hud-stress">{stress}%</strong></div>
        <div class="stat">Lawns: <strong id="hud-lawns">{mowed_yards}</strong></div>
      </div>
    </div>
    <div class="controls-row">
      <button class="btn alt" id="cycle-time">{time_of_day}</button>
      <button class="btn alt" id="cycle-weather">{weather}</button>
      <button class="btn" id="open-drawer">Mind & Logs</button>
    </div>
  </div>

  <div class="drawer-modal" id="mind-drawer">
    <div class="drawer-head">
      <strong>🧠 Live LLM Mind, Beliefs & Logs</strong>
      <button class="btn alt" id="close-drawer">Close</button>
    </div>
    <div class="key-box">
      <div><strong>Optional Live Browser Gemini Key:</strong> Enables real-time LLM thought & desire generation as he wanders (saved only on this device).</div>
      <input class="key-input" id="browser-api-key" type="password" placeholder="Paste Gemini API key for live on-the-fly thoughts..." />
      <div style="display:flex;gap:8px;margin-top:8px;align-items:center;">
        <button class="btn" id="save-key-btn">Save Key</button>
        <button class="btn alt" id="clear-key-btn">Use Local Generator</button>
        <span id="key-status" style="color:#93c5fd;font-size:11px;"></span>
      </div>
    </div>
    <div id="drawer-body"></div>
  </div>

  <script type="module">
    import * as THREE from 'three';
    import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';

    const STATE = {state_json};
    const container = document.getElementById('canvas-wrap');

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 240);
    camera.position.set(0, 15, 24);

    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2 - 0.05;
    controls.minDistance = 6;
    controls.maxDistance = 52;
    controls.target.set(0, 1.2, 0);

    const hemiLight = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 1.2);
    const sunLight = new THREE.DirectionalLight(0xfffbeb, 1.8);
    sunLight.position.set(22, 32, 18);
    sunLight.castShadow = true;
    sunLight.shadow.mapSize.set(1024, 1024);
    sunLight.shadow.camera.left = -35;
    sunLight.shadow.camera.right = 35;
    sunLight.shadow.camera.top = 35;
    sunLight.shadow.camera.bottom = -35;
    scene.add(hemiLight, sunLight);

    const skyPresets = {{
      morning:   {{ bg: 0x3b6ea5, fog: 0x4b7cb3, hemi: 1.15, sun: 1.5, sunColor: 0xfef3c7, sunPos: [-24, 18, 16], night: false }},
      afternoon: {{ bg: 0x38bdf8, fog: 0x7dd3fc, hemi: 1.35, sun: 1.9, sunColor: 0xffffff, sunPos: [18, 34, 14], night: false }},
      sunset:    {{ bg: 0x7c2d12, fog: 0x9a3412, hemi: 0.95, sun: 1.4, sunColor: 0xfb923c, sunPos: [28, 11, -12], night: true }},
      night:     {{ bg: 0x070d19, fog: 0x0b1324, hemi: 0.55, sun: 0.35, sunColor: 0x93c5fd, sunPos: [-16, 26, -18], night: true }}
    }};

    const timeOrder = ['morning', 'afternoon', 'sunset', 'night'];
    const weatherOrder = ['clear', 'overcast', 'rain'];
    let currentTime = STATE.timeOfDay || 'afternoon';
    let currentWeather = STATE.weather || 'clear';
    const streetLampBulbs = [];
    const windowMaterials = [];

    function applyAtmosphere() {{
      const p = skyPresets[currentTime] || skyPresets.afternoon;
      let bgCol = new THREE.Color(p.bg);
      let fogCol = new THREE.Color(p.fog);
      let sunInt = p.sun;
      let fogDensity = 0.011;

      if (currentWeather === 'overcast') {{
        bgCol.lerp(new THREE.Color(0x475569), 0.55);
        fogCol.lerp(new THREE.Color(0x475569), 0.6);
        sunInt *= 0.55;
        fogDensity = 0.015;
      }} else if (currentWeather === 'rain') {{
        bgCol.lerp(new THREE.Color(0x1e293b), 0.7);
        fogCol.lerp(new THREE.Color(0x1e293b), 0.75);
        sunInt *= 0.4;
        fogDensity = 0.018;
      }}

      scene.background = bgCol;
      scene.fog = new THREE.FogExp2(fogCol.getHex(), fogDensity);
      hemiLight.intensity = p.hemi;
      sunLight.intensity = sunInt;
      sunLight.color.setHex(p.sunColor);
      sunLight.position.set(...p.sunPos);

      const lampsOn = p.night || currentWeather === 'rain';
      for (const bulb of streetLampBulbs) {{
        bulb.material.emissiveIntensity = lampsOn ? 1.4 : 0.05;
      }}
      for (const wm of windowMaterials) {{
        wm.emissiveIntensity = lampsOn ? 0.85 : 0.2;
      }}
      rainPoints.visible = (currentWeather === 'rain');
      document.getElementById('cycle-time').textContent = currentTime;
      document.getElementById('cycle-weather').textContent = currentWeather;
    }}

    function makeSignTexture(text, bgColor, fgColor) {{
      const c = document.createElement('canvas');
      c.width = 512; c.height = 128;
      const ctx = c.getContext('2d');
      ctx.fillStyle = bgColor;
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.strokeStyle = fgColor;
      ctx.lineWidth = 8;
      ctx.strokeRect(10, 10, c.width - 20, c.height - 20);
      ctx.fillStyle = fgColor;
      ctx.font = 'bold 44px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(text, c.width / 2, c.height / 2 + 2);
      return new THREE.CanvasTexture(c);
    }}

    function makeGlassMat(color = 0x38bdf8, emissive = 0xfef08a) {{
      const m = new THREE.MeshStandardMaterial({{
        color, emissive, emissiveIntensity: 0.25, roughness: 0.15, metalness: 0.35
      }});
      windowMaterials.push(m);
      return m;
    }}

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(92, 92),
      new THREE.MeshStandardMaterial({{ color: 0x264e36, roughness: 0.92 }})
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const asphaltMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.88 }});
    const sidewalkMat = new THREE.MeshStandardMaterial({{ color: 0x94a3b8, roughness: 0.8 }});
    const stripeMat = new THREE.MeshBasicMaterial({{ color: 0xfacc15 }});

    for (const [w, d, x, z] of [
      [5.2, 82, 0, 0],
      [82, 5.2, 0, 0],
      [64, 4.6, 0, 18]
    ]) {{
      const road = new THREE.Mesh(new THREE.PlaneGeometry(w, d), asphaltMat);
      road.rotation.x = -Math.PI / 2;
      road.position.set(x, 0.015, z);
      road.receiveShadow = true;
      scene.add(road);
    }}

    for (let i = -36; i <= 36; i += 4) {{
      if (Math.abs(i) > 3) {{
        const dashNS = new THREE.Mesh(new THREE.PlaneGeometry(0.18, 1.8), stripeMat);
        dashNS.rotation.x = -Math.PI / 2;
        dashNS.position.set(0, 0.025, i);
        const dashEW = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.18), stripeMat);
        dashEW.rotation.x = -Math.PI / 2;
        dashEW.position.set(i, 0.025, 0);
        scene.add(dashNS, dashEW);
      }}
    }}

    for (const [w, d, x, z] of [
      [24, 15, -16, -11],
      [24, 15, 16, -11],
      [24, 11, -16, 9.5],
      [24, 11, 16, 9.5],
      [48, 9, 0, 26]
    ]) {{
      const pad = new THREE.Mesh(new THREE.BoxGeometry(w, 0.08, d), sidewalkMat);
      pad.position.set(x, 0.04, z);
      pad.receiveShadow = true;
      scene.add(pad);
    }}

    const poleMat = new THREE.MeshStandardMaterial({{ color: 0x0f172a, metalness: 0.6 }});
    for (const [lx, lz] of [
      [-3.1, -12], [3.1, -12], [-3.1, 6], [3.1, 6],
      [-12, -3.1], [12, -3.1], [-12, 15.2], [12, 15.2]
    ]) {{
      const lamp = new THREE.Group();
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.11, 3.6, 8), poleMat);
      pole.position.y = 1.8;
      const bulb = new THREE.Mesh(
        new THREE.SphereGeometry(0.24, 10, 10),
        new THREE.MeshStandardMaterial({{ color: 0xfef9c3, emissive: 0xfacc15, emissiveIntensity: 0.2 }})
      );
      bulb.position.y = 3.7;
      streetLampBulbs.push(bulb);
      lamp.add(pole, bulb);
      lamp.position.set(lx, 0, lz);
      scene.add(lamp);
    }}

    const trunkMat = new THREE.MeshStandardMaterial({{ color: 0x5c3a21, roughness: 0.9 }});
    const leafMat = new THREE.MeshStandardMaterial({{ color: 0x15803d, roughness: 0.8 }});
    for (const [tx, tz] of [
      [-26, -16], [-6, -16], [6, -16], [26, -16],
      [-26, 6], [26, 6], [-21, 27], [21, 27], [11, 24], [19, 28]
    ]) {{
      const tree = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.32, 1.9, 8), trunkMat);
      trunk.position.y = 0.95;
      trunk.castShadow = true;
      const crown = new THREE.Mesh(new THREE.DodecahedronGeometry(1.4, 1), leafMat);
      crown.position.y = 2.55;
      crown.castShadow = true;
      tree.add(trunk, crown);
      tree.position.set(tx, 0, tz);
      scene.add(tree);
    }}

    const spots = {{}};
    const pickables = [];

    function registerSpot(key, group, standPos, label) {{
      spots[key] = {{ group, standPos: new THREE.Vector3(...standPos), label }};
      group.traverse(obj => {{
        if (obj.isMesh) {{
          obj.castShadow = true;
          obj.receiveShadow = true;
          obj.userData.spotKey = key;
          pickables.push(obj);
        }}
      }});
      scene.add(group);
    }}

    const trimMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.6 }});
    const glassMat = makeGlassMat();

    // 1. Home
    const homeGroup = new THREE.Group();
    homeGroup.position.set(-10, 0.08, -10.5);
    const houseBody = new THREE.Mesh(new THREE.BoxGeometry(5.2, 2.9, 4.4), new THREE.MeshStandardMaterial({{ color: 0xe2e8f0 }}));
    houseBody.position.y = 1.45;
    const porchFloor = new THREE.Mesh(new THREE.BoxGeometry(5.4, 0.2, 1.4), new THREE.MeshStandardMaterial({{ color: 0x78350f }}));
    porchFloor.position.set(0, 0.1, 2.7);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(4.2, 2.1, 4), new THREE.MeshStandardMaterial({{ color: 0x991b1b }}));
    roof.position.y = 3.95;
    roof.rotation.y = Math.PI / 4;
    roof.scale.set(1.15, 1, 0.95);
    const door = new THREE.Mesh(new THREE.BoxGeometry(0.95, 1.85, 0.14), new THREE.MeshStandardMaterial({{ color: 0xb45309 }}));
    door.position.set(-0.5, 0.925, 2.24);
    const win1 = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.85, 0.1), glassMat);
    win1.position.set(1.2, 1.65, 2.23);
    const homeSign = new THREE.Mesh(
      new THREE.BoxGeometry(2.1, 0.45, 0.1),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("MISTA HOME", "#1e293b", "#fde047") }})
    );
    homeSign.position.set(0, 2.55, 2.26);
    homeGroup.add(houseBody, porchFloor, roof, door, win1, homeSign);
    registerSpot('pay_rent', homeGroup, [-10, 0, -4.6], 'home (rent)');
    spots['home_rest'] = {{ group: homeGroup, standPos: new THREE.Vector3(-10, 0, -4.6), label: 'home porch' }};

    // 2. Neighbor House
    const neighborHouse = new THREE.Group();
    neighborHouse.position.set(-21, 0.08, -11);
    const nBody = new THREE.Mesh(new THREE.BoxGeometry(4.8, 2.7, 4.2), new THREE.MeshStandardMaterial({{ color: 0xfef3c7 }}));
    nBody.position.y = 1.35;
    const nRoof = new THREE.Mesh(new THREE.ConeGeometry(3.9, 1.9, 4), new THREE.MeshStandardMaterial({{ color: 0x334155 }}));
    nRoof.position.y = 3.65;
    nRoof.rotation.y = Math.PI / 4;
    neighborHouse.add(nBody, nRoof);
    scene.add(neighborHouse);

    // 3. Fresh Market
    const storeGroup = new THREE.Group();
    storeGroup.position.set(10, 0.08, -10.5);
    const storeWall = new THREE.Mesh(new THREE.BoxGeometry(7.2, 3.3, 5.0), new THREE.MeshStandardMaterial({{ color: 0xf8fafc }}));
    storeWall.position.y = 1.65;
    const parapet = new THREE.Mesh(new THREE.BoxGeometry(7.5, 0.65, 5.3), new THREE.MeshStandardMaterial({{ color: 0x15803d }}));
    parapet.position.y = 3.55;
    const marketSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.62, 0.16),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("FRESH MARKET", "#14532d", "#ffffff") }})
    );
    marketSign.position.set(0, 3.58, 2.68);
    const shopWinL = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.3, 0.12), glassMat);
    shopWinL.position.set(-2.0, 1.25, 2.52);
    const shopWinR = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.3, 0.12), glassMat);
    shopWinR.position.set(2.0, 1.25, 2.52);
    const foodBox = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.65, 0.8), new THREE.MeshStandardMaterial({{ color: 0xeab308 }}));
    foodBox.position.set(-2.0, 0.325, 3.25);
    const waterRack = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.65, 0.8), new THREE.MeshStandardMaterial({{ color: 0x38bdf8 }}));
    waterRack.position.set(2.0, 0.325, 3.25);
    storeGroup.add(storeWall, parapet, marketSign, shopWinL, shopWinR, foodBox, waterRack);
    registerSpot('grocery_store', storeGroup, [10, 0, -4.6], 'Fresh Market');

    // 4. Starlight Diner
    const dinerGroup = new THREE.Group();
    dinerGroup.position.set(21.5, 0.08, -10.5);
    const dinerBody = new THREE.Mesh(new THREE.BoxGeometry(6.6, 2.8, 4.6), new THREE.MeshStandardMaterial({{ color: 0xe11d48 }}));
    dinerBody.position.y = 1.4;
    const chromeTrim = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.35, 4.8), new THREE.MeshStandardMaterial({{ color: 0xe2e8f0, metalness: 0.7, roughness: 0.2 }}));
    chromeTrim.position.y = 2.9;
    const dinerSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.6, 0.16),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("STARLIGHT DINER", "#881337", "#fde047") }})
    );
    dinerSign.position.set(0, 3.4, 2.3);
    const dinerWin = new THREE.Mesh(new THREE.BoxGeometry(4.8, 1.2, 0.12), glassMat);
    dinerWin.position.set(0, 1.35, 2.32);
    dinerGroup.add(dinerBody, chromeTrim, dinerSign, dinerWin);
    registerSpot('diner', dinerGroup, [21.5, 0, -4.6], 'Starlight Diner');

    // 5. Gas & Hardware Station
    const gasGroup = new THREE.Group();
    gasGroup.position.set(-20.5, 0.08, 9.5);
    const canopyRoof = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.4, 4.6), new THREE.MeshStandardMaterial({{ color: 0x1d4ed8 }}));
    canopyRoof.position.y = 3.2;
    const gasSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.6, 0.55, 0.16),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("FUEL & HARDWARE", "#1e3a8a", "#fde047") }})
    );
    gasSign.position.set(0, 3.22, 2.32);
    for (const px of [-2.6, 2.6]) {{
      const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 3.2, 10), new THREE.MeshStandardMaterial({{ color: 0xf8fafc }}));
      pillar.position.set(px, 1.6, 1.6);
      gasGroup.add(pillar);
    }}
    for (const gx of [-1.2, 1.2]) {{
      const pump = new THREE.Mesh(new THREE.BoxGeometry(0.75, 1.5, 0.55), new THREE.MeshStandardMaterial({{ color: 0xef4444 }}));
      pump.position.set(gx, 0.75, 0.5);
      gasGroup.add(pump);
    }}
    gasGroup.add(canopyRoof, gasSign);
    registerSpot('gas_station', gasGroup, [-20.5, 0, 4.2], 'Fuel & Hardware');

    // 6. Pickup Truck + Trailer + Riding Mower
    const rigGroup = new THREE.Group();
    rigGroup.position.set(-10.5, 0.08, 9.5);
    const truckRed = new THREE.MeshStandardMaterial({{ color: 0xdc2626, roughness: 0.4, metalness: 0.25 }});
    const cab = new THREE.Mesh(new THREE.BoxGeometry(1.85, 1.05, 1.5), truckRed);
    cab.position.set(0, 1.05, 0.95);
    const cabRoof = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.55, 1.25), truckRed);
    cabRoof.position.set(0, 1.82, 0.85);
    const windshield = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.46, 0.08), glassMat);
    windshield.position.set(0, 1.76, 1.46);
    const hood = new THREE.Mesh(new THREE.BoxGeometry(1.82, 0.65, 1.15), truckRed);
    hood.position.set(0, 0.85, 2.2);
    const bedFloor = new THREE.Mesh(new THREE.BoxGeometry(1.86, 0.18, 2.2), trimMat);
    bedFloor.position.set(0, 0.62, -0.85);
    const hitchBar = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 1.3), trimMat);
    hitchBar.position.set(0, 0.52, -2.5);
    const trailerFloor = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.18, 2.5), new THREE.MeshStandardMaterial({{ color: 0x475569 }}));
    trailerFloor.position.set(0, 0.58, -4.3);
    const mowerBody = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.42, 1.45), new THREE.MeshStandardMaterial({{ color: 0x16a34a }}));
    mowerBody.position.set(0, 0.95, -4.3);
    const mowerSeat = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.48, 0.45), trimMat);
    mowerSeat.position.set(0, 1.32, -4.6);

    const tireGeo = new THREE.CylinderGeometry(0.38, 0.38, 0.28, 16);
    tireGeo.rotateZ(Math.PI / 2);
    const tireMat = new THREE.MeshStandardMaterial({{ color: 0x0f172a }});
    for (const [wx, wy, wz] of [
      [-0.98, 0.38, 2.15], [0.98, 0.38, 2.15],
      [-0.98, 0.38, -1.0], [0.98, 0.38, -1.0],
      [-1.08, 0.36, -4.3], [1.08, 0.36, -4.3]
    ]) {{
      const tire = new THREE.Mesh(tireGeo, tireMat);
      tire.position.set(wx, wy, wz);
      rigGroup.add(tire);
    }}
    rigGroup.add(cab, cabRoof, windshield, hood, bedFloor, hitchBar, trailerFloor, mowerBody, mowerSeat);
    registerSpot('lawn_job', rigGroup, [-10.5, 0, 4.2], 'lawn rig');

    // 7. Arcade & Art Wall
    const arcadeGroup = new THREE.Group();
    arcadeGroup.position.set(10.5, 0.08, 9.5);
    const arcBody = new THREE.Mesh(new THREE.BoxGeometry(6.2, 3.2, 4.6), new THREE.MeshStandardMaterial({{ color: 0x312e81 }}));
    arcBody.position.y = 1.6;
    const arcSign = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.62, 0.16),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("ARCADE & ART", "#4c1d95", "#67e8f9") }})
    );
    arcSign.position.set(0, 3.0, 2.34);
    const artWallBoard = new THREE.Mesh(
      new THREE.BoxGeometry(2.2, 1.5, 0.14),
      new THREE.MeshStandardMaterial({{ color: 0xf8fafc }})
    );
    artWallBoard.position.set(-1.6, 1.35, 2.34);
    const arcDoor = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.9, 0.14), glassMat);
    arcDoor.position.set(1.4, 0.95, 2.34);
    arcadeGroup.add(arcBody, arcSign, artWallBoard, arcDoor);
    registerSpot('arcade', arcadeGroup, [10.5, 0, 4.2], 'Arcade & Art');

    // 8. City Park & Pond
    const parkGroup = new THREE.Group();
    parkGroup.position.set(14, 0.08, 26);
    const pond = new THREE.Mesh(
      new THREE.CylinderGeometry(3.2, 3.2, 0.08, 28),
      new THREE.MeshStandardMaterial({{ color: 0x0284c7, roughness: 0.12, metalness: 0.4 }})
    );
    pond.position.set(0, 0.04, 0);
    const bench = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.45, 0.65), new THREE.MeshStandardMaterial({{ color: 0x92400e }}));
    bench.position.set(-4.2, 0.25, -1.5);
    const parkSign = new THREE.Mesh(
      new THREE.BoxGeometry(2.6, 0.5, 0.14),
      new THREE.MeshStandardMaterial({{ map: makeSignTexture("CITY PARK", "#14532d", "#bbf7d0") }})
    );
    parkSign.position.set(-4.2, 1.2, -2.8);
    parkGroup.add(pond, bench, parkSign);
    registerSpot('city_park', parkGroup, [9.5, 0, 22.5], 'City Park');

    const grassBlades = [];
    const bladeGeo = new THREE.ConeGeometry(0.08, 0.62, 5);
    const bladeMat = new THREE.MeshStandardMaterial({{ color: 0x4ade80, roughness: 0.75 }});
    let mowedCount = STATE.mowedYards || 0;
    for (let i = 0; i < 48; i++) {{
      const patch = i < 24 ? 0 : 1;
      const idx = i % 24;
      const gx = (patch === 0 ? 17.5 : -24.5) + (idx % 6) * 1.1;
      const gz = (patch === 0 ? 6.5 : -6.8) + Math.floor(idx / 6) * 1.1;
      const blade = new THREE.Mesh(bladeGeo, bladeMat);
      blade.position.set(gx, 0.31, gz);
      blade.castShadow = true;
      scene.add(blade);
      grassBlades.push(blade);
    }}
    function refreshGrass() {{
      const trimmed = Math.min(grassBlades.length, mowedCount * 6);
      for (let i = 0; i < grassBlades.length; i++) {{
        if (i < trimmed) {{
          grassBlades[i].scale.y = 0.25;
          grassBlades[i].position.y = 0.07;
        }} else {{
          grassBlades[i].scale.y = 1;
          grassBlades[i].position.y = 0.31;
        }}
      }}
    }}
    refreshGrass();

    const rainCount = 600;
    const rainGeo = new THREE.BufferGeometry();
    const rainPositions = new Float32Array(rainCount * 3);
    for (let i = 0; i < rainCount; i++) {{
      rainPositions[i * 3] = (Math.random() - 0.5) * 70;
      rainPositions[i * 3 + 1] = Math.random() * 24;
      rainPositions[i * 3 + 2] = (Math.random() - 0.5) * 70;
    }}
    rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPositions, 3));
    const rainPoints = new THREE.Points(
      rainGeo,
      new THREE.PointsMaterial({{ color: 0xbae6fd, size: 0.22, transparent: true, opacity: 0.75 }})
    );
    scene.add(rainPoints);

    // Mista-mista character + Above-head Thought Bubble sprite
    const mista = new THREE.Group();
    const skinMat = new THREE.MeshStandardMaterial({{ color: 0x4ade80, roughness: 0.45 }});
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.34, 0.45, 10, 18), skinMat);
    torso.position.y = 0.78;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.46, 24, 24), skinMat);
    head.scale.set(1.12, 0.94, 1.0);
    head.position.y = 1.46;

    const eyeWhiteMat = new THREE.MeshStandardMaterial({{ color: 0xffffff }});
    const pupilMat = new THREE.MeshStandardMaterial({{ color: 0x090d16 }});
    const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.12, 14, 14), eyeWhiteMat);
    eyeL.scale.set(0.9, 1.15, 0.6);
    eyeL.position.set(-0.17, 1.5, 0.4);
    const pupilL = new THREE.Mesh(new THREE.SphereGeometry(0.065, 10, 10), pupilMat);
    pupilL.position.set(-0.17, 1.5, 0.45);
    const eyeR = eyeL.clone();
    eyeR.position.x = 0.17;
    const pupilR = pupilL.clone();
    pupilR.position.x = 0.17;

    const capDome = new THREE.Mesh(new THREE.SphereGeometry(0.45, 20, 14, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({{ color: 0x2563eb }}));
    capDome.position.y = 1.66;
    const capBrim = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.06, 20), new THREE.MeshStandardMaterial({{ color: 0x1d4ed8 }}));
    capBrim.position.set(0, 1.7, 0.12);

    const armGeo = new THREE.CapsuleGeometry(0.08, 0.34, 6, 10);
    const armL = new THREE.Mesh(armGeo, skinMat);
    armL.position.set(-0.44, 0.85, 0);
    armL.rotation.z = 0.25;
    const armR = armL.clone();
    armR.position.x = 0.44;
    armR.rotation.z = -0.25;

    const footMat = new THREE.MeshStandardMaterial({{ color: 0x166534 }});
    const footL = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.15, 0.36), footMat);
    footL.position.set(-0.18, 0.075, 0.06);
    const footR = footL.clone();
    footR.position.x = 0.18;

    const bubbleCanvas = document.createElement('canvas');
    bubbleCanvas.width = 512;
    bubbleCanvas.height = 160;
    const bubbleCtx = bubbleCanvas.getContext('2d');
    const bubbleTex = new THREE.CanvasTexture(bubbleCanvas);
    const bubbleMat = new THREE.SpriteMaterial({{ map: bubbleTex, transparent: true, depthTest: false }});
    const bubbleSprite = new THREE.Sprite(bubbleMat);
    bubbleSprite.scale.set(4.4, 1.35, 1);
    bubbleSprite.position.set(0, 2.75, 0);
    bubbleSprite.renderOrder = 999;

    function setThoughtBubble(text) {{
      bubbleCtx.clearRect(0, 0, bubbleCanvas.width, bubbleCanvas.height);
      bubbleCtx.fillStyle = 'rgba(15, 23, 42, 0.92)';
      bubbleCtx.strokeStyle = '#fde047';
      bubbleCtx.lineWidth = 6;
      bubbleCtx.beginPath();
      bubbleCtx.roundRect(18, 14, bubbleCanvas.width - 36, bubbleCanvas.height - 46, 32);
      bubbleCtx.fill();
      bubbleCtx.stroke();

      bubbleCtx.beginPath();
      bubbleCtx.moveTo(240, bubbleCanvas.height - 32);
      bubbleCtx.lineTo(256, bubbleCanvas.height - 8);
      bubbleCtx.lineTo(272, bubbleCanvas.height - 32);
      bubbleCtx.closePath();
      bubbleCtx.fill();
      bubbleCtx.stroke();

      bubbleCtx.fillStyle = '#f8fafc';
      bubbleCtx.font = 'bold 25px system-ui, sans-serif';
      bubbleCtx.textAlign = 'center';
      bubbleCtx.textBaseline = 'middle';
      bubbleCtx.fillText(String(text).slice(0, 40), bubbleCanvas.width / 2, (bubbleCanvas.height - 32) / 2 + 14);
      bubbleTex.needsUpdate = true;
    }}

    mista.add(torso, head, eyeL, pupilL, eyeR, pupilR, capDome, capBrim, armL, armR, footL, footR, bubbleSprite);
    mista.traverse(o => {{ if (o.isMesh) o.castShadow = true; }});
    mista.position.set(-3.2, 0, -3.2);
    scene.add(mista);

    // Live simulation & generative thought engine (LLM when key saved, dynamic composer otherwise)
    let simCash = STATE.cash ?? 55;
    let simRent = STATE.rentDue ?? 75;
    let simFuel = STATE.fuel ?? 85;
    let simHunger = STATE.hunger ?? 30;
    let simThirst = STATE.thirst ?? 25;
    let simStress = STATE.stress ?? 20;
    let currentMood = STATE.mood || 'curious';
    let currentVoice = STATE.latest.inner_voice || 'Human-Watcher';
    let currentMeta = STATE.latest.metacognition || '';
    let currentBelief = STATE.latest.belief || '';
    const recentGenerated = [];

    const STORAGE_KEY = 'mista_mista_gemini_key';
    const keyInput = document.getElementById('browser-api-key');
    const keyStatus = document.getElementById('key-status');
    const savedKey = localStorage.getItem(STORAGE_KEY) || '';
    if (savedKey) {{
      keyInput.value = savedKey;
      keyStatus.textContent = 'Live LLM active';
    }} else {{
      keyStatus.textContent = 'Using generative local mind';
    }}

    document.getElementById('save-key-btn').addEventListener('click', () => {{
      const val = keyInput.value.trim();
      if (val) {{
        localStorage.setItem(STORAGE_KEY, val);
        keyStatus.textContent = 'Live LLM saved & active!';
        generateFreshMindStep(null, true);
      }}
    }});
    document.getElementById('clear-key-btn').addEventListener('click', () => {{
      localStorage.removeItem(STORAGE_KEY);
      keyInput.value = '';
      keyStatus.textContent = 'Using generative local mind';
    }});

    function syncHud() {{
      document.getElementById('hud-mood').textContent = currentMood;
      document.getElementById('hud-cash').textContent = `$${{simCash}}`;
      document.getElementById('hud-rent').textContent = `$${{simRent}}`;
      document.getElementById('hud-fuel').textContent = `${{simFuel}}%`;
      document.getElementById('hud-hunger').textContent = `${{simHunger}}%`;
      document.getElementById('hud-thirst').textContent = `${{simThirst}}%`;
      document.getElementById('hud-stress').textContent = `${{simStress}}%`;
      document.getElementById('hud-lawns').textContent = `${{mowedCount}}`;
    }}

    function composeDynamicThoughts(targetKey) {{
      const voices = ['Clock-Watcher', 'Human-Watcher', 'Soft-Hearted Self'];
      currentVoice = voices[Math.floor(Math.random() * voices.length)];

      const openers = {{
        lawn_job: [
          `Sun is ${{(currentWeather === 'clear') ? 'bright' : currentWeather}}—maybe a $${{40}} yard?`,
          `Truck & mower ready, fuel at ${{simFuel}}%`,
          `Clock-Watcher: stack cash for $${{simRent}} rent`
        ],
        gas_station: [
          `Fuel tank is down to ${{simFuel}}%`,
          `Can't mow on fumes or empty cash`,
          `Let's top off at Fuel & Hardware`
        ],
        grocery_store: [
          `Hunger ${{simHunger}}%, thirst ${{simThirst}}%—body speaking up`,
          `Cold water & food sound real good`,
          `Heading over to Fresh Market`
        ],
        diner: [
          `Human-Watcher: curious who's at the diner`,
          `Coffee & booth lights feel grounding`,
          `Walking toward Starlight Diner`
        ],
        city_park: [
          `Stress is ${{simStress}}%—mind feels cluttered`,
          `Soft-Hearted Self wants water & quiet`,
          `Strolling down to City Park pond`
        ],
        arcade: [
          `Wonder what art is pinned up today`,
          `A few minutes of retro noise might help`,
          `Heading over to Arcade & Art`
        ],
        pay_rent: [
          `Holding $${{simCash}} with $${{simRent}} rent left`,
          `Clock-Watcher wants less debt hanging over`,
          `Heading back toward Mista Home`
        ],
        home_rest: [
          `Caught myself rushing—pause a second`,
          `Porch air during ${{currentTime}} feels nice`,
          `Heading back to home porch`
        ]
      }};

      const chain = (openers[targetKey] || openers.home_rest).map((line, i) => {{
        if (recentGenerated.includes(line)) {{
          return `${{line}} (${{['still true', 'right now', 'for real'][i % 3]}})`;
        }}
        return line;
      }});
      recentGenerated.push(...chain);
      if (recentGenerated.length > 18) recentGenerated.splice(0, recentGenerated.length - 18);

      currentMeta = `I noticed [${{currentVoice}}] steering my focus while ${{currentTime}} (${{currentWeather}}) is unfolding.`;
      return chain;
    }}

    async function callLiveGeminiMind(forcedKey = null) {{
      const apiKey = (localStorage.getItem(STORAGE_KEY) || '').trim();
      if (!apiKey) return null;

      const sysPrompt = `You are Mista-mista, a small alien living in a 3D town on Earth.
Live state: time=${{currentTime}}, weather=${{currentWeather}}, cash=$${{simCash}}, rentDue=$${{simRent}}, fuel=${{simFuel}}%, hunger=${{simHunger}}%, thirst=${{simThirst}}%, stress=${{simStress}}%, lawns=${{mowedCount}}.
Beliefs: ${{(STATE.beliefs || []).join(' | ')}}.
${{forcedKey ? `The user tapped destination: "${{forcedKey}}".` : 'Pick your next self-directed destination.'}}
Return ONLY valid JSON with:
{{"mood":"2-4 words","inner_voice":"Clock-Watcher or Human-Watcher or Soft-Hearted Self","world_target":"lawn_job or gas_station or grocery_store or diner or city_park or arcade or pay_rent or home_rest","metacognition":"1 short sentence noticing yourself thinking","thought_chain":["short desire/thought 1 (max 38 chars)","short desire/thought 2 (max 38 chars)","short desire/thought 3 (max 38 chars)"]}}`;

      const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${{encodeURIComponent(apiKey)}}`;
      const res = await fetch(endpoint, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{
          contents: [{{ parts: [{{ text: sysPrompt }}] }}],
          generationConfig: {{ responseMimeType: 'application/json' }}
        }})
      }});
      if (!res.ok) throw new Error(`HTTP ${{res.status}}`);
      const json = await res.json();
      const raw = json?.candidates?.[0]?.content?.parts?.[0]?.text || '';
      return JSON.parse(raw);
    }}

    function pickAutonomousTarget() {{
      if (simHunger >= 65 || simThirst >= 65) return 'grocery_store';
      if (simFuel < 25 && simCash >= 15) return 'gas_station';
      if (simCash >= 40 && simRent > 0 && Math.random() < 0.35) return 'pay_rent';
      if (simStress >= 65) return 'city_park';
      if (currentWeather !== 'rain' && simFuel >= 25 && Math.random() < 0.48) return 'lawn_job';
      const social = ['diner', 'city_park', 'arcade', 'home_rest'];
      return social[Math.floor(Math.random() * social.length)];
    }}

    function buildSidewalkRoute(fromPos, toPos) {{
      const pts = [];
      const nearSidewalkZ = fromPos.z < 12 ? -3.4 : 15.2;
      const destSidewalkZ = toPos.z < 12 ? (toPos.z < 0 ? -3.4 : 3.4) : 15.2;
      pts.push(new THREE.Vector3(fromPos.x, 0, nearSidewalkZ));
      if (Math.sign(fromPos.x) !== Math.sign(toPos.x) || nearSidewalkZ !== destSidewalkZ) {{
        const crossX = toPos.x >= 0 ? 3.2 : -3.2;
        pts.push(new THREE.Vector3(crossX, 0, nearSidewalkZ));
        pts.push(new THREE.Vector3(crossX, 0, destSidewalkZ));
      }}
      pts.push(new THREE.Vector3(toPos.x, 0, destSidewalkZ));
      pts.push(toPos.clone());
      return pts;
    }}

    let activeKey = STATE.latest.world_target || 'home_rest';
    if (!spots[activeKey]) activeKey = 'home_rest';
    let waypoints = [];
    let walkPhase = 0;
    let thoughtQueue = [...(STATE.latest.thought_chain || ["Hmm, what do I want next?"])];
    let thoughtTimer = 0;
    let stayTimer = 0;
    let appliedArrival = false;
    let generatingMind = false;

    async function generateFreshMindStep(forcedKey = null, immediateBubble = false) {{
      if (generatingMind) return;
      generatingMind = true;
      try {{
        let chosenKey = forcedKey || pickAutonomousTarget();
        let chain = null;

        try {{
          const llm = await callLiveGeminiMind(forcedKey);
          if (llm && typeof llm === 'object') {{
            if (!forcedKey && llm.world_target && spots[llm.world_target]) {{
              chosenKey = llm.world_target;
            }}
            if (llm.mood) currentMood = String(llm.mood);
            if (llm.inner_voice) currentVoice = String(llm.inner_voice);
            if (llm.metacognition) currentMeta = String(llm.metacognition);
            if (Array.isArray(llm.thought_chain) && llm.thought_chain.length > 0) {{
              chain = llm.thought_chain.map(s => String(s));
            }}
            syncHud();
          }}
        }} catch (_err) {{
          // Fall back smoothly to local generative mind if offline or quota-limited
        }}

        if (!chain || chain.length === 0) {{
          chain = composeDynamicThoughts(chosenKey);
        }}

        activeKey = chosenKey;
        thoughtQueue = chain;
        if (immediateBubble && thoughtQueue.length > 0) {{
          setThoughtBubble(thoughtQueue.shift());
          thoughtTimer = 0;
        }}
        waypoints = buildSidewalkRoute(mista.position, spots[activeKey].standPos);
        appliedArrival = false;
        stayTimer = 0;
      }} finally {{
        generatingMind = false;
      }}
    }}

    function pushNextThought() {{
      if (thoughtQueue.length === 0) {{
        thoughtQueue = composeDynamicThoughts(activeKey);
      }}
      setThoughtBubble(thoughtQueue.shift());
    }}

    function applyActivityEffects() {{
      if (appliedArrival) return;
      appliedArrival = true;

      if (activeKey === 'lawn_job' && currentWeather !== 'rain' && simFuel >= 25) {{
        simCash += 40;
        mowedCount += 1;
        simFuel = Math.max(0, simFuel - 25);
        simHunger = Math.min(100, simHunger + 10);
        simThirst = Math.min(100, simThirst + 14);
        simStress = Math.min(100, simStress + 5);
        refreshGrass();
        setThoughtBubble("Yard trimmed! +$40 in pocket");
      }} else if (activeKey === 'gas_station' && simCash >= 15) {{
        simCash -= 15;
        simFuel = 100;
        setThoughtBubble("Fuel tank full—ready to roll");
      }} else if (activeKey === 'grocery_store' && simCash >= 14) {{
        simCash -= 14;
        simHunger = Math.max(0, simHunger - 35);
        simThirst = Math.max(0, simThirst - 40);
        setThoughtBubble("Food & water packed—much better");
      }} else if (activeKey === 'diner' && simCash >= 9) {{
        simCash -= 9;
        simHunger = Math.max(0, simHunger - 18);
        simThirst = Math.max(0, simThirst - 20);
        simStress = Math.max(0, simStress - 14);
        setThoughtBubble("Diner coffee & human watching");
      }} else if (activeKey === 'city_park') {{
        simStress = Math.max(0, simStress - 22);
        setThoughtBubble("Pond breeze unknots my head");
      }} else if (activeKey === 'arcade' && simCash >= 6) {{
        simCash -= 6;
        simStress = Math.max(0, simStress - 16);
        setThoughtBubble("Art wall & arcade reset");
      }} else if (activeKey === 'pay_rent' && simCash > 0 && simRent > 0) {{
        const pay = Math.min(simCash, simRent);
        simCash -= pay;
        simRent -= pay;
        if (simRent === 0) simRent = 75;
        setThoughtBubble(`Paid $${{pay}} toward rent`);
      }} else {{
        simStress = Math.max(0, simStress - 10);
        setThoughtBubble("Quiet moment on the porch");
      }}
      syncHud();
    }}

    setThoughtBubble(thoughtQueue.shift() || "Thinking about my next move...");
    waypoints = buildSidewalkRoute(mista.position, spots[activeKey].standPos);
    applyAtmosphere();

    document.getElementById('cycle-time').addEventListener('click', () => {{
      currentTime = timeOrder[(timeOrder.indexOf(currentTime) + 1) % timeOrder.length];
      applyAtmosphere();
    }});
    document.getElementById('cycle-weather').addEventListener('click', () => {{
      currentWeather = weatherOrder[(weatherOrder.indexOf(currentWeather) + 1) % weatherOrder.length];
      applyAtmosphere();
    }});

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    renderer.domElement.addEventListener('pointerup', (e) => {{
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(pickables, false);
      if (hits.length > 0 && hits[0].object.userData.spotKey) {{
        generateFreshMindStep(hits[0].object.userData.spotKey, true);
      }}
    }});

    const drawer = document.getElementById('mind-drawer');
    const drawerBody = document.getElementById('drawer-body');
    const beliefsHtml = `<div style="margin-bottom:10px;"><strong>Beliefs:</strong><ul style="padding-left:16px;margin-top:4px;">${{
      (STATE.beliefs || []).map(b => `<li>${{b}}</li>`).join('')
    }}</ul></div>`;
    const latestHtml = `
      <div class="log-item">
        <strong>Latest Heartbeat (${{STATE.latest.time}}):</strong> <em>${{STATE.latest.inner_voice || 'Human-Watcher'}}</em>
        <div style="color:#93c5fd;margin-top:3px;">Noticed: "${{STATE.latest.metacognition || ''}}"</div>
        <div style="margin-top:3px;">"${{STATE.latest.thought || ''}}"</div>
        <div class="art-row">
          <div class="thumb">${{STATE.latest.svg_code || ''}}</div>
          <div><strong>${{STATE.latest.art_title || 'Sketch'}}</strong> (${{STATE.latest.price || '$12.00'}})</div>
        </div>
      </div>
    `;
    const logsHtml = STATE.recentLogs.map(item => `
      <div class="log-item">
        <strong>${{item.time}}</strong> • Cash: $${{item.cash_after ?? ''}} • "${{item.thought}}"
      </div>
    `).join('');
    drawerBody.innerHTML = beliefsHtml + latestHtml + logsHtml;

    document.getElementById('open-drawer').addEventListener('click', () => drawer.classList.add('open'));
    document.getElementById('close-drawer').addEventListener('click', () => drawer.classList.remove('open'));

    const clock = new THREE.Clock();
    function animate() {{
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const elapsed = clock.getElapsedTime();

      thoughtTimer += dt;
      if (thoughtTimer >= 3.2) {{
        thoughtTimer = 0;
        pushNextThought();
      }}

      if (rainPoints.visible) {{
        const pos = rainPoints.geometry.attributes.position;
        for (let i = 0; i < rainCount; i++) {{
          let y = pos.getY(i) - 18 * dt;
          if (y < 0) y = 24;
          pos.setY(i, y);
        }}
        pos.needsUpdate = true;
      }}

      if (waypoints.length > 0) {{
        const targetPt = waypoints[0];
        const dx = targetPt.x - mista.position.x;
        const dz = targetPt.z - mista.position.z;
        const dist = Math.hypot(dx, dz);

        if (dist > 0.2) {{
          const speed = 4.6 * dt;
          const step = Math.min(speed, dist);
          mista.position.x += (dx / dist) * step;
          mista.position.z += (dz / dist) * step;
          mista.rotation.y = Math.atan2(dx, dz);

          walkPhase += dt * 12;
          mista.position.y = Math.abs(Math.sin(walkPhase)) * 0.1;
          footL.position.z = 0.06 + Math.sin(walkPhase) * 0.16;
          footR.position.z = 0.06 - Math.sin(walkPhase) * 0.16;
          armL.rotation.x = Math.sin(walkPhase) * 0.35;
          armR.rotation.x = -Math.sin(walkPhase) * 0.35;
        }} else {{
          mista.position.x = targetPt.x;
          mista.position.z = targetPt.z;
          waypoints.shift();
        }}
      }} else {{
        mista.position.y = 0;
        footL.position.z = 0.06;
        footR.position.z = 0.06;
        armL.rotation.x = 0;
        armR.rotation.x = 0;

        applyActivityEffects();

        const propPos = spots[activeKey].group.position;
        mista.rotation.y = Math.atan2(propPos.x - mista.position.x, propPos.z - mista.position.z);
        head.rotation.z = Math.sin(elapsed * 1.8) * 0.06;
        torso.scale.y = 1 + Math.sin(elapsed * 2.5) * 0.02;

        stayTimer += dt;
        if (stayTimer >= 5.5 && !generatingMind) {{
          stayTimer = 0;
          generateFreshMindStep(null, true);
        }}
      }}

      bubbleSprite.quaternion.copy(camera.quaternion);

      controls.update();
      renderer.render(scene, camera);
    }}
    animate();

    window.addEventListener('resize', () => {{
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    }});
  </script>
</body>
</html>
"""

with open("index.html", "w") as f:
    f.write(html)
