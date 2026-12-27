from flask import Flask, render_template, request, jsonify
import requests, re, json, os, sqlite3, random, math

app = Flask(__name__)
API_KEY = "f02a7da04d6044b481bf8f2dd3cf8c7d"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

CPU_LIST = [
    "Intel Celeron N4020", "Intel Pentium", "AMD Athlon",
    "Intel Core i3-2100", "Intel Core i5-2500K", "Intel Core i7-2600",
    "Intel Core i3-3220", "Intel Core i5-3470", "Intel Core i7-3770",
    "Intel Core i3-4130", "Intel Core i5-4460", "Intel Core i7-4770",
    "Intel Core i5-5300U", "Intel Core i7-5500U",
    "Intel Core i5-6300U", "Intel Core i7-6600U",
    "Intel Core i5-7300U", "Intel Core i7-7600U",
    "Intel Core i3-8100", "Intel Core i5-8400", "Intel Core i7-8700",
    "Intel Core i3-10100", "Intel Core i5-10400", "Intel Core i7-10700",
    "Intel Core i5-11400", "Intel Core i7-11700",
    "Intel Core i5-12400", "Intel Core i7-12700K", "Intel Core i9-13900K",
    "Intel N100", "Intel N95",
    "AMD Ryzen 3 2200G", "AMD Ryzen 3 3200G",
    "AMD Ryzen 5 2600", "AMD Ryzen 5 3600", "AMD Ryzen 5 5600X",
    "AMD Ryzen 7 3700X", "AMD Ryzen 7 5800X",
    "AMD Ryzen 9 5950X", "Apple M1", "Apple M2"
]

GPU_LIST = [
    "Intel HD Graphics 3000", "Intel HD Graphics 4000",
    "Intel HD Graphics 520", "Intel HD Graphics 620",
    "Intel UHD 620", "Intel Iris Xe",
    "AMD Radeon Vega 3", "AMD Radeon Vega 8", "AMD Radeon 660M",
    "GT 710", "GT 1030", "GTX 750 Ti", "GTX 950", "GTX 1050", "GTX 1050 Ti",
    "GTX 1060", "GTX 1650", "GTX 1660 Super", "RTX 2060",
    "RTX 3060", "RTX 3070", "RTX 4070",
    "RX 550", "RX 570", "RX 580", "RX 6600",
    "Apple M1", "Apple M2"
]

GAME_LIST = [
    "GTA V", "GTA IV", "GTA San Andreas", "Minecraft", "Roblox",
    "Valorant", "Fortnite", "PUBG", "Counter-Strike 2", "CS:GO",
    "The Witcher 3", "Cyberpunk 2077", "Red Dead Redemption 2",
    "FIFA 23", "FIFA 19", "PES 2020", "PES 2017", "eFootball 2024",
    "Among Us", "Fall Guys", "Rocket League", "League of Legends",
    "Dota 2", "Portal 2", "Left 4 Dead 2", "Resident Evil 4",
    "God of War", "Forza Horizon 5", "Elden Ring", "Stardew Valley",
    "Terraria", "Bloons TD 6", "Garry's Mod", "Subnautica"
]

