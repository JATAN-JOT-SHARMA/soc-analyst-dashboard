import asyncio
import json
import random
import socket
import requests
from datetime import datetime
from urllib.parse import urlparse
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

app = FastAPI()

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Real-Time Cyber Defense Center</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    
    <style>
        :root {
            --bg-main: #0a0f18; --bg-panel: #111827; --bg-header: #1f2937;
            --border: #374151; --text-main: #e5e7eb; --text-muted: #9ca3af;
            --green: #10b981; --red: #ef4444; --orange: #f59e0b; --yellow: #eab308; --blue: #3b82f6;
            --font-mono: 'Courier New', Courier, monospace;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: var(--bg-main); color: var(--text-main); font-family: 'Segoe UI', sans-serif; height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
        
        /* Custom Scrollbar */
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }

        /* Top Bar */
        .top-bar { display: flex; justify-content: space-between; align-items: center; padding: 10px 20px; background: var(--bg-header); border-bottom: 1px solid var(--border); font-size: 14px; font-weight: bold; z-index: 1000; flex-wrap: wrap; gap: 10px;}
        .target-input-container { display: flex; gap: 10px; align-items: center; flex-wrap: wrap;}
        .target-input { background: #000; color: var(--green); border: 1px solid var(--border); padding: 8px 12px; border-radius: 4px; font-family: var(--font-mono); width: 250px; outline: none; font-size: 14px;}
        .target-input:focus { border-color: var(--blue); }
        .btn { background: var(--blue); color: white; border: none; padding: 8px 15px; border-radius: 4px; cursor: pointer; font-weight: bold; transition: 0.2s; font-size: 14px;}
        .btn:hover { background: #2563eb; box-shadow: 0 0 10px var(--blue); }
        
        .status-dot { display: inline-block; width: 10px; height: 10px; background: var(--green); border-radius: 50%; margin-right: 5px; animation: pulse 2s infinite; }
        .status-dot.inactive { background: var(--red); animation: none; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }

        /* Grid Layout - FIXED FOR RESPONSIVENESS */
        .dashboard { display: grid; grid-template-columns: 1fr 1fr 1fr; grid-template-rows: 60% 40%; gap: 10px; padding: 10px; flex-grow: 1; height: calc(100vh - 60px); min-height: 0; }
        .panel { background: var(--bg-panel); border: 1px solid var(--border); border-radius: 4px; display: flex; flex-direction: column; overflow: hidden; min-height: 0; }
        .panel-header { padding: 8px 12px; background: var(--bg-header); border-bottom: 1px solid var(--border); font-size: 12px; font-weight: bold; display: flex; justify-content: space-between; z-index: 10; flex-shrink: 0;}
        .panel-content { padding: 10px; flex-grow: 1; overflow-y: auto; position: relative; min-height: 0; }

        /* Map */
        #map { width: 100%; height: 100%; background: #0a0f18; }
        .leaflet-container { background: #0a0f18; font-family: inherit; }
        
        .target-marker { 
            width: 20px; height: 20px; border-radius: 50%; background: var(--blue); 
            box-shadow: 0 0 20px 5px var(--blue); border: 2px solid white;
            animation: pulse-blue 2s infinite; z-index: 1000;
        }
        @keyframes pulse-blue { 0% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.7); } 70% { box-shadow: 0 0 0 15px rgba(59, 130, 246, 0); } 100% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0); } }
        
        .attack-path { stroke-dasharray: 1000; stroke-dashoffset: 1000; animation: dash 1.5s linear forwards; }
        @keyframes dash { to { stroke-dashoffset: 0; } }

        .map-overlay { position: absolute; top: 10px; left: 10px; background: rgba(17, 24, 39, 0.85); border: 1px solid var(--border); padding: 8px; border-radius: 4px; z-index: 1000; font-size: 10px; pointer-events: none; }
        .map-overlay div { margin-bottom: 4px; display: flex; align-items: center; gap: 8px; }
        .legend-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
        
        .attack-log-overlay { position: absolute; bottom: 10px; left: 10px; background: rgba(17, 24, 39, 0.85); border: 1px solid var(--border); padding: 8px; border-radius: 4px; z-index: 1000; font-family: var(--font-mono); font-size: 10px; width: 220px; height: 80px; overflow: hidden; pointer-events: none; }
        .attack-log-line { color: var(--text-muted); margin-bottom: 2px; animation: fadeIn 0.5s; }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

        /* Tables */
        table { width: 100%; border-collapse: collapse; font-size: 10px; font-family: var(--font-mono); text-align: left; table-layout: fixed; }
        th { color: var(--text-muted); padding-bottom: 5px; border-bottom: 1px solid var(--border); }
        td { padding: 4px 2px; border-bottom: 1px solid rgba(255,255,255,0.05); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}
        .term-log { color: var(--green); }
        .term-alert { color: var(--red); }

        /* Events Feed */
        .event-item { display: flex; align-items: center; background: rgba(255,255,255,0.02); border: 1px solid #1f2937; padding: 8px; margin-bottom: 8px; font-size: 11px; animation: slideIn 0.3s ease-out; }
        @keyframes slideIn { from { transform: translateX(-20px); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
        .sev-badge { padding: 2px 6px; border-radius: 3px; font-size: 9px; font-weight: bold; width: 60px; text-align: center; margin-right: 10px; flex-shrink:0;}
        .sev-CRITICAL { border: 1px solid var(--red); color: var(--red); background: rgba(239, 68, 68, 0.1); }
        .sev-HIGH { border: 1px solid var(--orange); color: var(--orange); background: rgba(245, 158, 11, 0.1); }
        .sev-MEDIUM { border: 1px solid var(--yellow); color: var(--yellow); background: rgba(234, 179, 8, 0.1); }

        /* Charts */
        .chart-box { flex: 1; background: rgba(0,0,0,0.3); border: 1px solid var(--border); border-radius: 3px; padding: 5px; height: 100px; position: relative; }

        /* Incident Response */
        .ticket-item { display: flex; align-items: center; justify-content: space-between; background: rgba(255,255,255,0.03); padding: 8px; margin-bottom: 5px; font-size: 11px; border-left: 3px solid var(--red); border-radius: 2px; }
        .ticket-id { color: var(--blue); font-family: var(--font-mono); font-weight: bold; width: 50px; }
        .ticket-status { flex-grow: 1; padding-left: 10px; color: var(--text-main); }
        .ticket-progress { width: 80px; height: 4px; background: #333; border-radius: 2px; overflow: hidden; flex-shrink:0;}
        .ticket-progress-fill { height: 100%; background: var(--orange); width: 30%; transition: width 0.3s; }

        /* Responsive adjustments */
        @media (max-width: 1024px) {
            .dashboard { grid-template-columns: 1fr 1fr; grid-template-rows: auto auto auto; overflow-y: auto; }
            .panel { min-height: 300px; }
            .panel:nth-child(3) { grid-row: span 1; grid-column: span 2; }
        }
        @media (max-width: 768px) {
            .dashboard { grid-template-columns: 1fr; }
            .panel:nth-child(3) { grid-column: span 1; }
            .target-input { width: 100%; }
        }
    </style>
</head>
<body>

    <div class="top-bar">
        <div>🛡️ CYBER DEFENSE CENTER</div>
        <div class="target-input-container">
            <span style="font-size: 12px; color: var(--text-muted);">TARGET:</span>
            <input type="text" id="target-url" class="target-input" placeholder="Enter URL (e.g., google.com)" value="google.com">
            <button class="btn" onclick="startSimulation()">Simulate Attack</button>
        </div>
        <div><span id="status-dot" class="status-dot inactive"></span> <span id="conn-status">IDLE</span></div>
    </div>

    <div class="dashboard">
        <!-- Map Panel -->
        <div class="panel">
            <div class="panel-header">
                <span>LIVE THREAT MAP</span>
                <span>ATTACKS: <span id="attack-count" style="color:var(--red)">0</span>/min</span>
            </div>
            <div class="panel-content" style="padding:0; overflow:hidden;">
                <div id="map"></div>
                <div class="map-overlay">
                    <div><span class="legend-dot" style="background:var(--blue)"></span> Target</div>
                    <div><span class="legend-dot" style="background:var(--red)"></span> Critical</div>
                    <div><span class="legend-dot" style="background:var(--orange)"></span> High</div>
                    <div><span class="legend-dot" style="background:var(--yellow)"></span> Medium</div>
                </div>
                <div class="attack-log-overlay" id="attack-log-overlay">
                    <div style="color:var(--text-main); border-bottom:1px solid var(--border); padding-bottom:2px; margin-bottom:4px;">Live Intercepts</div>
                </div>
            </div>
        </div>

        <!-- Traffic Logs Panel -->
        <div class="panel">
            <div class="panel-header"><span>NETWORK TRAFFIC LOGS</span></div>
            <div class="panel-content" style="padding:0;">
                <table>
                    <thead><tr><th style="width:20%">Time</th><th style="width:25%">Source IP</th><th style="width:25%">Dest IP</th><th style="width:10%">Port</th><th style="width:20%">Action</th></tr></thead>
                    <tbody id="log-body"></tbody>
                </table>
            </div>
        </div>

        <!-- Events Feed Panel -->
        <div class="panel" style="grid-row: span 2;">
            <div class="panel-header"><span>SECURITY EVENTS FEED</span></div>
            <div class="panel-content" id="event-feed"></div>
        </div>

        <!-- Workspace Panel -->
        <div class="panel">
            <div class="panel-header"><span>SOC ANALYST WORKSPACE</span></div>
            <div class="panel-content">
                <div class="chart-box" style="margin-bottom: 5px;">
                    <canvas id="trafficChart"></canvas>
                </div>
                <div class="chart-box">
                    <canvas id="threatChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Incident Response Panel -->
        <div class="panel">
            <div class="panel-header"><span>INCIDENT RESPONSE STATUS</span></div>
            <div class="panel-content">
                <div style="font-size: 11px; margin-bottom: 10px;">Active Tickets: <span id="active-tickets" style="color:var(--blue)">0</span></div>
                <div id="ticket-list"></div>
            </div>
        </div>
    </div>

    <script>
        // Initialize Map
        const map = L.map('map', { zoomControl: false, attributionControl: false }).setView([20, 0], 2);
        L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', { maxZoom: 16 }).addTo(map);
        L.control.zoom({ position: 'bottomright' }).addTo(map);

        let targetMarker = null;
        let targetCircle = null;

        function updateMapTarget(lat, lon, name) {
            if (targetMarker) map.removeLayer(targetMarker);
            if (targetCircle) map.removeLayer(targetCircle);

            const customIcon = L.divIcon({
                className: 'custom-icon',
                html: '<div class="target-marker"></div>',
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            });

            targetMarker = L.marker([lat, lon], { icon: customIcon }).addTo(map);
            targetMarker.bindPopup(`<b>TARGET</b><br>${name}`).openPopup();
            
            targetCircle = L.circle([lat, lon], {
                color: '#3b82f6', fillColor: '#3b82f6', fillOpacity: 0.1, radius: 800000
            }).addTo(map);

            setTimeout(() => {
                map.invalidateSize();
                map.flyTo([lat, lon], 3, { duration: 1.5 });
            }, 100);
        }

        // Initialize Charts
        Chart.defaults.color = '#9ca3af';
        Chart.defaults.borderColor = '#374151';

        const ctxTraffic = document.getElementById('trafficChart').getContext('2d');
        const trafficChart = new Chart(ctxTraffic, {
            type: 'line',
            data: { labels: [], datasets: [{ label: 'Traffic', data: [], borderColor: '#10b981', tension: 0.4, borderWidth: 2, pointRadius: 0 }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false, beginAtZero: true } }, animation: false }
        });

        const ctxThreat = document.getElementById('threatChart').getContext('2d');
        const threatChart = new Chart(ctxThreat, {
            type: 'bar',
            data: { labels: ['SQLi', 'XSS', 'Brute', 'DDoS', 'Zero-Day'], datasets: [{ data: [0, 0, 0, 0, 0], backgroundColor: '#ef4444' }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false } }, animation: false }
        });

        // WebSocket Connection
        const ws = new WebSocket(`ws://${window.location.host}/ws`);
        const connStatus = document.getElementById('conn-status');
        const statusDot = document.getElementById('status-dot');
        const attackLogOverlay = document.getElementById('attack-log-overlay');

        ws.onopen = () => { connStatus.textContent = "READY"; };
        ws.onclose = () => { connStatus.textContent = "DISCONNECTED"; statusDot.className = "status-dot inactive"; };

        function startSimulation() {
            const url = document.getElementById('target-url').value;
            if (!url) { alert("Please enter a valid URL."); return; }
            
            connStatus.textContent = "LIVE SIMULATION";
            statusDot.className = "status-dot";
            
            if (ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: "start_simulation", url: url }));
            }
        }

        function addToInterceptLog(text, color) {
            const line = document.createElement('div');
            line.className = 'attack-log-line';
            line.style.color = color;
            line.textContent = `> ${text}`;
            attackLogOverlay.appendChild(line);
            while (attackLogOverlay.children.length > 4) { attackLogOverlay.removeChild(attackLogOverlay.children[1]); }
        }

        function drawAttackArc(startLat, startLon, endLat, endLon, color) {
            const midLat = (startLat + endLat) / 2;
            const midLon = (startLon + endLon) / 2;
            const latlngs = [[startLat, startLon], [midLat + 10, midLon], [endLat, endLon]];
            const polyline = L.polyline(latlngs, { color: color, weight: 2, opacity: 0.8, className: 'attack-path' }).addTo(map);
            const sourceDot = L.circleMarker([startLat, startLon], { radius: 4, color: color, fillColor: color, fillOpacity: 1 }).addTo(map);
            const ripple = L.circleMarker([endLat, endLon], { radius: 5, color: color, fillColor: 'transparent', weight: 2 }).addTo(map);
            let size = 5;
            const interval = setInterval(() => {
                size += 3;
                ripple.setRadius(size);
                ripple.setStyle({ opacity: Math.max(0, 1 - (size/40)) });
                if (size > 40) clearInterval(interval);
            }, 50);
            setTimeout(() => { map.removeLayer(polyline); map.removeLayer(sourceDot); map.removeLayer(ripple); }, 2500);
        }

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.command === "clear_ui") {
                document.getElementById('event-feed').innerHTML = "";
                document.getElementById('log-body').innerHTML = "";
                document.getElementById('ticket-list').innerHTML = "";
                document.getElementById('active-tickets').textContent = "0";
                document.getElementById('attack-count').textContent = "0";
                attackLogOverlay.innerHTML = '<div style="color:var(--text-main); border-bottom:1px solid var(--border); padding-bottom:2px; margin-bottom:4px;">Live Intercepts</div>';
                threatChart.data.datasets[0].data = [0, 0, 0, 0, 0];
                threatChart.update();
                return;
            }

            if (data.stats) document.getElementById('attack-count').textContent = data.stats.attacks_per_min;
            
            if (data.traffic) {
                trafficChart.data.datasets[0].data = data.traffic;
                trafficChart.data.labels = data.traffic.map((_, i) => i);
                trafficChart.update();
            }

            if (data.target_info) { updateMapTarget(data.target_info.lat, data.target_info.lon, data.target_info.url); }
            
            if (data.attack_geo) {
                const color = data.attack_geo.type === 'critical' ? '#ef4444' : data.attack_geo.type === 'high' ? '#f59e0b' : '#eab308';
                drawAttackArc(data.attack_geo.src_lat, data.attack_geo.src_lon, data.attack_geo.dst_lat, data.attack_geo.dst_lon, color);
                addToInterceptLog(`INBOUND ${data.attack_geo.type.toUpperCase()} from ${data.attack_geo.city}`, color);
            }

            if (data.logs) {
                const logBody = document.getElementById('log-body');
                data.logs.forEach(log => {
                    const row = document.createElement('tr');
                    const actionColor = log.action === 'Blocked' ? 'term-alert' : 'term-log';
                    row.innerHTML = `<td>${log.time}</td><td>${log.src}</td><td>${log.dst}</td><td>${log.proto}</td><td class="${actionColor}">${log.action}</td>`;
                    logBody.prepend(row);
                });
                while (logBody.rows.length > 15) { logBody.deleteRow(-1); }
            }

            if (data.event) {
                const feed = document.getElementById('event-feed');
                const item = document.createElement('div');
                item.className = 'event-item';
                item.innerHTML = `<div class="sev-badge sev-${data.event.severity}">${data.event.severity}</div><div style="flex-grow:1;"><div>${data.event.description}</div><div style="color:var(--text-muted); font-size:9px;">${data.event.time}</div></div>`;
                feed.prepend(item);
                
                let idx = 0;
                if (data.event.description.includes('XSS')) idx = 1;
                if (data.event.description.includes('Brute')) idx = 2;
                if (data.event.description.includes('DDoS')) idx = 3;
                if (data.event.description.includes('Zero-Day')) idx = 4;
                threatChart.data.datasets[0].data[idx] += 1;
                threatChart.update();

                while (feed.children.length > 10) { feed.removeChild(feed.lastChild); }
            }

            if (data.event && data.event.severity === 'CRITICAL') {
                const ticketList = document.getElementById('ticket-list');
                const ticket = document.createElement('div');
                ticket.className = 'ticket-item';
                ticket.innerHTML = `<div class="ticket-id">${data.event.id}</div><div class="ticket-status">Investigating...</div><div class="ticket-progress"><div class="ticket-progress-fill"></div></div>`;
                ticketList.prepend(ticket);
                document.getElementById('active-tickets').textContent = ticketList.children.length;
                while (ticketList.children.length > 20) { ticketList.removeChild(ticketList.lastChild); }
            }
        };

        window.addEventListener('resize', () => { map.invalidateSize(); });
    </script>
