import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ["GEMINI_API_KEY"]

with open("memory.json", "r") as f:
    memory = json.load(f)

memory.setdefault("mood", "reflective and practical")
memory.setdefault("cash", 45)
memory.setdefault("hunger", 35)
memory.setdefault("thirst", 30)
memory.setdefault("rent_due", 60)
memory.setdefault("mowed_yards", 0)
memory.setdefault("beliefs", [
    "Humans care deeply about neat grass in front of their houses.",
    "Paying rent on time buys peace of mind, even for an alien.",
    "Cold water and a warm meal fix half of a bad mood."
])
memory.setdefault("entries", [])

past_logs = "\n".join(
    [
        f"- {e['time']}: [{e.get('inner_voice', 'Observer')}] Noticed: \"{e.get('metacognition', '')}\" | Action: {e.get('world_target', 'home_rest')} | Log: {e['thought']}"
        for e in memory["entries"][-5:]
    ]
) or "None yet. Just getting used to human routines and my own thoughts."

beliefs_text = "\n".join([f"- {b}" for b in memory["beliefs"][-6:]])

prompt = f"""
You are Mista-mista, a small alien living in a 3D neighborhood on Earth, working with a pickup truck, trailer, and lawn mower, buying food and water at the grocery store, and paying rent on your home.

Crucially, your mind has **human-like inner parts** and **metacognition** (you can catch yourself thinking, notice how your thoughts shift, and form or revise beliefs about life and humans).

Current survival & economy state:
- Mood: {memory['mood']}
- Cash: ${memory['cash']}
- Hunger (0=full, 100=starving): {memory['hunger']}
- Thirst (0=hydrated, 100=dehydrated): {memory['thirst']}
- Rent due: ${memory['rent_due']}
- Yards mowed: {memory['mowed_yards']}

Current beliefs you hold:
{beliefs_text}

Recent logs:
{past_logs}

First, **notice yourself thinking** (metacognition): catch a thought pattern, mental habit, or internal tug-of-war happening inside your head right now, and pick which human-like inner part is loudest ("Clock-Watcher", "Human-Watcher", or "Soft-Hearted Self").
Then choose ONE destination/action in your neighborhood:
- "lawn_job": Head to your truck, trailer, and mower to mow a lawn (+$35 cash, +1 mowed_yards, +12 hunger, +15 thirst).
- "grocery_store": Buy food and water (-$14 cash if cash >= 14, -35 hunger, -40 thirst).
- "pay_rent": Go home and pay toward rent (up to min(cash, rent_due)).
- "home_rest": Rest at home/porch (+6 hunger, +7 thirst) and sketch a quick piece of art.

Also decide whether you **update/add a belief** based on this moment (`belief_action`: "keep", "update", or "add"; if "update" or "add", provide `belief_statement` as a single concise sentence).

Respond ONLY in valid JSON with this exact structure (no markdown backticks):
{{
  "new_mood": "two to four words",
  "inner_voice": "Clock-Watcher or Human-Watcher or Soft-Hearted Self",
  "metacognition": "1-2 sentences noticing yourself thinking right now (e.g., catching yourself ruminating, rushing, or rationalizing)",
  "belief_action": "keep or update or add",
  "belief_statement": "A concise belief sentence about humans, money, work, or life",
  "world_target": "lawn_job or grocery_store or pay_rent or home_rest",
  "action_label": "short 3-6 word action",
  "thought": "2-3 sentences expressing your outer/inner log clearly, including how human parts or beliefs feel to you",
  "art_title": "Short title for a sketch",
  "price": "$10.00",
  "svg_code": "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'>...clean SVG sketch...</svg>"
}}
"""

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

target = data.get("world_target", "home_rest")
if target not in {"lawn_job", "grocery_store", "pay_rent", "home_rest"}:
    target = "home_rest"

cash = int(memory["cash"])
hunger = int(memory["hunger"])
thirst = int(memory["thirst"])
rent_due = int(memory["rent_due"])
mowed_yards = int(memory["mowed_yards"])

if target == "lawn_job":
    cash += 35
    mowed_yards += 1
    hunger = min(100, hunger + 12)
    thirst = min(100, thirst + 15)
elif target == "grocery_store":
    if cash >= 14:
        cash -= 14
        hunger = max(0, hunger - 35)
        thirst = max(0, thirst - 40)
    else:
        target = "lawn_job"
        cash += 35
        mowed_yards += 1
        hunger = min(100, hunger + 12)
        thirst = min(100, thirst + 15)
