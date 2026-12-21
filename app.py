from flask import Flask, render_template, request
import requests, re, json, os

app = Flask(__name__)
API_KEY = "f02a7da04d6044b481bf8f2dd3cf8c7d"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

CPU_LIST = [
    "Intel Core i3-2100", "Intel Core i3-10100", "Intel Core i5-2500K",
    "Intel Core i5-10400", "Intel Core i7-4770", "Intel Core i7-12700K",
    "Intel Core i9-13900K", "AMD Ryzen 3 3200G", "AMD Ryzen 5 3600",
    "AMD Ryzen 5 5600X", "AMD Ryzen 7 5800X", "AMD Ryzen 9 5950X",
    "Intel Celeron", "Intel Pentium", "AMD Athlon"
]

GPU_LIST = [
    "Intel HD Graphics 4000", "Intel UHD 620", "GT 1030", "GTX 750 Ti",
    "GTX 1050", "GTX 1050 Ti", "GTX 1650", "GTX 1660 Super",
    "RTX 2060", "RTX 3060", "RTX 4070", "RX 550", "RX 580", "RX 6600"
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

def load_specs():
    if os.path.exists("specs.json"):
        with open("specs.json") as f:
            return json.load(f)
    return {}

def score_pc(game_name, cpu, gpu, ram):
    cpu_low = cpu.lower()
    gpu_low = gpu.lower()
    score = 0

    if any(x in cpu_low for x in ["i9", "ryzen 9", "i7", "ryzen 7"]):
        score += 3
    elif any(x in cpu_low for x in ["i5", "ryzen 5"]):
        score += 2
    elif any(x in cpu_low for x in ["i3", "ryzen 3", "celeron", "pentium", "athlon"]):
        score += 1

    if any(x in gpu_low for x in ["rtx", "rx 6", "rx 7", "gtx 1660", "gtx 1070"]):
        score += 3
    elif any(x in gpu_low for x in ["gtx 1050", "gtx 1650", "rx 580", "rx 550"]):
        score += 2
    elif any(x in gpu_low for x in ["intel hd", "uhd", "integrated", "gt 710", "gt 1030"]):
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
    q = request.args.get("q", "").strip()
    games = []
    result = None
    selected_game = None
    youtube_id = None
    yt_search_link = ""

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
        game_name = request.form.get("game", "").strip()
        cpu = request.form.get("cpu", "").strip()
        gpu = request.form.get("gpu", "").strip()
        ram = int(request.form.get("ram", 0))

        selected_game = game_name
        result = score_pc(game_name, cpu, gpu, ram)

        query_text = f"{game_name} {cpu} {ram}gb ram gameplay"
        yt_search_link = f"https://www.youtube.com/results?search_query={requests.utils.quote(query_text)}"
        youtube_id = get_youtube_id(game_name, cpu, ram)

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
        game_list=GAME_LIST
    )

if __name__ == "__main__":
    app.run(debug=True)
