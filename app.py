from flask import Flask, render_template, request
import requests, re

app = Flask(__name__)
API_KEY = "f02a7da04d6044b481bf8f2dd3cf8c7d"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def score_pc(cpu, gpu, ram):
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
        result = score_pc(cpu, gpu, ram)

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
        yt_search_link=yt_search_link
    )

if __name__ == "__main__":
    app.run(debug=True)