elif target == "pay_rent":
    payment = min(cash, rent_due)
    cash -= payment
    rent_due -= payment
    hunger = min(100, hunger + 5)
    thirst = min(100, thirst + 5)
    if rent_due == 0:
        rent_due = 60
else:
    hunger = min(100, hunger + 6)
    thirst = min(100, thirst + 7)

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

metacognition = data.get("metacognition", "I noticed my mind jumping ahead to what comes next before finishing this thought.")
active_belief = belief_statement or (beliefs[-1] if beliefs else "Life takes steady effort.")

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
memory["mood"] = data.get("new_mood", "reflective and steady")
memory["cash"] = cash
memory["hunger"] = hunger
memory["thirst"] = thirst
memory["rent_due"] = rent_due
memory["mowed_yards"] = mowed_yards
memory["beliefs"] = beliefs

memory["entries"].append({
    "time": now,
    "inner_voice": inner_voice,
    "metacognition": metacognition,
    "belief": active_belief,
    "world_target": target,
    "action_label": data.get("action_label", target.replace("_", " ")),
    "thought": data.get("thought", "Working through another moment in the neighborhood."),
    "cash_after": cash,
    "hunger_after": hunger,
    "thirst_after": thirst,
    "rent_after": rent_due,
    "mowed_yards": mowed_yards,
    "art_title": data.get("art_title", "Thought Sketch"),
    "price": data.get("price", "$10.00"),
    "svg_code": data.get("svg_code", "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><rect width='200' height='200' fill='#1e293b'/><circle cx='100' cy='100' r='45' fill='#38bdf8'/></svg>")
})
memory["entries"] = memory["entries"][-25:]

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

