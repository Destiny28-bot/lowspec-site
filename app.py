from flask import Flask, render_template, request
import requests, json, os

app = Flask(__name__)
API_KEY = "f02a7da04d6044b481bf8f2dd3cf8c7d"

def load_specs():
    if os.path.exists("specs.json"):
        with open("specs.json") as f:
            return json.load(f)
    return {}

@app.route("/", methods=["GET", "POST"])
def index():
    q = request.args.get("q", "").strip()
    games = []
    spec_result = None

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
                    "price": f"⭐ {g.get('rating', 'N/A')}",
                    "deal_url": f"https://rawg.io/games/{g.get('slug', '')}"
                })
    except Exception as e:
        print("RAWG ERROR:", e)

    if request.method == "POST":
        game_name = request.form.get("game", "")
        ram = int(request.form.get("ram", 0))
        specs = load_specs()
        req = specs.get(game_name.lower().strip())

        if req:
            if ram >= req["ram"]:
                spec_result = f"✅ Can run {game_name} ({req['cpu']} + {req['gpu']})"
            else:
                spec_result = f"❌ Needs at least {req['ram']}GB RAM"
        else:
            if ram >= 4:
                spec_result = f"✅ Likely runs {game_name} on low settings"
            else:
                spec_result = f"⚠️ Low spec PC. Check minimum requirements for {game_name}"

    return render_template("index.html", games=games, query=q, spec_result=spec_result)

if __name__ == "__main__":
    app.run(debug=True)
