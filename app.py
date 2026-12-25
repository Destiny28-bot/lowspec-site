from flask import Flask, render_template, request, jsonify
import requests, re, json, os, sqlite3

app = Flask(__name__)
API_KEY = "f02a7da04d6044b481bf8f2dd3cf8c7d"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

CPU_LIST = [
    # Older / low-end
    "Intel Celeron", "Intel Pentium", "AMD Athlon",
    # 2nd-4th gen Intel desktop/laptop
    "Intel Core i3-2100", "Intel Core i5-2500K", "Intel Core i7-2600",
    "Intel Core i3-3220", "Intel Core i5-3470", "Intel Core i7-3770",
    "Intel Core i3-4130", "Intel Core i5-4460", "Intel Core i7-4770",
    # 5th-7th gen laptop U-series (Latitude 7280 etc)
    "Intel Core i5-5300U", "Intel Core i7-5500U",
    "Intel Core i5-6300U", "Intel Core i7-6600U",
    "Intel Core i5-7300U", "Intel Core i7-7600U",
    # 8th-10th gen desktop/laptop
    "Intel Core i3-8100", "Intel Core i5-8400", "Intel Core i7-8700",
    "Intel Core i3-10100", "Intel Core i5-10400", "Intel Core i7-10700",
    # 11th-13th gen
    "Intel Core i5-11400", "Intel Core i7-11700",
    "Intel Core i5-12400", "Intel Core i7-12700K", "Intel Core i9-13900K",
    # AMD Ryzen
    "AMD Ryzen 3 2200G", "AMD Ryzen 3 3200G",
    "AMD Ryzen 5 2600", "AMD Ryzen 5 3600", "AMD Ryzen 5 5600X",
    "AMD Ryzen 7 3700X", "AMD Ryzen 7 5800X",
    "AMD Ryzen 9 5950X",
    # Apple
    "Apple M1", "Apple M2"
]

GPU_LIST = [
    # Integrated Intel
    "Intel HD Graphics 3000", "Intel HD Graphics 4000",
    "Intel HD Graphics 520", "Intel HD Graphics 620",
    "Intel UHD 620", "Intel Iris Xe",
    # Integrated AMD
    "AMD Radeon Vega 3", "AMD Radeon Vega 8", "AMD Radeon 660M",
    # Entry Nvidia
    "GT 710", "GT 1030", "GTX 750 Ti", "GTX 950", "GTX 1050", "GTX 1050 Ti",
    # Mid Nvidia
    "GTX 1060", "GTX 1650", "GTX 1660 Super", "RTX 2060",
    # High Nvidia
    "RTX 3060", "RTX 3070", "RTX 4070",
    # AMD
    "RX 550", "RX 570", "RX 580", "RX 6600",
    # Apple
    "Apple M1", "Apple M2"
]

GAME_LIST = [
    "GTA V", "GTA San Andreas", "GTA Vice City", "Minecraft", "Roblox",
    "Valorant", "Fortnite", "PUBG", "Counter-Strike 2", "CS:GO",
    "The Witcher 3", "Cyberpunk 2077", "Red Dead Redemption 2",
    "EA Sports FC 24", "FIFA 23", "eFootball 2024", "PES 2017",
    "Among Us", "Fall Guys", "Rocket League", "League of Legends",
    "Dota 2", "Portal 2", "Left 4 Dead 2", "Resident Evil 4",
    "God of War", "Free Fire", "Forza Horizon 5", "Elden Ring"
]

STORES = [
    ("Steam", "https://store.steampowered.com/search/?term="),
    ("Epic Games", "https://store.epicgames.com/en-US/browse?q="),
    ("GOG", "https://www.gog.com/en/games?query="),
    ("Humble", "https://www.humblebundle.com/store/search?search="),
    ("Fanatical", "https://www.fanatical.com/en/search?search=")
]

def init_db():
    conn = sqlite3.connect("clicks.db")
    conn.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, kind TEXT, detail TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
    conn.commit()
    conn.close()

def log_event(kind, detail):
    try:
        conn = sqlite3.connect("clicks.db")
        conn.execute("INSERT INTO events (kind, detail) VALUES (?, ?)", (kind, detail))
        conn.commit()
        conn.close()
    except Exception as e:
        print("DB ERROR:", e)

def load_specs():
    if os.path.exists("specs.json"):
        with open("specs.json") as f:
            return json.load(f)
    return {}

def score_pc(game_name, cpu, gpu, ram):
    cpu_low = cpu.lower()
    gpu_low = gpu.lower()
    score = 0

    if any(x in cpu_low for x in ["i9", "ryzen 9", "i7", "ryzen 7", "m2"]):
        score += 3
    elif any(x in cpu_low for x in ["i5", "ryzen 5", "m1"]):
        score += 2
    elif any(x in cpu_low for x in ["i3", "ryzen 3", "celeron", "pentium", "athlon"]):
        score += 1

    if any(x in gpu_low for x in ["rtx", "rx 6", "rx 7", "gtx 1660", "gtx 1070", "gtx 1060"]):
        score += 3
    elif any(x in gpu_low for x in ["gtx 1050", "gtx 1650", "rx 580", "rx 570", "rx 550", "hd graphics 620", "iris"]):
        score += 2
    elif any(x in gpu_low for x in ["intel hd", "uhd", "vega", "integrated", "gt 710", "gt 1030"]):
        score += 1

    if ram >= 16:
        score += 3
    elif ram >= 8:
        score += 2
    elif ram >= 4:
        score += 1

    specs = load_specs()
    req = specs.get(game_name.lower().strip())

    if req:
        if ram < req["ram"]:
            return {
                "verdict": "❌ HARD TO RUN",
                "settings": f"Needs at least {req['ram']}GB RAM — Very Low / 720p",
                "preview_text": f"{game_name} requires {req['ram']}GB RAM minimum."
            }
        if req["tier"] == "high" and score < 8:
            return {
                "verdict": "❌ HARD TO RUN",
                "settings": "Very Low / 720p — low FPS",
                "preview_text": f"{game_name} is heavy for this PC."
            }
        if req["tier"] == "mid" and score < 5:
            return {
                "verdict": "⚠️ PLAYABLE",
                "settings": "Low Settings — 25–35 FPS",
                "preview_text": f"{game_name} is playable on Low settings."
            }

    if score >= 8:
        return {
            "verdict": "✅ CAN RUN SMOOTHLY",
            "settings": "High Settings — 60+ FPS",
            "preview_text": "Smooth gameplay expected on High settings."
        }
    elif score >= 5:
        return {
            "verdict": "⚠️ PLAYABLE",
            "settings": "Medium / Low Settings — 30–45 FPS",
            "preview_text": "Playable gameplay on Medium/Low settings."
        }
    else:
        return {
            "verdict": "❌ HARD TO RUN",
            "settings": "Very Low / 720p — low FPS",
            "preview_text": "May struggle on this low-spec PC."
        }