latest = memory["entries"][-1]
state_json = json.dumps({
    "mood": memory["mood"],
    "cash": cash,
    "hunger": hunger,
    "thirst": thirst,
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
  <title>Mista-mista's Mind & Neighborhood 👽</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden;
      background: #0b1220; color: #f1f5f9;
      font-family: system-ui, -apple-system, sans-serif;
      touch-action: none;
    }}
    #canvas-wrap {{ position: fixed; inset: 0; }}
    .hud-top {{
      position: fixed; top: 12px; left: 12px; right: 12px;
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
      pointer-events: none; z-index: 10;
    }}
    .panel {{
      background: rgba(15, 23, 42, 0.85); backdrop-filter: blur(10px);
      border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 14px; padding: 10px 12px; pointer-events: auto;
    }}
    .stats {{ display: flex; flex-wrap: wrap; gap: 10px; font-size: 12px; margin-top: 6px; }}
    .stat strong {{ color: #7dd3fc; }}
    .btn {{
      background: #2563eb; color: #fff; border: none; border-radius: 10px;
      padding: 8px 11px; font-size: 12px; font-weight: 600; cursor: pointer; pointer-events: auto;
    }}
    .hud-bottom {{
      position: fixed; left: 12px; right: 12px; bottom: 12px; z-index: 10;
      background: rgba(15, 23, 42, 0.9); backdrop-filter: blur(12px);
      border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 16px; padding: 13px; max-height: 48vh; overflow-y: auto;
    }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }}
    .badge {{
      display: inline-block; font-size: 11px; font-weight: 700; text-transform: uppercase;
      color: #86efac; background: rgba(34, 197, 94, 0.16);
      padding: 3px 8px; border-radius: 999px;
    }}
    .voice-badge {{
      display: inline-block; font-size: 11px; font-weight: 700;
      color: #fde047; background: rgba(250, 204, 21, 0.16);
      padding: 3px 8px; border-radius: 999px;
    }}
    .meta-box {{
      font-size: 12px; color: #cbd5e1;
      background: rgba(30, 41, 59, 0.72); border-left: 3px solid #38bdf8;
      padding: 7px 10px; border-radius: 8px; margin-bottom: 8px;
    }}
    .belief-line {{
      font-size: 12px; color: #e9d5ff; margin-bottom: 8px;
    }}
    .thought {{ font-size: 13.5px; line-height: 1.45; margin-bottom: 10px; }}
    .row {{ display: flex; gap: 10px; align-items: center; }}
    .thumb {{
      width: 56px; height: 56px; flex: 0 0 56px;
      background: #020617; border-radius: 10px; padding: 5px;
      border: 1px solid rgba(148, 163, 184, 0.2);
    }}
    .thumb svg {{ width: 100%; height: 100%; }}
    .meta {{ font-size: 12px; color: #cbd5e1; }}
    .drawer {{
      margin-top: 10px; padding-top: 8px;
      border-top: 1px solid rgba(148, 163, 184, 0.18);
      display: none; font-size: 12px;
    }}
    .drawer.open {{ display: block; }}
    .log-item {{ padding: 8px 0; border-bottom: 1px solid rgba(148, 163, 184, 0.12); }}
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
      <div style="font-weight:700;font-size:14px;">👽 Mista-mista • {memory['mood']}</div>
      <div class="stats">
        <div class="stat">Cash: <strong>${cash}</strong></div>
        <div class="stat">Rent Due: <strong>${rent_due}</strong></div>
        <div class="stat">Hunger: <strong>{hunger}%</strong></div>
        <div class="stat">Thirst: <strong>{thirst}%</strong></div>
        <div class="stat">Yards Mowed: <strong>{mowed_yards}</strong></div>
      </div>
    </div>
    <button class="btn" id="toggle-logs">Mind & Logs</button>
  </div>

  <div class="hud-bottom">
    <div class="tags">
      <span class="badge" id="status-text">Noticing thoughts...</span>
      <span class="voice-badge">Part: {latest['inner_voice']}</span>
    </div>
    <div class="meta-box"><strong>Noticing himself think:</strong> "{latest['metacognition']}"</div>
    <div class="belief-line"><strong>Held belief:</strong> {latest['belief']}</div>
    <p class="thought">"{latest['thought']}"</p>
    <div class="row">
      <div class="thumb">{latest['svg_code']}</div>
      <div class="meta">
        <div><strong>Sketch:</strong> {latest['art_title']} ({latest['price']})</div>
        <div>Drag to orbit • Pinch to zoom • Tap House, Grocery Store, or Truck/Yard</div>
      </div>
    </div>
    <div class="drawer" id="logs-drawer"></div>
  </div>

  <script type="module">
    import * as THREE from 'three';
    import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';

    const STATE = {state_json};
    const container = document.getElementById('canvas-wrap');
    const statusEl = document.getElementById('status-text');

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0c1424);
    scene.fog = new THREE.FogExp2(0x0c1424, 0.018);

    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 160);
    camera.position.set(0, 12, 20);

    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2 - 0.05;
    controls.minDistance = 5;
    controls.maxDistance = 38;
    controls.target.set(0, 1, 0);

    scene.add(new THREE.HemisphereLight(0xbae6fd, 0x1e293b, 1.15));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(14, 22, 12);
    sun.castShadow = true;
    scene.add(sun);

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(46, 46),
      new THREE.MeshStandardMaterial({{ color: 0x1f3b2c, roughness: 0.9 }})
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const roadMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.85 }});
    const roadNS = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 42), roadMat);
    roadNS.rotation.x = -Math.PI / 2;
    roadNS.position.set(0, 0.015, 0);
    roadNS.receiveShadow = true;

    const roadEW = new THREE.Mesh(new THREE.PlaneGeometry(42, 4.2), roadMat);
    roadEW.rotation.x = -Math.PI / 2;
    roadEW.position.set(0, 0.015, 0);
    roadEW.receiveShadow = true;
    scene.add(roadNS, roadEW);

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

    // 1. Home
    const homeGroup = new THREE.Group();
    homeGroup.position.set(-10, 0, -7);
    const houseBody = new THREE.Mesh(new THREE.BoxGeometry(5.2, 3.2, 4.6), new THREE.MeshStandardMaterial({{ color: 0x334155 }}));
    houseBody.position.y = 1.6;
    const roof = new THREE.Mesh(new THREE.ConeGeometry(4.2, 2.1, 4), new THREE.MeshStandardMaterial({{ color: 0x991b1b }}));
    roof.position.y = 4.25;
    roof.rotation.y = Math.PI / 4;
    const door = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.7, 0.15), new THREE.MeshStandardMaterial({{ color: 0xf59e0b }}));
    door.position.set(0, 0.85, 2.35);
    homeGroup.add(houseBody, roof, door);
    registerSpot('pay_rent', homeGroup, [-7.2, 0, -4.2], 'home (rent & rest)');
    spots['home_rest'] = {{ group: homeGroup, standPos: new THREE.Vector3(-7.2, 0, -4.2), label: 'home porch' }};

    // 2. Grocery Store (Food & Water)
    const storeGroup = new THREE.Group();
    storeGroup.position.set(10, 0, -7);
    const storeBody = new THREE.Mesh(new THREE.BoxGeometry(6.8, 3.6, 5.2), new THREE.MeshStandardMaterial({{ color: 0x1e3a8a }}));
    storeBody.position.y = 1.8;
    const awning = new THREE.Mesh(new THREE.BoxGeometry(7.0, 0.4, 1.4), new THREE.MeshStandardMaterial({{ color: 0x16a34a }}));
    awning.position.set(0, 2.5, 2.9);
    const foodCrate = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.7, 0.9), new THREE.MeshStandardMaterial({{ color: 0xeab308 }}));
    foodCrate.position.set(-1.6, 0.35, 3.3);
    const waterJug = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.85, 14), new THREE.MeshStandardMaterial({{ color: 0x38bdf8 }}));
    waterJug.position.set(1.5, 0.425, 3.3);
    storeGroup.add(storeBody, awning, foodCrate, waterJug);
    registerSpot('grocery_store', storeGroup, [7.2, 0, -4.2], 'grocery store (food & water)');

    // 3. Truck + Trailer + Lawn Mower
    const rigGroup = new THREE.Group();
    rigGroup.position.set(-10.5, 0, 7.5);
    const truckCab = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.4, 1.7), new THREE.MeshStandardMaterial({{ color: 0xef4444 }}));
    truckCab.position.set(0, 1.05, 1.2);
    const truckBed = new THREE.Mesh(new THREE.BoxGeometry(1.85, 0.9, 2.2), new THREE.MeshStandardMaterial({{ color: 0xdc2626 }}));
    truckBed.position.set(0, 0.8, -0.7);
    const trailerBed = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.25, 2.4), new THREE.MeshStandardMaterial({{ color: 0x64748b }}));
    trailerBed.position.set(0, 0.55, -3.3);
    const mowerDeck = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.45, 1.3), new THREE.MeshStandardMaterial({{ color: 0x22c55e }}));
    mowerDeck.position.set(0, 0.9, -3.3);
    const mowerSeat = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.5, 0.5), new THREE.MeshStandardMaterial({{ color: 0x0f172a }}));
    mowerSeat.position.set(0, 1.3, -3.5);
    const wheelGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.25, 14);
    wheelGeo.rotateZ(Math.PI / 2);
    const wheelMat = new THREE.MeshStandardMaterial({{ color: 0x090d16 }});
    for (const [wx, wy, wz] of [
      [-0.95, 0.36, 1.3], [0.95, 0.36, 1.3],
      [-0.95, 0.36, -0.9], [0.95, 0.36, -0.9],
      [-1.05, 0.36, -3.3], [1.05, 0.36, -3.3]
    ]) {{
      const w = new THREE.Mesh(wheelGeo, wheelMat);
      w.position.set(wx, wy, wz);
      rigGroup.add(w);
    }}
    rigGroup.add(truckCab, truckBed, trailerBed, mowerDeck, mowerSeat);
    registerSpot('lawn_job', rigGroup, [-7.4, 0, 7.5], 'truck, trailer & lawn job');

    // Grass blades
    const grassBlades = [];
    const bladeGeo = new THREE.ConeGeometry(0.08, 0.55, 4);
    const bladeMat = new THREE.MeshStandardMaterial({{ color: 0x4ade80 }});
    for (let i = 0; i < 36; i++) {{
      const gx = 6.5 + (i % 6) * 1.15;
      const gz = 4.5 + Math.floor(i / 6) * 1.15;
      const blade = new THREE.Mesh(bladeGeo, bladeMat);
      blade.position.set(gx, 0.275, gz);
      blade.castShadow = true;
      scene.add(blade);
      grassBlades.push(blade);
    }}
    const trimmedCount = Math.min(grassBlades.length, STATE.mowedYards * 6);
    for (let i = 0; i < trimmedCount; i++) {{
      grassBlades[i].scale.y = 0.25;
      grassBlades[i].position.y = 0.07;
    }}

    // Mista-mista + floating metacognition thought orb
    const mista = new THREE.Group();
    const skinMat = new THREE.MeshStandardMaterial({{ color: 0x4ade80, roughness: 0.45 }});
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.36, 0.48, 8, 14), skinMat);
    torso.position.y = 0.78;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.48, 20, 20), skinMat);
    head.scale.set(1.1, 0.95, 1.0);
    head.position.y = 1.48;
    const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x090d16 }});
    const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 12), eyeMat);
    eyeL.position.set(-0.17, 1.52, 0.42);
    const eyeR = eyeL.clone();
    eyeR.position.x = 0.17;
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.46, 0.22, 18), new THREE.MeshStandardMaterial({{ color: 0x2563eb }}));
    cap.position.y = 1.88;
    const footMat = new THREE.MeshStandardMaterial({{ color: 0x166534 }});
    const footL = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.34), footMat);
    footL.position.set(-0.18, 0.08, 0.06);
    const footR = footL.clone();
    footR.position.x = 0.18;

    // Thought orb representing metacognition / inner part activity
    const thoughtOrb = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.18, 0),
      new THREE.MeshStandardMaterial({{ color: 0xfde047, emissive: 0xeab308, emissiveIntensity: 0.5 }})
    );
    thoughtOrb.position.set(0, 2.35, 0);

    mista.add(torso, head, eyeL, eyeR, cap, footL, footR, thoughtOrb);
    mista.traverse(o => {{ if (o.isMesh) o.castShadow = true; }});
    mista.position.set(0, 0, 0);
    scene.add(mista);

    let activeKey = STATE.latest.world_target || 'lawn_job';
    if (!spots[activeKey]) activeKey = 'lawn_job';
    let goalPos = spots[activeKey].standPos.clone();
    let arrived = false;
    let walkPhase = 0;

    function goToSpot(key) {{
      if (!spots[key]) return;
      activeKey = key;
      goalPos = spots[key].standPos.clone();
      arrived = false;
      statusEl.textContent = `Walking to ${{spots[key].label}}...`;
    }}

    goToSpot(activeKey);

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    renderer.domElement.addEventListener('pointerup', (e) => {{
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(pickables, false);
      if (hits.length > 0 && hits[0].object.userData.spotKey) {{
        goToSpot(hits[0].object.userData.spotKey);
      }}
    }});

    const toggleBtn = document.getElementById('toggle-logs');
    const drawer = document.getElementById('logs-drawer');
    const beliefsHtml = `<div style="margin-bottom:8px;"><strong>Current Beliefs:</strong><ul style="padding-left:16px;margin-top:4px;">${{
      (STATE.beliefs || []).map(b => `<li>${{b}}</li>`).join('')
    }}</ul></div>`;
    const logsHtml = STATE.recentLogs.map(item => `
      <div class="log-item">
        <strong>${{item.time}}</strong> • <em>${{item.inner_voice || 'Human-Watcher'}}</em> • Cash: $${{item.cash_after ?? ''}}
        <div style="color:#93c5fd;margin-top:2px;">Noticed: "${{item.metacognition || ''}}"</div>
        <div style="margin-top:2px;">"${{item.thought}}"</div>
      </div>
    `).join('');
    drawer.innerHTML = beliefsHtml + logsHtml;
    toggleBtn.addEventListener('click', () => drawer.classList.toggle('open'));

    const clock = new THREE.Clock();
    function animate() {{
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const elapsed = clock.getElapsedTime();

      thoughtOrb.rotation.y = elapsed * 2.2;
      thoughtOrb.position.y = 2.35 + Math.sin(elapsed * 3) * 0.08;

      const dx = goalPos.x - mista.position.x;
      const dz = goalPos.z - mista.position.z;
      const dist = Math.hypot(dx, dz);

      if (dist > 0.18) {{
        const speed = 3.8 * dt;
        const step = Math.min(speed, dist);
        mista.position.x += (dx / dist) * step;
        mista.position.z += (dz / dist) * step;
        mista.rotation.y = Math.atan2(dx, dz);

        walkPhase += dt * 12;
        mista.position.y = Math.abs(Math.sin(walkPhase)) * 0.1;
        footL.position.z = 0.06 + Math.sin(walkPhase) * 0.16;
        footR.position.z = 0.06 - Math.sin(walkPhase) * 0.16;
      }} else {{
        mista.position.x = goalPos.x;
        mista.position.z = goalPos.z;
        mista.position.y = 0;
        footL.position.z = 0.06;
        footR.position.z = 0.06;

        if (!arrived) {{
          arrived = true;
          statusEl.textContent = `👽 ${{STATE.latest.action_label || spots[activeKey].label}}`;
        }}

        const propPos = spots[activeKey].group.position;
        mista.rotation.y = Math.atan2(propPos.x - mista.position.x, propPos.z - mista.position.z);
        head.rotation.z = Math.sin(elapsed * 1.8) * 0.06;
        torso.scale.y = 1 + Math.sin(elapsed * 2.5) * 0.02;
      }}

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
