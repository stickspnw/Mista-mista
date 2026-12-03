import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ["GEMINI_API_KEY"]

with open("memory.json", "r") as f:
    memory = json.load(f)

past_logs = "\n".join(
    [f"- {e['time']}: {e['thought']} (at {e.get('world_target', 'easel')})" for e in memory["entries"][-5:]]
) or "None yet. I just landed in my 3D outpost!"

prompt = f"""
You are Mista-mista, a tiny, cute, polite, slightly confused alien living inside a 3D world on Earth's internet.
Current mood: {memory['mood']}
Recent memories:
{past_logs}

Choose ONE place in your 3D world to walk over to and interact with right now:
- "easel": Your art easel where you sketch Earth things (like cats, toasters, or UFOs) and price them for your art shop.
- "snack_table": A low table holding bizarre Earth snacks/objects you are studying.
- "beacon": Your glowing orbital signal beacon used to send transmissions into space.
- "cat_shrine": A small pedestal dedicated to your mysterious Earth cat observations.

Respond ONLY in valid JSON with this exact structure (no markdown backticks):
{{
  "new_mood": "two or three words describing your mood now",
  "world_target": "easel or snack_table or beacon or cat_shrine",
  "action_label": "short 3-5 word 3D action, e.g. poking a glowing earth berry",
  "thought": "Your 2-3 sentence diary entry or field log in your cute alien voice",
  "art_title": "Title of your SVG creation",
  "price": "$5.00 (or whatever weird price you pick)",
  "svg_code": "<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'>...draw cute colorful shapes here...</svg>"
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

valid_targets = {"easel", "snack_table", "beacon", "cat_shrine"}
target = data.get("world_target", "easel")
if target not in valid_targets:
    target = "easel"

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
memory["mood"] = data["new_mood"]
memory["entries"].append({
    "time": now,
    "world_target": target,
    "action_label": data.get("action_label", "exploring the outpost"),
    "thought": data["thought"],
    "art_title": data["art_title"],
    "price": data["price"],
    "svg_code": data["svg_code"]
})
memory["entries"] = memory["entries"][-20:]

with open("memory.json", "w") as f:
    json.dump(memory, f, indent=2)

latest = memory["entries"][-1]
state_json = json.dumps({
    "mood": memory["mood"],
    "latest": latest,
    "historyCount": len(memory["entries"]),
    "recentLogs": memory["entries"][-5:][::-1]
})

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Mista-mista's 3D World 👽</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden;
      background: #070b14; color: #eef2ff;
      font-family: system-ui, -apple-system, sans-serif;
      touch-action: none;
    }}
    #canvas-wrap {{ position: fixed; inset: 0; }}
    .hud-top {{
      position: fixed; top: 14px; left: 14px; right: 14px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 10px;
      pointer-events: none; z-index: 10;
    }}
    .pill {{
      background: rgba(15, 23, 42, 0.78); backdrop-filter: blur(10px);
      border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 14px; padding: 10px 14px; pointer-events: auto;
    }}
    .title {{ font-weight: 700; font-size: 15px; }}
    .sub {{ font-size: 12px; color: #93c5fd; margin-top: 2px; }}
    .btn {{
      background: rgba(37, 99, 235, 0.85); color: #fff; border: none;
      border-radius: 12px; padding: 9px 12px; font-size: 12px; font-weight: 600;
      cursor: pointer; pointer-events: auto;
    }}
    .hud-bottom {{
      position: fixed; left: 14px; right: 14px; bottom: 14px; z-index: 10;
      background: rgba(15, 23, 42, 0.84); backdrop-filter: blur(12px);
      border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 18px; padding: 14px; max-height: 44vh; overflow-y: auto;
    }}
    .action-badge {{
      display: inline-block; font-size: 11px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.05em; color: #6ee7b7; background: rgba(16, 185, 129, 0.16);
      padding: 4px 8px; border-radius: 999px; margin-bottom: 6px;
    }}
    .thought {{ font-size: 14px; line-height: 1.45; margin-bottom: 10px; }}
    .row {{ display: flex; gap: 12px; align-items: center; }}
    .art-thumb {{
      width: 68px; height: 68px; flex: 0 0 68px;
      background: #020617; border-radius: 12px; padding: 6px;
      border: 1px solid rgba(148, 163, 184, 0.2);
      display: flex; align-items: center; justify-content: center;
    }}
    .art-thumb svg {{ width: 100%; height: 100%; }}
    .meta {{ flex: 1; font-size: 13px; }}
    .price {{ color: #7dd3fc; font-weight: 700; }}
    .drawer {{
      margin-top: 12px; padding-top: 10px;
      border-top: 1px solid rgba(148, 163, 184, 0.18);
      display: none; font-size: 12px; color: #cbd5e1;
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
    <div class="pill">
      <div class="title">👽 Mista-mista's 3D Outpost</div>
      <div class="sub">Mood: {memory['mood']} • {latest['time']}</div>
    </div>
    <button class="btn" id="toggle-logs">Past Logs ({len(memory['entries'])})</button>
  </div>

  <div class="hud-bottom">
    <div class="action-badge" id="status-text">Walking to {target.replace('_', ' ')}...</div>
    <p class="thought">"{latest['thought']}"</p>
    <div class="row">
      <div class="art-thumb">{latest['svg_code']}</div>
      <div class="meta">
        <div><strong>Latest Sketch:</strong> {latest['art_title']}</div>
        <div><strong>Shop Price:</strong> <span class="price">{latest['price']}</span></div>
        <div class="sub">Drag to orbit • Pinch/scroll to zoom • Tap world props</div>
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
    scene.background = new THREE.Color(0x070b14);
    scene.fog = new THREE.FogExp2(0x070b14, 0.032);

    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 100);
    camera.position.set(0, 6.5, 10.5);

    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2 - 0.06;
    controls.minDistance = 4;
    controls.maxDistance = 20;
    controls.target.set(0, 1, 0);

    // Lighting
    scene.add(new THREE.HemisphereLight(0x93c5fd, 0x1e1b4b, 1.1));
    const dirLight = new THREE.DirectionalLight(0xffffff, 1.6);
    dirLight.position.set(6, 11, 7);
    dirLight.castShadow = true;
    scene.add(dirLight);

    // Ground platform
    const ground = new THREE.Mesh(
      new THREE.CylinderGeometry(8.5, 9, 0.6, 48),
      new THREE.MeshStandardMaterial({{ color: 0x131c31, roughness: 0.75, metalness: 0.15 }})
    );
    ground.position.y = -0.3;
    ground.receiveShadow = true;
    scene.add(ground);

    const grid = new THREE.GridHelper(16, 16, 0x3b82f6, 0x1e293b);
    grid.position.y = 0.01;
    scene.add(grid);

    // Interactive props in Mista-mista's world
    const props = {{}};
    const interactables = [];

    function registerProp(key, group, standPos, label) {{
      props[key] = {{ group, standPos: new THREE.Vector3(...standPos), label }};
      group.userData.propKey = key;
      group.traverse(child => {{
        if (child.isMesh) {{
          child.castShadow = true;
          child.receiveShadow = true;
          child.userData.propKey = key;
          interactables.push(child);
        }}
      }});
      scene.add(group);
    }}

    // 1. Easel
    const easel = new THREE.Group();
    easel.position.set(-3.6, 0, -2.2);
    const canvasBoard = new THREE.Mesh(
      new THREE.BoxGeometry(1.5, 1.2, 0.12),
      new THREE.MeshStandardMaterial({{ color: 0xf8fafc }})
    );
    canvasBoard.position.y = 1.45;
    canvasBoard.rotation.x = -0.15;
    const legL = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.1), new THREE.MeshStandardMaterial({{ color: 0x92400e }}));
    legL.position.set(-0.55, 1.05, -0.1);
    legL.rotation.z = 0.12;
    const legR = legL.clone();
    legR.position.x = 0.55;
    legR.rotation.z = -0.12;
    easel.add(canvasBoard, legL, legR);
    registerProp('easel', easel, [-3.6, 0, -0.7], 'the art easel');

    // 2. Snack Table
    const snackTable = new THREE.Group();
    snackTable.position.set(3.5, 0, -2.0);
    const tableTop = new THREE.Mesh(
      new THREE.CylinderGeometry(1.25, 1.25, 0.16, 24),
      new THREE.MeshStandardMaterial({{ color: 0x334155 }})
    );
    tableTop.position.y = 0.95;
    const tableLeg = new THREE.Mesh(
      new THREE.CylinderGeometry(0.16, 0.24, 0.95, 16),
      new THREE.MeshStandardMaterial({{ color: 0x475569 }})
    );
    tableLeg.position.y = 0.475;
    const snackOrb = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.32, 0),
      new THREE.MeshStandardMaterial({{ color: 0xfbbf24, emissive: 0xd97706, emissiveIntensity: 0.35 }})
    );
    snackOrb.position.set(0, 1.32, 0);
    snackTable.add(tableTop, tableLeg, snackOrb);
    registerProp('snack_table', snackTable, [3.5, 0, -0.5], 'the Earth snack table');

    // 3. Signal Beacon
    const beacon = new THREE.Group();
    beacon.position.set(3.2, 0, 2.8);
    const base = new THREE.Mesh(
      new THREE.CylinderGeometry(0.65, 0.8, 0.35, 20),
      new THREE.MeshStandardMaterial({{ color: 0x1e293b }})
    );
    base.position.y = 0.175;
    const crystal = new THREE.Mesh(
      new THREE.ConeGeometry(0.45, 1.1, 6),
      new THREE.MeshStandardMaterial({{ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.6 }})
    );
    crystal.position.y = 1.15;
    beacon.add(base, crystal);
    registerProp('beacon', beacon, [1.8, 0, 2.3], 'the orbital signal beacon');

    // 4. Cat Shrine
    const catShrine = new THREE.Group();
    catShrine.position.set(-3.2, 0, 2.8);
    const ped = new THREE.Mesh(
      new THREE.BoxGeometry(1.3, 0.85, 1.3),
      new THREE.MeshStandardMaterial({{ color: 0x312e81 }})
    );
    ped.position.y = 0.425;
    const catHead = new THREE.Mesh(
      new THREE.SphereGeometry(0.38, 20, 20),
      new THREE.MeshStandardMaterial({{ color: 0xf472b6 }})
    );
    catHead.position.y = 1.25;
    const earL = new THREE.Mesh(new THREE.ConeGeometry(0.14, 0.28, 4), new THREE.MeshStandardMaterial({{ color: 0xf472b6 }}));
    earL.position.set(-0.22, 1.62, 0);
    earL.rotation.z = 0.25;
    const earR = earL.clone();
    earR.position.x = 0.22;
    earR.rotation.z = -0.25;
    catShrine.add(ped, catHead, earL, earR);
    registerProp('cat_shrine', catShrine, [-1.8, 0, 2.3], 'the Earth cat pedestal');

    // Build Mista-mista (cute alien!)
    const mista = new THREE.Group();
    const bodyMat = new THREE.MeshStandardMaterial({{ color: 0x4ade80, roughness: 0.4 }});
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 0.55, 8, 16), bodyMat);
    torso.position.y = 0.85;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.56, 24, 24), bodyMat);
    head.scale.set(1.12, 0.95, 1.0);
    head.position.y = 1.65;

    const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x090d16, roughness: 0.1 }});
    const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.13, 14, 14), eyeMat);
    eyeL.scale.set(0.85, 1.25, 0.6);
    eyeL.position.set(-0.2, 1.7, 0.48);
    const eyeR = eyeL.clone();
    eyeR.position.x = 0.2;

    const antennaStem = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.45), bodyMat);
    antennaStem.position.set(0, 2.25, 0);
    const antennaTip = new THREE.Mesh(
      new THREE.SphereGeometry(0.11, 12, 12),
      new THREE.MeshStandardMaterial({{ color: 0xfef08a, emissive: 0xfacc15, emissiveIntensity: 0.8 }})
    );
    antennaTip.position.set(0, 2.5, 0);

    const footMat = new THREE.MeshStandardMaterial({{ color: 0x166534 }});
    const footL = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 12), footMat);
    footL.scale.set(1, 0.65, 1.3);
    footL.position.set(-0.22, 0.18, 0.08);
    const footR = footL.clone();
    footR.position.x = 0.22;

    mista.add(torso, head, eyeL, eyeR, antennaStem, antennaTip, footL, footR);
    mista.traverse(c => {{ if (c.isMesh) c.castShadow = true; }});
    mista.position.set(0, 0, 0);
    scene.add(mista);

    // Movement & interaction state
    let activeTargetKey = STATE.latest.world_target || 'easel';
    let goalPos = props[activeTargetKey].standPos.clone();
    let arrived = false;

    function setDestination(key) {{
      if (!props[key]) return;
      activeTargetKey = key;
      goalPos = props[key].standPos.clone();
      arrived = false;
      statusEl.textContent = `Walking to ${{props[key].label}}...`;
    }}

    setDestination(activeTargetKey);

    // Tap prop in 3D world to send Mista-mista over there!
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    renderer.domElement.addEventListener('pointerup', (e) => {{
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactables, false);
      if (hits.length > 0) {{
        const key = hits[0].object.userData.propKey;
        if (key) setDestination(key);
      }}
    }});

    // Past logs drawer
    const toggleBtn = document.getElementById('toggle-logs');
    const drawer = document.getElementById('logs-drawer');
    drawer.innerHTML = STATE.recentLogs.map(item => `
      <div class="log-item">
        <strong>${{item.time}}</strong> • <em>${{item.action_label || item.world_target}}</em>
        <div>"${{item.thought}}"</div>
      </div>
    `).join('');
    toggleBtn.addEventListener('click', () => drawer.classList.toggle('open'));

    const clock = new THREE.Clock();
    function animate() {{
      requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      // Gentle prop animations
      snackOrb.position.y = 1.32 + Math.sin(t * 2.5) * 0.08;
      snackOrb.rotation.y = t * 1.4;
      crystal.rotation.y = t * 1.8;
      catHead.rotation.y = Math.sin(t * 1.2) * 0.25;

      // Walk Mista-mista toward goalPos
      const dx = goalPos.x - mista.position.x;
      const dz = goalPos.z - mista.position.z;
      const dist = Math.hypot(dx, dz);

      if (dist > 0.12) {{
        const speed = 2.6 * Math.min(clock.getDelta(), 0.05);
        mista.position.x += (dx / dist) * speed;
        mista.position.z += (dz / dist) * speed;
        mista.rotation.y = Math.atan2(dx, dz);
        mista.position.y = Math.abs(Math.sin(t * 11)) * 0.14;
        footL.position.z = 0.08 + Math.sin(t * 11) * 0.14;
        footR.position.z = 0.08 - Math.sin(t * 11) * 0.14;
      }} else {{
        if (!arrived) {{
          arrived = true;
          const label = activeTargetKey === STATE.latest.world_target
            ? (STATE.latest.action_label || `interacting with ${{props[activeTargetKey].label}}`)
            : `checking out ${{props[activeTargetKey].label}}`;
          statusEl.textContent = `👽 ${{label}}`;
        }}
        // Face prop & do happy interaction bounce
        const propPos = props[activeTargetKey].group.position;
        mista.rotation.y = Math.atan2(propPos.x - mista.position.x, propPos.z - mista.position.z);
        mista.position.y = Math.abs(Math.sin(t * 4)) * 0.08;
        footL.position.z = 0.08;
        footR.position.z = 0.08;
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