def roast_pc(cpu, gpu, ram):
    roasts = []
    if ram <= 4:
        roasts.append(f"{ram}GB RAM? Windows alone might crash opening Chrome.")
    if "celeron" in cpu.lower() or "pentium" in cpu.lower() or "athlon" in cpu.lower():
        roasts.append(f"An {cpu} in 2026? That CPU belongs in a museum.")
    if "intel hd" in gpu.lower() or "integrated" in gpu.lower() or "uhd" in gpu.lower():
        roasts.append(f"{gpu}? That graphics chip struggles to render the wallpaper.")
    if ram <= 2:
        roasts.append("2GB RAM? Even your calculator is laughing.")
    if not roasts:
        roasts.append("You actually have decent specs—go buy a game instead of getting roasted.")
    return " ".join(roasts)

def get_youtube_id(game, cpu, ram):
    query = f"{game} {cpu} {ram}gb ram gameplay"
    url = f"https://www.youtube.com/results?search_query={requests.utils.quote(query)}"
    try:
        html = requests.get(url, headers=HEADERS, timeout=10).text
        match = re.search(r'watch\?v=([a-zA-Z0-9_-]{11})', html)
        if match:
            return match.group(1)
    except Exception as e:
        print("YT ERROR:", e)
    return None

@app.route("/", methods=["GET", "POST"])
def index():
    init_db()
    log_event("view", "homepage")

    q = request.args.get("q", "").strip()
    games = []
    result = None
    selected_game = None
    youtube_id = None
    yt_search_link = ""
    roast = None
    store_links = []
    game_name_input = ""
    cpu_input = ""
    gpu_input = ""
    ram_input = ""

    url = f"https://api.rawg.io/api/games?key={API_KEY}&platforms=4&page_size=20"
    if q:
        url += f"&search={q}"

    try:
        res = requests.get(url, timeout=10).json()
        if isinstance(res, dict) and "results" in res:
            for g in res["results"]:
                games.append({
                    "name": g.get("name", "Unknown"),
                    "image": g.get("background_image", ""),
                    "rating": g.get("rating", "N/A"),
                    "url": f"https://rawg.io/games/{g.get('slug', '')}"
                })
    except Exception as e:
        print("RAWG ERROR:", e)

    if request.method == "POST":
        game_name_input = request.form.get("game", "").strip()
        cpu_input = request.form.get("cpu", "").strip()
        gpu_input = request.form.get("gpu", "").strip()
        ram_input = request.form.get("ram", "0")
        ram = int(ram_input) if ram_input else 0

        selected_game = game_name_input
        result = score_pc(game_name_input, cpu_input, gpu_input, ram)
        roast = roast_pc(cpu_input, gpu_input, ram)

        query_text = f"{game_name_input} {cpu_input} {ram}gb ram gameplay"
        yt_search_link = f"https://www.youtube.com/results?search_query={requests.utils.quote(query_text)}"
        youtube_id = get_youtube_id(game_name_input, cpu_input, ram)

        store_links = [
            {"name": name, "url": base + requests.utils.quote(game_name_input)}
            for name, base in STORES
        ]
        log_event("check", game_name_input)

    return render_template(
        "index.html",
        games=games,
        query=q,
        result=result,
        selected_game=selected_game,
        youtube_id=youtube_id,
        yt_search_link=yt_search_link,
        cpus=CPU_LIST,
        gpus=GPU_LIST,
        game_list=GAME_LIST,
        roast=roast,
        store_links=store_links,
        game_value=game_name_input,
        cpu_value=cpu_input,
        gpu_value=gpu_input,
        ram_value=ram_input
    )

@app.route("/track", methods=["POST"])
def track():
    data = request.get_json(silent=True) or {}
    store = data.get("store", "unknown")
    game = data.get("game", "unknown")
    log_event("store_click", f"{store}:{game}")
    return jsonify({"ok": True})

@app.route("/stats")
def stats():
    init_db()
    conn = sqlite3.connect("clicks.db")
    views = conn.execute("SELECT COUNT(*) FROM events WHERE kind='view'").fetchone()[0]
    checks = conn.execute("SELECT COUNT(*) FROM events WHERE kind='check'").fetchone()[0]
    clicks = conn.execute("SELECT COUNT(*) FROM events WHERE kind='store_click'").fetchone()[0]
    conn.close()
    return jsonify({"views": views, "checks": checks, "store_clicks": clicks})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
