from flask import Flask, render_template, request, jsonify, abort, redirect
from urllib.parse import urlencode
import requests, re, json, os, sqlite3, random, math, time

app = Flask(__name__)
API_KEY = os.environ.get("RAWG_KEY", "f02a7da04d6044b481bf8f2dd3cf8c7d")
HEADERS = {"User-Agent": "Pixelport/1.0 (low-spec game checker)"}

_CACHE = {}
def cached(key, ttl, fn):
    now = time.time()
    if key in _CACHE and now - _CACHE[key][0] < ttl:
        return _CACHE[key][1]
    val = fn()
    _CACHE[key] = (now, val)
    return val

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
    {"name": "Luanti", "tag": "Free Minecraft Alt", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4c/Minetest_logo.png/512px-Minetest_logo.png", "url": "https://www.luanti.org/downloads/"},
    {"name": "Fortnite", "tag": "Free-to-Play", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/Fortnite_F_lettermark_logo.png/512px-Fortnite_F_lettermark_logo.png", "url": "https://store.epicgames.com/en-US/p/fortnite"},
    {"name": "Valorant", "tag": "Free-to-Play FPS", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/Valorant_logo_-_pink_color_version.svg/512px-Valorant_logo_-_pink_color_version.svg.png", "url": "https://playvalorant.com/"},
    {"name": "CS2", "tag": "Free on Steam", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/6b/Counter-Strike_2_logo.svg/512px-Counter-Strike_2_logo.svg.png", "url": "https://store.steampowered.com/app/730/CounterStrike_2/"},
    {"name": "Epic Free Weekly", "tag": "Claim Free Games", "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/26/Epic_Games_logo.svg/512px-Epic_Games_logo.svg.png", "url": "https://store.epicgames.com/en-US/free-games"}
]

GENRES = [
    {"slug": "action", "name": "Action", "icon": "⚔️", "img": "https://images.unsplash.com/photo-1542751371-adc38448a05e?w=300&q=60"},
    {"slug": "role-playing-games-rpg", "name": "RPG", "icon": "🧙", "img": "https://images.unsplash.com/photo-1511512578047-dfb367046420?w=300&q=60"},
    {"slug": "strategy", "name": "Strategy", "icon": "♟️", "img": "https://images.unsplash.com/photo-1611996575749-79a3a250f948?w=300&q=60"},
    {"slug": "simulation", "name": "Simulation", "icon": "🚜", "img": "https://images.unsplash.com/photo-1580234811497-9df7fd2f357e?w=300&q=60"},
    {"slug": "adventure", "name": "Adventure", "icon": "🗺️", "img": "https://images.unsplash.com/photo-1552820728-8b83bb6b773f?w=300&q=60"},
    {"slug": "puzzle", "name": "Puzzle", "icon": "🧩", "img": "https://images.unsplash.com/photo-1610890716171-6b1bb98ffd09?w=300&q=60"},
    {"slug": "racing", "name": "Racing", "icon": "🏎️", "img": "https://images.unsplash.com/photo-1503736334956-4c8f8e92946d?w=300&q=60"},
    {"slug": "horror", "name": "Horror", "icon": "👻", "img": "https://images.unsplash.com/photo-1505635552518-3448ff116af3?w=300&q=60"}
]

SORTS = [
    ("best", "Best Match"), ("popular", "Most Popular"),
    ("rated", "Highest Rated"), ("newest", "Newest"),
    ("hidden", "Hidden Gems")
]

STORE_PRIORITY = ["Fanatical", "Humble", "G2A", "Steam"]
DECK_SPECS = {"cpu": "Steam Deck APU", "gpu": "Steam Deck RDNA2", "ram": 16}

STORE_ID_MAP = {
    1: ("Steam", "https://store.steampowered.com/"),
    2: ("Xbox", "https://www.xbox.com/"),
    3: ("PlayStation", "https://store.playstation.com/"),
    5: ("GOG", "https://www.gog.com/"),
    11: ("Epic", "https://store.epicgames.com/"),
}

def init_db():
    conn = sqlite3.connect("clicks.db", timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS events
        (id INTEGER PRIMARY KEY, kind TEXT, detail TEXT,
         ts DATETIME DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()
    conn.close()

def log_event(kind, detail):
    try:
        conn = sqlite3.connect("clicks.db", timeout=10)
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

def cpu_score(cpu_low):
    if any(x in cpu_low for x in ["i9", "ryzen 9", "i7", "ryzen 7", "m2"]): return 3
    if any(x in cpu_low for x in ["i5", "ryzen 5", "m1"]): return 2
    if any(x in cpu_low for x in ["i3", "ryzen 3", "celeron", "pentium", "athlon", "n100", "n95", "n4020"]): return 1
    return 1

def gpu_score(gpu_low):
    if any(x in gpu_low for x in ["rtx", "rx 6", "rx 7", "gtx 1660", "gtx 1070", "gtx 1060"]): return 3
    if any(x in gpu_low for x in ["gtx 1050", "gtx 1650", "rx 580", "rx 570", "rx 550", "iris"]): return 2
    if any(x in gpu_low for x in ["intel hd", "uhd", "vega", "integrated", "gt 710", "gt 1030"]): return 1
    return 1

def ram_score(ram):
    if ram >= 16: return 3
    if ram >= 8: return 2
    if ram >= 4: return 1
    return 0

def tier_weight(tier):
    return {"low": 0, "mid": 1, "high": 2, "ultra": 3}.get(tier, 1)

def score_pc(game_name, cpu, gpu, ram):
    cpu_low, gpu_low = cpu.lower(), gpu.lower()
    cs, gs, rs = cpu_score(cpu_low), gpu_score(gpu_low), ram_score(ram)
    score = cs + gs + rs

    base_conf = min(95, max(8, int(score / 9 * 88) + 8))
    fps_raw = max(6, score * 11 + 6)

    def fps_for(level):
        return max(5, int(fps_raw * level))

    fps = {
        "720p Low": fps_for(1.0),
        "1080p Medium": fps_for(0.7),
        "1080p High": fps_for(0.45),
        "1440p Ultra": fps_for(0.28),
    }

    specs = load_specs()
    req = specs.get(game_name.lower().strip())

    base = {
        "confidence": base_conf,
        "fps": fps,
        "fps_raw": fps_raw,
        "turn_off": []
    }

    if req:
        tw = tier_weight(req.get("tier", "mid"))
        need_score = 3 + tw * 2
        if ram < req.get("ram", 4):
            base.update({
                "verdict": "❌ HARD TO RUN",
                "settings": f"Needs at least {req.get('ram')}GB RAM — Very Low / 720p",
                "preview_text": f"{game_name} requires {req.get('ram')}GB RAM minimum.",
                "confidence": max(5, base_conf - 35),
                "fps_raw": max(4, fps_raw // 2),
                "upgrade": suggest_upgrade(cpu, gpu, ram, "RAM"),
                "turn_off": ["Shadows", "Anti-Aliasing", "Post-Processing", "V-Sync"]
            })
            base["fps"] = {"720p Low": max(4, fps_raw // 2)}
            return base
        if score < need_score:
            base.update({
                "verdict": "❌ HARD TO RUN",
                "settings": "Very Low / 720p — low FPS",
                "preview_text": f"{game_name} is heavy for this PC. Turn everything down.",
                "confidence": max(10, base_conf - 20),
                "upgrade": suggest_upgrade(cpu, gpu, ram, "mixed"),
                "turn_off": ["Shadows", "Ambient Occlusion", "Anti-Aliasing", "Motion Blur", "V-Sync"]
            })
            return base
        if score < need_score + 2:
            base.update({
                "verdict": "⚠️ PLAYABLE",
                "settings": "Low Settings — 25–40 FPS",
                "preview_text": f"{game_name} is playable on Low settings.",
                "upgrade": suggest_upgrade(cpu, gpu, ram, "gpu"),
                "turn_off": ["Shadows: Low", "Anti-Aliasing: Off", "Textures: Low", "V-Sync: Off"]
            })
            return base

    if score >= 8:
        base.update({
            "verdict": "✅ CAN RUN SMOOTHLY",
            "settings": "High Settings — 60+ FPS",
            "preview_text": "Smooth gameplay expected on High settings.",
            "upgrade": None
        })
    elif score >= 5:
        base.update({
            "verdict": "⚠️ PLAYABLE",
            "settings": "Medium / Low Settings — 30–45 FPS",
            "preview_text": "Playable gameplay on Medium/Low settings.",
            "upgrade": suggest_upgrade(cpu, gpu, ram, "gpu"),
            "turn_off": ["Shadows: Low", "Anti-Aliasing: Off", "Post-Processing: Low", "Motion Blur: Off"]
        })
    else:
        base.update({
            "verdict": "❌ HARD TO RUN",
            "settings": "Very Low / 720p — low FPS",
            "preview_text": "May struggle on this low-spec PC.",
            "upgrade": suggest_upgrade(cpu, gpu, ram, "mixed"),
            "turn_off": ["Shadows: Off", "Anti-Aliasing: Off", "Textures: Low", "V-Sync: Off", "Motion Blur: Off"]
        })
    return base

def suggest_upgrade(cpu, gpu, ram, weak):
    cpu_low, gpu_low = cpu.lower(), gpu.lower()
    if ram < 8 or weak == "RAM":
        return {"part": "RAM", "tip": "Bump to 8GB (or 16GB if you can). Biggest cheap win."}
    if weak in ("gpu", "mixed") and any(x in gpu_low for x in ["intel hd", "uhd", "vega", "integrated"]):
        return {"part": "GPU", "tip": "A used GTX 1050 Ti or RX 570 (~$40–$70) flips most mid games to ✅."}
    if any(x in cpu_low for x in ["celeron", "n4020", "n100"]):
        return {"part": "CPU", "tip": "An i5-10400 / Ryzen 5 3600 used (~$60–$90) unlocks the whole library."}
    return {"part": "SSD", "tip": "Swap HDD for SSD — +15–30 FPS on load, way snappier. ~$25."}

def roast_pc(cpu, gpu, ram, verdict):
    ram = int(ram)
    if "SMOOTHLY" in verdict:
        return random.choice([
            "Okay rich boy, your PC can run it. Go touch grass before the frames get too smooth.",
            "Look at you flexing real hardware. Don't let it overheat celebrating.",
            "Solid rig. You get a pass today — no roast for the rich.",
            "Your PC said easy. Must be nice having money for once.",
            "Damn, it actually runs smooth. Did you steal this from NASA?",
            "High settings 60 FPS? Bro is playing on easy mode while we suffer.",
            "Your computer just whispered 'I got this.' Respect.",
            "Clean build, smooth frames — don't let it get to your head."
        ])
    if "PLAYABLE" in verdict:
        return random.choice([
            "Congrats, it runs! Just don't breathe near the keyboard while it loads.",
            "Playable, if you enjoy 30 FPS and praying to the gaming gods it doesn't crash.",
            "It'll run — on low settings and high anxiety. Lower everything and accept your fate.",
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

def fetch_yt_id(game, cpu, ram):
    def _fn():
        query = f"{game} {cpu} {ram}gb ram gameplay"
        url = f"https://www.youtube.com/results?search_query={requests.utils.quote(query)}"
        try:
            html = requests.get(url, headers=HEADERS, timeout=5).text
            m = re.search(r'"videoRenderer":\{"videoId":"([a-zA-Z0-9_-]{11})"', html)
            if m:
                return m.group(1)
            m = re.search(r'watch\?v=([a-zA-Z0-9_-]{11})', html)
            if m:
                return m.group(1)
        except Exception as e:
            print("YT ERROR:", e)
        return None
    return cached(f"yt:{game}:{cpu}:{ram}", 3600, _fn)

def get_cheapshark_price_map():
    def _fn():
        try:
            r = requests.get(
                "https://www.cheapshark.com/api/1.0/deals?storeID=1&pageSize=80&sortBy=Deal%20Rating",
                headers=HEADERS, timeout=6
            ).json()
            if isinstance(r, list):
                return {d.get("title", "").lower(): d.get("salePrice") for d in r}
        except Exception as e:
            print("CS ERROR:", e)
        return {}
    return cached("cs_prices", 600, _fn)

def match_price(game_name, price_map, tags):
    tag_names = " ".join([t.get("name", "").lower() for t in (tags or [])])
    if "free to play" in tag_names or "free-to-play" in tag_names:
        return "Free"
    low = game_name.lower()
    if low in price_map:
        v = price_map[low]
        return "Free" if float(v) == 0 else f"${v}"
    for k, v in price_map.items():
        if k.startswith(low) or low.startswith(k):
            return "Free" if float(v) == 0 else f"${v}"
    return "Check price"

def get_real_stores(game_name):
    def _fn():
        try:
            s_url = f"https://api.rawg.io/api/games?key={API_KEY}&search={requests.utils.quote(game_name)}&page_size=1"
            s_res = requests.get(s_url, timeout=6).json()
            if s_res.get("results"):
                g = s_res["results"][0]
                links = []
                for st in (g.get("stores") or []):
                    sid = st.get("store", {}).get("id")
                    sname = st.get("store", {}).get("name", "Store")
                    if sid in STORE_ID_MAP:
                        links.append({"name": STORE_ID_MAP[sid][0], "url": STORE_ID_MAP[sid][1]})
                    else:
                        links.append({"name": sname, "url": f"https://rawg.io/stores/{sid}"})
                if links:
                    return links
        except Exception as e:
            print("STORE ERROR:", e)
        return []
    return cached(f"stores:{game_name.lower()}", 3600, _fn)

def pick_best_store(links):
    if not links:
        return [{"name": "Steam", "url": "https://store.steampowered.com/"}]
    for pref in STORE_PRIORITY:
        for l in links:
            if pref.lower() in l["name"].lower():
                return [l]
    return [links[0]]

def build_store_links_fast(game_name):
    qg = requests.utils.quote(game_name)
    return [
        {"name": "Fanatical", "url": f"https://www.fanatical.com/en/search?search={qg}"},
        {"name": "Humble", "url": f"https://www.humblebundle.com/store/search?search={qg}"},
        {"name": "G2A", "url": f"https://www.g2a.com/search?query={qg}"},
        {"name": "Steam", "url": f"https://store.steampowered.com/search/?term={qg}"},
    ]

def get_fitgirl_link(game_name):
    def _fn():
        q = requests.utils.quote(game_name.strip())
        api_url = f"https://fitgirl-repacks.site/wp-json/wp/v2/posts?search={q}&per_page=5"
        search_url = f"https://fitgirl-repacks.site/?s={q}"
        try:
            r = requests.get(api_url, headers=HEADERS, timeout=6)
            if r.status_code == 200:
                posts = r.json()
                if isinstance(posts, list) and posts:
                    target = game_name.lower().strip()
                    for p in posts:
                        title = (p.get("title", {}).get("rendered") or "").lower()
                        if target in title or title.strip() in target:
                            return p.get("link")
                    first_word = target.split()[0] if target.split() else target
                    for p in posts:
                        slug = (p.get("slug") or "").lower()
                        if first_word in slug:
                            return p.get("link")
                    return posts[0].get("link")
        except Exception as e:
            print("FITGIRL API ERROR:", e)
        return search_url
    return cached(f"fitgirl:{game_name.lower().strip()}", 3600, _fn)

def get_fitgirl_details(game_name):
    """Pull FitGirl repack metadata + mirror links from WP REST API."""
    def _fn():
        empty = {"found": False, "url": None, "repack_size": None, "original_size": None, "features": [], "mirrors": [], "torrent": None}
        q = requests.utils.quote(game_name.strip())
        api_url = f"https://fitgirl-repacks.site/wp-json/wp/v2/posts?search={q}&per_page=5"
        search_url = f"https://fitgirl-repacks.site/?s={q}"
        try:
            r = requests.get(api_url, headers=HEADERS, timeout=7)
            if r.status_code != 200:
                return empty
            posts = r.json()
            if not isinstance(posts, list) or not posts:
                return empty

            target = game_name.lower().strip()
            chosen = None
            for p in posts:
                title = (p.get("title", {}).get("rendered") or "").lower()
                if target in title or title.strip() in target:
                    chosen = p
                    break
            if not chosen:
                first_word = target.split()[0] if target.split() else target
                for p in posts:
                    if first_word in (p.get("slug") or "").lower():
                        chosen = p
                        break
            if not chosen:
                chosen = posts[0]

            content = chosen.get("content", {}).get("rendered") or ""
            link = chosen.get("link") or search_url

            repack_size, original_size = None, None
            m = re.search(r'Repack Size:\s*(?:<[^>]+>)?([^<\n]+)', content)
            if m:
                repack_size = re.sub(r'\s+', ' ', m.group(1)).strip()
            m = re.search(r'Original Size:\s*(?:<[^>]+>)?([^<\n]+)', content)
            if m:
                original_size = re.sub(r'\s+', ' ', m.group(1)).strip()

            features = []
            feat_match = re.search(r'Repack Features.*?<ul>(.*?)</ul>', content, re.IGNORECASE | re.DOTALL)
            if feat_match:
                items = re.findall(r'<li>(.*?)</li>', feat_match.group(1), re.DOTALL)
                for it in items:
                    clean = re.sub(r'<[^>]+>', '', it)
                    clean = re.sub(r'\s+', ' ', clean).strip()
                    if clean and len(clean) < 260:
                        features.append(clean)

            mirrors = []
            host_patterns = [
                ("DataNodes", r'href="(https://datanodes\.to/[^"]+)"'),
                ("FuckingFast", r'href="(https://fuckingfast\.co/[^"]+)"'),
                ("FileKeeper", r'href="(https://filekeeper\.net/[^"]+)"'),
                ("Paste / Multi-part", r'href="(https://paste\.fitgirl-repacks\.site/[^"]+)"'),
            ]
            for label, pat in host_patterns:
                found = re.findall(pat, content, re.IGNORECASE)
                if found:
                    mirrors.append({
                        "name": label,
                        "urls": list(dict.fromkeys(found))[:5]
                    })

            torrent = None
            m_tor = re.search(r'href="(https://[^"]*1337x\.to/torrent/[^"]+)"', content, re.IGNORECASE)
            if m_tor:
                torrent = m_tor.group(1)
            else:
                m_mag = re.search(r'href="(magnet:\?xt=urn:btih:[^"]+)"', content, re.IGNORECASE)
                if m_mag:
                    torrent = m_mag.group(1)

            return {
                "found": True,
                "url": link,
                "repack_size": repack_size,
                "original_size": original_size,
                "features": features[:8],
                "mirrors": mirrors,
                "torrent": torrent
            }
        except Exception as e:
            print("FITGIRL DETAILS ERROR:", e)
            return empty
    return cached(f"fitgirldet:{game_name.lower().strip()}", 3600, _fn)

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
    is_deck = False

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
        "popular": "-added", "rated": "-rating",
        "newest": "-released", "hidden": "-metacritic", "best": ""
    }
    ord_val = ordering_map.get(sort, "")
    if ord_val:
        url += f"&ordering={ord_val}"

    price_map = get_cheapshark_price_map()

    try:
        res = requests.get(url, timeout=6).json()
        if isinstance(res, dict):
            total_count = res.get("count", 0)
            total_pages = max(1, math.ceil(total_count / page_size))
            for g in (res.get("results") or []):
                gname = g.get("name", "Unknown")
                fast_links = build_store_links_fast(gname)
                best_one = pick_best_store(fast_links)
                price_str = match_price(gname, price_map, g.get("tags") or [])
                games.append({
                    "id": g.get("id"),
                    "name": gname,
                    "slug": g.get("slug", ""),
                    "image": g.get("background_image") or "",
                    "rating": round((g.get("rating", 0) or 0) * 20),
                    "reviews": g.get("ratings_count", 0),
                    "price": price_str,
                    "genres": " · ".join([x.get("name", "") for x in (g.get("genres") or [])[:2]]) or "PC Game",
                    "store_links": best_one,
                    "fitgirl_url": get_fitgirl_link(gname),
                    "detail_url": f"/game/{g.get('id')}",
                })
            if games:
                featured_game = games[0]
    except Exception as e:
        print("RAWG ERROR:", e)

    if request.method == "POST":
        game_name_input = request.form.get("game", "").strip()
        is_deck = request.form.get("deck") == "1"
        if is_deck:
            cpu_input = DECK_SPECS["cpu"]
            gpu_input = DECK_SPECS["gpu"]
            ram = DECK_SPECS["ram"]
            ram_input = "16"
        else:
            cpu_input = request.form.get("cpu", "").strip()
            gpu_input = request.form.get("gpu", "").strip()
            ram_input = request.form.get("ram", "0").strip()
            try:
                ram = int(ram_input) if ram_input else 0
            except ValueError:
                ram = 0

        selected_game = game_name_input
        result = score_pc(game_name_input, cpu_input, gpu_input, ram)
        if is_deck:
            result["confidence"] = min(98, result["confidence"] + 6)
            result["preview_text"] += " (Steam Deck profile)"
        roast = roast_pc(cpu_input, gpu_input, ram, result["verdict"])

        query_text = f"{game_name_input} {cpu_input} {ram}gb ram gameplay"
        yt_search_link = f"https://www.youtube.com/results?search_query={requests.utils.quote(query_text)}"
        youtube_id = fetch_yt_id(game_name_input, cpu_input, ram)

        store_links = pick_best_store(get_real_stores(game_name_input)) or pick_best_store(build_store_links_fast(game_name_input))
        log_event("check", game_name_input)

    if not featured_game:
        featured_game = {"name": "Bloons TD 6", "image": "https://cdn.akamai.steamstatic.com/steam/apps/960090/header.jpg"}

    return render_template(
        "index.html",
        games=games, query=q, tab=tab, genre=genre, sort=sort,
        page=page, total_pages=total_pages, total_count=total_count,
        genres=GENRES, sorts=SORTS,
        result=result, selected_game=selected_game,
        youtube_id=youtube_id, yt_search_link=yt_search_link,
        cpus=CPU_LIST, gpus=GPU_LIST, game_list=GAME_LIST,
        roast=roast, store_links=store_links, free_games=FREE_GAMES,
        featured_game=featured_game,
        game_value=game_name_input, cpu_value=cpu_input,
        gpu_value=gpu_input, ram_value=ram_input, is_deck=is_deck
    )

@app.route("/game/<int:game_id>")
def game_detail(game_id):
    init_db()
    log_event("detail", str(game_id))

    try:
        g = requests.get(
            f"https://api.rawg.io/api/games/{game_id}?key={API_KEY}",
            timeout=6
        ).json()
    except Exception as e:
        print("DETAIL ERROR:", e)
        abort(404)

    if not g or "id" not in g:
        abort(404)

    name = g.get("name", "Unknown")
    price_map = get_cheapshark_price_map()
    price_str = match_price(name, price_map, g.get("tags") or [])
    fast_links = build_store_links_fast(name)
    best_one = pick_best_store(fast_links)
    screenshots = [s.get("image") for s in (g.get("screenshots") or [])[:3]]
    developers = ", ".join([d.get("name", "") for d in (g.get("developers") or [])]) or "—"
    publishers = ", ".join([p.get("name", "") for p in (g.get("publishers") or [])]) or "—"

    game = {
        "id": g.get("id"),
        "name": name,
        "image": g.get("background_image") or "",
        "rating": round((g.get("rating", 0) or 0) * 20),
        "reviews": g.get("ratings_count", 0),
        "genres": " · ".join([x.get("name", "") for x in (g.get("genres") or [])[:3]]) or "PC Game",
        "price": price_str,
        "developer": developers,
        "publisher": publishers,
        "release": g.get("released") or "—",
        "description": g.get("description_raw") or "No description available.",
        "screenshots": screenshots,
        "store_links": best_one,
        "fitgirl_url": get_fitgirl_link(name),
        "fitgirl": get_fitgirl_details(name),
    }

    result = None
    roast = None
    cpu_value = request.args.get("cpu", "")
    gpu_value = request.args.get("gpu", "")
    ram_value = request.args.get("ram", "")
    is_deck = request.args.get("deck") == "1"

    if request.args.get("checked") == "1":
        try:
            ram = int(ram_value) if ram_value else 0
        except ValueError:
            ram = 0
        result = score_pc(name, cpu_value, gpu_value, ram)
        if is_deck:
            result["confidence"] = min(98, result["confidence"] + 6)
            result["preview_text"] += " (Steam Deck profile)"
        roast = roast_pc(cpu_value, gpu_value, ram, result["verdict"])

    return render_template(
        "game.html",
        game=game,
        cpus=CPU_LIST, gpus=GPU_LIST,
        result=result, roast=roast,
        selected_game=name,
        cpu_value=cpu_value, gpu_value=gpu_value, ram_value=ram_value,
        is_deck=is_deck
    )

@app.route("/game/<int:game_id>/check", methods=["POST"])
def game_detail_check(game_id):
    is_deck = request.form.get("deck") == "1"
    if is_deck:
        cpu_input = DECK_SPECS["cpu"]
        gpu_input = DECK_SPECS["gpu"]
        ram_input = "16"
        ram = 16
    else:
        cpu_input = request.form.get("cpu", "").strip()
        gpu_input = request.form.get("gpu", "").strip()
        ram_input = request.form.get("ram", "0").strip()
        try:
            ram = int(ram_input) if ram_input else 0
        except ValueError:
            ram = 0

    try:
        g = requests.get(
            f"https://api.rawg.io/api/games/{game_id}?key={API_KEY}",
            timeout=6
        ).json()
    except Exception:
        abort(404)
    name = g.get("name", "Unknown")

    result = score_pc(name, cpu_input, gpu_input, ram)
    if is_deck:
        result["confidence"] = min(98, result["confidence"] + 6)
        result["preview_text"] += " (Steam Deck profile)"
    roast = roast_pc(cpu_input, gpu_input, ram, result["verdict"])
    log_event("check", name)

    params = urlencode({
        "cpu": cpu_input, "gpu": gpu_input, "ram": ram_input,
        "deck": "1" if is_deck else "0",
        "checked": "1"
    })
    return redirect(f"/game/{game_id}?{params}")

@app.route("/track", methods=["POST"])
def track():
    data = request.get_json(silent=True) or {}
    log_event("store_click", f"{data.get('store','unknown')}:{data.get('game','unknown')}")
    return jsonify({"ok": True})

@app.route("/stats")
def stats():
    init_db()
    conn = sqlite3.connect("clicks.db", timeout=10)
    views = conn.execute("SELECT COUNT(*) FROM events WHERE kind='view'").fetchone()[0]
    checks = conn.execute("SELECT COUNT(*) FROM events WHERE kind='check'").fetchone()[0]
    clicks = conn.execute("SELECT COUNT(*) FROM events WHERE kind='store_click'").fetchone()[0]
    conn.close()
    return jsonify({"views": views, "checks": checks, "store_clicks": clicks})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