</body>
</html>
"""

# --- Data & Simulation Logic ---
ATTACK_ORIGINS = [
    {"city": "Beijing", "lat": 39.9042, "lon": 116.4074, "weight": 10},
    {"city": "Moscow", "lat": 55.7558, "lon": 37.6173, "weight": 9},
    {"city": "Pyongyang", "lat": 39.0392, "lon": 125.7625, "weight": 8},
    {"city": "Tehran", "lat": 35.6892, "lon": 51.3890, "weight": 7},
    {"city": "São Paulo", "lat": -23.5505, "lon": -46.6333, "weight": 6},
    {"city": "Lagos", "lat": 6.5244, "lon": 3.3792, "weight": 5},
    {"city": "Kyiv", "lat": 50.4501, "lon": 30.5234, "weight": 6},
    {"city": "London", "lat": 51.5074, "lon": -0.1278, "weight": 4},
    {"city": "New York", "lat": 40.7128, "lon": -74.0060, "weight": 4},
    {"city": "Tokyo", "lat": 35.6762, "lon": 139.6503, "weight": 3},
    {"city": "Sydney", "lat": -33.8688, "lon": 151.2093, "weight": 2},
    {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777, "weight": 5},
    {"city": "Jakarta", "lat": -6.2088, "lon": 106.8456, "weight": 4},
    {"city": "Istanbul", "lat": 41.0082, "lon": 28.9784, "weight": 4},
    {"city": "Bucharest", "lat": 44.4268, "lon": 26.1025, "weight": 3},
    {"city": "Ho Chi Minh City", "lat": 10.8231, "lon": 106.6297, "weight": 3}
]
TOTAL_WEIGHT = sum(o['weight'] for o in ATTACK_ORIGINS)

def get_target_location(url):
    try:
        if not url.startswith('http'):
            url = 'http://' + url
        parsed_url = urlparse(url)
        domain = parsed_url.netloc or parsed_url.path.split('/')[0]
        
        if not domain:
            raise ValueError("Could not parse domain")

        ip_address = socket.gethostbyname(domain)
        print(f"Resolved {domain} to {ip_address}")

        response = requests.get(f"http://ip-api.com/json/{ip_address}?fields=status,message,country,city,lat,lon", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                print(f"Geolocated to: {data.get('city')}, {data.get('country')} ({data.get('lat')}, {data.get('lon')})")
                return {"lat": data['lat'], "lon": data['lon']}
            else:
                print(f"Geolocation failed: {data.get('message')}")
        else:
            print(f"API Error: {response.status_code}")

    except Exception as e:
        print(f"Lookup error for {url}: {e}")

    print("Falling back to default location.")
    return {"lat": 40.7128, "lon": -74.0060}

@app.get("/")
async def get():
    return HTMLResponse(HTML_CONTENT)

def generate_event(target_url):
    severities = [("CRITICAL", "red"), ("HIGH", "orange"), ("MEDIUM", "yellow")]
    sev, color = random.choice(severities)
    attacks = [
        f"SQL Injection Attempt on {target_url}/api/login",
        f"Cross-Site Scripting (XSS) detected on {target_url}/search",
        f"Brute Force Attempt on {target_url}/admin",
        f"DDoS traffic spike detected on {target_url}",
        f"Malware payload blocked on {target_url}/upload",
        f"Zero-Day exploit attempt on {target_url}/v2/query"
    ]
    return {
        "id": f"#{random.randint(1000, 9999)}",
        "severity": sev,
        "color": color,
        "description": random.choice(attacks),
        "time": datetime.now().strftime("%H:%M:%S")
    }

def generate_log(target_url):
    ports = ["80", "443", "8080", "22", "3306", "5432", "21"]
    return {
        "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
        "src": f"{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}",
        "dst": target_url.replace("https://", "").replace("http://", "").split('/')[0][:15],
        "proto": random.choice(ports),
        "action": random.choice(["Blocked", "Allowed"]),
        "status": random.choice(["Allowed", "Blocked"])
    }

def weighted_random_origin():
    r = random.uniform(0, TOTAL_WEIGHT)
    upto = 0
    for origin in ATTACK_ORIGINS:
        if upto + origin['weight'] >= r:
            return origin
        upto += origin['weight']
    return ATTACK_ORIGINS[0]

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    simulation_active = False
    current_target = ""
    target_coords = {}

    async def receive_messages():
        nonlocal simulation_active, current_target, target_coords
        try:
            while True:
                message = await websocket.receive_text()
                data = json.loads(message)
                if data.get("type") == "start_simulation":
                    current_target = data.get("url")
                    target_coords = get_target_location(current_target)
                    
                    if simulation_active:
                        await websocket.send_text(json.dumps({"command": "clear_ui"}))
                        await asyncio.sleep(0.1)
                    simulation_active = True
                    print(f"🚀 Simulation STARTED for: {current_target} at {target_coords}")
        except Exception:
            pass

    receive_task = asyncio.create_task(receive_messages())

    try:
        while True:
            if simulation_active:
                traffic_data = [random.randint(10, 100) for _ in range(20)]
                new_event = generate_event(current_target) if random.random() > 0.3 else None
                new_logs = [generate_log(current_target) for _ in range(random.randint(1, 3))]
                attack_geo = None
                if random.random() > 0.2:
                    origin = weighted_random_origin()
                    type_roll = random.random()
                    if type_roll > 0.85: attack_type = "critical"
                    elif type_roll > 0.5: attack_type = "high"
                    else: attack_type = "medium"
                    attack_geo = {
                        "src_lat": origin["lat"], "src_lon": origin["lon"],
                        "dst_lat": target_coords["lat"], "dst_lon": target_coords["lon"],
                        "city": origin["city"],
                        "type": attack_type
                    }

                payload = {
                    "traffic": traffic_data,
                    "event": new_event,
                    "logs": new_logs,
                    "attack_geo": attack_geo,
                    "target_info": {
                        "url": current_target,
                        "lat": target_coords["lat"],
                        "lon": target_coords["lon"]
                    },
                    "stats": {
                        "active_threats": random.randint(5, 25),
                        "attacks_per_min": random.randint(1500, 5000)
                    }
                }
                await websocket.send_text(json.dumps(payload))
                await asyncio.sleep(1.5)
            else:
                await asyncio.sleep(0.5)
    except Exception as e:
        print(f"Client disconnected: {e}")
    finally:
        receive_task.cancel()

if __name__ == "__main__":
    import uvicorn
    print("🚀 Server starting...")
    print("👉 Open your browser and go to: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)