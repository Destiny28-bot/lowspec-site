from flask import Flask, render_template, request
import requests, json, os

app = Flask(__name__)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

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

    if q:
        url = f"https://www.cheapshark.com/api/1.0/games?title={q}&limit=20"
        try:
            res = requests.get(url, headers=HEADERS, timeout=10).json()
        except Exception as e:
            print("API ERROR 1:", e)
            res = []
        if isinstance(res, list):
            for g in res:
                games.append({
                    "name": g.get("external", "Unknown"),
                    "image": g.get("thumb", ""),
                    "price": f"${g.get('cheapest', 'N/A')}",
                    "deal_url": f"https://www.cheapshark.com/redirect?dealID={g.get('cheapestDealID', '')}"
                })
    else:
        url = "https://www.cheapshark.com/api/1.0/deals?storeID=1&upperPrice=15&pageSize=20"
        try:
            res = requests.get(url, headers=HEADERS, timeout=10).json()
        except Exception as e:
            print("API ERROR 2:", e)
            res = []
        if isinstance(res, list):
            for g in res:
                games.append({
                    "name": g.get("title", "Unknown"),
                    "image": g.get("thumb", ""),
                    "price": f"${g.get('salePrice', 'N/A')}",
                    "deal_url": f"https://www.cheapshark.com/redirect?dealID={g.get('dealID', '')}"
                })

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