FREE_GAMES = [
    {"name": "0 A.D.", "tag": "Open-Source RTS", "image": "https://play0ad.com/images/0ad-logo.png", "url": "https://play0ad.com/download/"},
    {"name": "SuperTuxKart", "tag": "Open-Source Racing", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/44/Supertuxkart_logo.svg/512px-Supertuxkart_logo.svg.png", "url": "https://supertuxkart.net/Download"},
    {"name": "OpenTTD", "tag": "Open-Source Transport", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/OpenTTD_logo.svg/512px-OpenTTD_logo.svg.png", "url": "https://www.openttd.org/downloads/openttd-releases/latest.html"},
    {"name": "Xonotic", "tag": "Open-Source FPS", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/6a/Xonotic_logo.svg/512px-Xonotic_logo.svg.png", "url": "https://xonotic.org/download/"},
    {"name": "Battle for Wesnoth", "tag": "Open-Source Strategy", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/5a/Wesnoth_logo.svg/512px-Wesnoth_logo.svg.png", "url": "https://www.wesnoth.org/#download"},
    {"name": "Minetest / Luanti", "tag": "Free Minecraft Alt", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4c/Minetest_logo.png/512px-Minetest_logo.png", "url": "https://www.luanti.org/downloads/"},
    {"name": "Fortnite", "tag": "Free-to-Play", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/Fortnite_F_lettermark_logo.png/512px-Fortnite_F_lettermark_logo.png", "url": "https://store.epicgames.com/en-US/p/fortnite"},
    {"name": "Valorant", "tag": "Free-to-Play FPS", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Valorant_logo_-_pink_color_version.svg/512px-Valorant_logo_-_pink_color_version.svg.png", "url": "https://playvalorant.com/"},
    {"name": "CS2", "tag": "Free on Steam", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/6b/Counter-Strike_2_logo.svg/512px-Counter-Strike_2_logo.svg.png", "url": "https://store.steampowered.com/app/730/CounterStrike_2/"},
    {"name": "Epic Free Weekly", "tag": "Claim Free Games", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/26/Epic_Games_logo.svg/512px-Epic_Games_logo.svg.png", "url": "https://store.epicgames.com/en-US/free-games"}
]

GENRES = [
    ("action", "Action", "https://cdn.akamai.steamstatic.com/steam/apps/730/header.jpg"),
    ("role-playing-games-rpg", "RPG", "https://cdn.akamai.steamstatic.com/steam/apps/292030/header.jpg"),
    ("strategy", "Strategy", "https://cdn.akamai.steamstatic.com/steam/apps/289070/header.jpg"),
    ("simulation", "Simulation", "https://cdn.akamai.steamstatic.com/steam/apps/413150/header.jpg"),
    ("adventure", "Adventure", "https://cdn.akamai.steamstatic.com/steam/apps/620/header.jpg"),
    ("puzzle", "Puzzle", "https://cdn.akamai.steamstatic.com/steam/apps/400/header.jpg"),
    ("racing", "Racing", "https://cdn.akamai.steamstatic.com/steam/apps/244210/header.jpg"),
    ("horror", "Horror", "https://cdn.akamai.steamstatic.com/steam/apps/883710/header.jpg")
]

SORTS = [
    ("best", "Best Match"), ("popular", "Most Popular"),
    ("rated", "Highest Rated"), ("newest", "Newest"),
    ("hidden", "Hidden Gems")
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
    elif any(x in cpu_low for x in ["i3", "ryzen 3", "celeron", "pentium", "athlon", "n100", "n95", "n4020"]):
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
            return {"verdict": "❌ HARD TO RUN", "settings": f"Needs at least {req['ram']}GB RAM — Very Low / 720p", "preview_text": f"{game_name} requires {req['ram']}GB RAM minimum."}
        if req["tier"] == "high" and score < 8:
            return {"verdict": "❌ HARD TO RUN", "settings": "Very Low / 720p — low FPS", "preview_text": f"{game_name} is heavy for this PC."}
        if req["tier"] == "mid" and score < 5:
            return {"verdict": "⚠️ PLAYABLE", "settings": "Low Settings — 25–35 FPS", "preview_text": f"{game_name} is playable on Low settings."}

    if score >= 8:
        return {"verdict": "✅ CAN RUN SMOOTHLY", "settings": "High Settings — 60+ FPS", "preview_text": "Smooth gameplay expected on High settings."}
    elif score >= 5:
        return {"verdict": "⚠️ PLAYABLE", "settings": "Medium / Low Settings — 30–45 FPS", "preview_text": "Playable gameplay on Medium/Low settings."}
    else:
        return {"verdict": "❌ HARD TO RUN", "settings": "Very Low / 720p — low FPS", "preview_text": "May struggle on this low-spec PC."}

def roast_pc(cpu, gpu, ram, verdict):
    ram = int(ram)
    if "CAN RUN SMOOTHLY" in verdict:
        return random.choice([
            "Okay rich boy, your PC can run it. Go touch grass before the frames get too smooth.",
            "Look at you flexing real hardware. Don't let it overheat celebrating.",
            "Solid rig. You get a pass today—no roast for the rich.",
            "Your PC said easy. Must be nice having money for once.",
            "Damn, it actually runs smooth. Did you steal this from NASA?",
            "High settings 60 FPS? Bro is playing on easy mode while we suffer.",
            "Your computer just whispered I got this. Respect.",
            "Clean build, smooth frames—don't let it get to your head.",
            "You could roast this PC, but it would probably run the roast at 144 FPS.",
            "Congrats, your wallet hurt for a reason. Enjoy the smoothness."
        ])
    if "PLAYABLE" in verdict:
        return random.choice([
            "Congrats, it runs! Just don't breathe near the keyboard while it loads.",
            "Playable, if you enjoy 30 FPS and praying to the gaming gods it doesn't crash.",
            "It'll run—on low settings and high anxiety. Lower everything and accept your fate.",
            "You can play it, but turn graphics down before your laptop starts a jet engine concert.",
            "Technically playable. Turn off shadows and pray to the FPS gods.",
            "Medium settings? More like medium hopes and low expectations.",
            "It runs, but your fan is about to file for overtime."
        ])
    if ram <= 2:
        return random.choice([
            "Two gigabytes of RAM? Bro your PC is running on hopes and prayers. Throw it in the bin.",
            "2GB RAM? Even your toaster is stronger than this thing.",
            "2GB RAM? Your computer has to choose between running the game and running Windows."
        ])
    if ram <= 4:
        return random.choice([
            "Four gigs of RAM? Opening Chrome alone is cardio for this thing. Stop embarrassing yourself.",
            "4GB RAM? You can either open the game or your browser, not both.",
            "4GB RAM in 2026? That's not a gaming PC, that's a PowerPoint machine."
        ])
    if any(x in cpu.lower() for x in ["celeron", "pentium", "athlon", "n4020", "n100", "n95"]):
        return random.choice([
            "That CPU is so old it belongs in a museum, not a gaming setup. Stop playing yourself.",
            "That CPU has no right being near modern games. It's going to explode.",
            "Your CPU is fighting for its life just reading the game title."
        ])
    if any(x in gpu.lower() for x in ["intel hd", "uhd", "integrated"]):
        return random.choice([
            "Integrated graphics? Bro this game is going to turn your laptop into a toaster and cook your dinner.",
            "Integrated GPU? You're about to get 12 FPS and a side of burnt thighs.",
            "That integrated graphics chip is going to melt trying to render the main menu."
        ])
    return "This PC is going to cough smoke trying to run that game. Upgrade or suffer in silence."

def get_youtube_id(game, cpu, ram):
    query = f"{game} {cpu} {ram}gb ram gameplay"
    url = f"https://www.youtube.com/results?search_query={requests.utils.quote(query)}"
    try:
        html = requests.get(url, headers=HEADERS, timeout=4).text
        match = re.search(r'watch\?v=([a-zA-Z0-9_-]{11})', html)
        if match:
            return match.group(1)
    except Exception as e:
        print("YT ERROR:", e)
    return None

def get_cheapshark_price_map():
    try:
        r = requests.get(
            "https://www.cheapshark.com/api/1.0/deals?storeID=1&pageSize=60&sortBy=Deal Rating",
            headers=HEADERS, timeout=4
        ).json()
        if isinstance(r, list):
            return {d.get("title", "").lower(): d.get("salePrice") for d in r}
    except Exception:
        pass
    return {}

def match_price(game_name, price_map, tags):
    tag_names = " ".join([t.get("name", "").lower() for t in (tags or [])])
    if "free to play" in tag_names or "free-to-play" in tag_names:
        return "Free to play"
    low = game_name.lower()
    if low in price_map:
        return f"${price_map[low]}"
    for k, v in price_map.items():
        if low in k or k in low:
            return f"${v}"
    return "Check price"

def get_real_stores(game_name):
    try:
        s_url = f"https://api.rawg.io/api/games?key={API_KEY}&search={requests.utils.quote(game_name)}&page_size=1"
        s_res = requests.get(s_url, timeout=5).json()
        if s_res.get("results"):
            g = s_res["results"][0]
            stores = g.get("stores") or []
            links = []
            for st in stores:
                store_obj = st.get("store", {})
                links.append({
                    "name": store_obj.get("name", "Store"),
                    "url": st.get("url", "")
                })
            if links:
                return links
    except Exception as e:
        print("STORE ERROR:", e)

    q = requests.utils.quote(game_name)
    return [
        {"name": "G2A (Key)", "url": f"https://www.g2a.com/search?query={q}"},
        {"name": "Kinguin (Key)", "url": f"https://www.kinguin.net/catalogsearch/result/?q={q}"},
        {"name": "CDKeys (Key)", "url": f"https://www.cdkeys.com/catalogsearch/result/?q={q}"}
    ]

@app.route("/", methods=["GET", "POST"])
def index():
    init_db()
    log_event("view", "homepage")

    q = request.args.get("q", "").strip()
    tab = request.args.get("tab", "all").strip()
    genre = request.args.get("genre", "").strip()
    sort = request.args.get("sort", "best").strip()
    try:
        page = max(1, int(request.args.get("page", 1)))
    except Exception:
        page = 1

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
    featured_game = None
    total_pages = 1
    total_count = 0

    page_size = 12
    url = f"https://api.rawg.io/api/games?key={API_KEY}&platforms=4&page_size={page_size}&page={page}"

    if q:
        url += f"&search={q}"
    elif tab == "free":
        url += "&tags=free-to-play"
    elif tab == "indie":
        url += "&genres=indie"

    if genre:
        url += f"&genres={genre}"

    ordering_map = {
        "popular": "-added",
        "rated": "-rating",
        "newest": "-released",
        "hidden": "-metacritic",
        "best": ""
    }
    ord_val = ordering_map.get(sort, "")
    if ord_val:
        url += f"&ordering={ord_val}"

    price_map = get_cheapshark_price_map()

    try:
        res = requests.get(url, timeout=5).json()
        if isinstance(res, dict):
            total_count = res.get("count", 0)
            total_pages = max(1, math.ceil(total_count / page_size))
            for g in (res.get("results") or []):
                gname = g.get("name", "Unknown")
                qg = requests.utils.quote(gname)
                fast_links = [
                    {"name": "Steam", "url": f"https://store.steampowered.com/search/?term={qg}"},
                    {"name": "Fanatical", "url": f"https://www.fanatical.com/en/search?search={qg}"},
                    {"name": "Humble", "url": f"https://www.humblebundle.com/store/search?search={qg}"},
                    {"name": "G2A", "url": f"https://www.g2a.com/search?query={qg}"}
                ]
                price_str = match_price(gname, price_map, g.get("tags") or [])
                games.append({
                    "name": gname,
                    "slug": g.get("slug", ""),
                    "image": g.get("background_image", ""),
                    "rating": round((g.get("rating", 0) or 0) * 20),
                    "reviews": g.get("ratings_count", 0),
                    "price": price_str,
                    "genres": " · ".join([x.get("name", "") for x in (g.get("genres") or [])[:2]]) or "PC Game",
                    "store_links": fast_links
                })
            if games:
                featured_game = games[0]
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
        roast = roast_pc(cpu_input, gpu_input, ram, result["verdict"])

        query_text = f"{game_name_input} {cpu_input} {ram}gb ram gameplay"
        yt_search_link = f"https://www.youtube.com/results?search_query={requests.utils.quote(query_text)}"
        youtube_id = get_youtube_id(game_name_input, cpu_input, ram)

        store_links = get_real_stores(game_name_input)
        log_event("check", game_name_input)

        try:
            f_url = f"https://api.rawg.io/api/games?key={API_KEY}&search={requests.utils.quote(game_name_input)}&page_size=1"
            f_res = requests.get(f_url, timeout=5).json()
            if f_res.get("results"):
                fg = f_res["results"][0]
                featured_game = {
                    "name": fg.get("name", game_name_input),
                    "image": fg.get("background_image", "")
                }
        except Exception:
            pass

    if not featured_game:
        featured_game = {"name": "Bloons TD 6", "image": "https://cdn.akamai.steamstatic.com/steam/apps/960090/header.jpg"}

    return render_template(
        "index.html",
        games=games,
        query=q,
        tab=tab,
        genre=genre,
        sort=sort,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
        genres=GENRES,
        sorts=SORTS,
        result=result,
        selected_game=selected_game,
        youtube_id=youtube_id,
        yt_search_link=yt_search_link,
        cpus=CPU_LIST,
        gpus=GPU_LIST,
        game_list=GAME_LIST,
        roast=roast,
        store_links=store_links,
        free_games=FREE_GAMES,
        featured_game=featured_game,
        game_value=game_name_input,
        cpu_value=cpu_input,
        gpu_value=gpu_input,
        ram_value=ram_input
    )

@app.route("/track", methods=["POST"])
def track():
    data = request.get_json(silent=True) or {}
    log_event("store_click", f"{data.get('store','unknown')}:{data.get('game','unknown')}")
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
