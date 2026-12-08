import os, json, sqlite3, datetime, urllib.request, urllib.parse, base64, secrets, time, csv, io, zipfile, unicodedata, threading, hashlib, hmac, requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from functools import wraps
from flask import Flask, render_template, request, redirect, session, flash, g, url_for, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from data import CROPS
from catalog import PRODUCTS
from diseases import treatment
from organic import ORGANIC_METHODS, ORGANIC_SOURCES
from i18n import tr
from mandi import live_prices
from schemes_data import LAST_REVIEWED, SCHEME_CATEGORIES, SCHEMES
from cnn_model import load_model_weights

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
DB, UP = "agro.db", "static/uploads"
os.makedirs(UP, exist_ok=True)
RZP_ID, RZP_SECRET = os.environ.get("RAZORPAY_KEY_ID"), os.environ.get("RAZORPAY_KEY_SECRET")
OWM = os.environ.get("OPENWEATHER_KEY")
TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM = (os.environ.get(k) for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER"))
ADMIN_PHONE = os.environ.get("ADMIN_PHONE", "9999999999")   # register with this number to become admin
STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"]
LOCATION_INDEX = None
LOCATION_INDEX_LOCK = threading.Lock()
app.jinja_env.filters["inr"] = lambda v: "₹{:,.0f}".format(v)
ORGANIC_CATEGORIES = sorted({method["category"] for method in ORGANIC_METHODS})

DISEASE_CROPS = [
    {"name": name, "search": search}
    for name, search in [
        ("Apple", "apple plant"), ("Cherry", "cherry plant"), ("Bell pepper", "bell pepper plant"),
        ("Peach", "peach plant"), ("Strawberry", "strawberry plant"),
        ("Wheat", "wheat plant"), ("Paddy", "rice paddy plant"), ("Jowar", "sorghum plant"),
        ("Turmeric", "turmeric plant"), ("Soybean", "soybean plant"), ("Cotton", "cotton plant"),
        ("Rose", "rose plant"), ("Marigold", "marigold plant"), ("Cauliflower", "cauliflower plant"),
        ("Chilli", "chili pepper plant"), ("Carrot", "carrot plant"), ("Onion", "onion plant"),
        ("Garlic", "garlic plant"), ("Ginger", "ginger plant"), ("Tomato", "tomato plant"),
        ("Potato", "potato plant"), ("Cucumber", "cucumber plant"), ("Ridge gourd", "ridge gourd plant"),
        ("Bitter gourd", "bitter gourd plant"), ("Pumpkin", "pumpkin plant"), ("Sesame", "sesame plant"),
        ("Tobacco", "tobacco plant"), ("Grapes", "grape vine"), ("Pomegranate", "pomegranate tree"),
        ("Mulberry", "mulberry plant"), ("Amla", "amla tree"), ("Bottle gourd", "bottle gourd plant"),
        ("Round gourd", "tinda round gourd plant"), ("Beans", "bean plant"), ("Black gram", "black gram urad plant"),
        ("Green gram", "green gram mung bean plant"), ("Tur", "pigeon pea tur dal plant"),
        ("Masoor", "red lentil masoor plant"), ("Rajma", "kidney bean plant"), ("Mustard", "mustard plant"),
        ("Groundnut", "groundnut peanut plant"), ("Maize", "maize plant"), ("Sugarcane", "sugarcane plant"),
        ("Brinjal", "eggplant brinjal plant"), ("Okra", "okra plant"), ("Banana", "banana plant"),
        ("Mango", "mango tree"),
    ]
]
DISEASE_MODEL_CROPS = {
    "Apple": "Apple",
    "Cherry": "Cherry_(including_sour)",
    "Bell pepper": "Pepper,_bell",
    "Peach": "Peach",
    "Strawberry": "Strawberry",
    "Tomato": "Tomato",
    "Potato": "Potato",
    "Grapes": "Grape",
    "Maize": "Corn_(maize)",
}

@app.context_processor
def inject():
    lang = session.get("lang", "en")
    return dict(t=lambda k: tr(lang, k), lang=lang, online_pay=bool(RZP_ID and RZP_SECRET), razorpay_key_id=RZP_ID)

@app.route("/lang/<code>")
def set_lang(code):
    session["lang"] = code if code in ("en", "hi", "mr") else "en"
    return redirect(request.referrer or "/")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(_):
    d = g.pop("db", None)
    if d: d.close()

def init():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, phone TEXT UNIQUE, password TEXT, is_admin INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS farms(user_id INTEGER PRIMARY KEY, village TEXT, state TEXT, area REAL, soil TEXT, temp REAL, humidity REAL, rainfall REAL, ph REAL, n REAL, p REAL, k REAL);
    CREATE TABLE IF NOT EXISTS password_resets(phone TEXT PRIMARY KEY, otp_hash TEXT NOT NULL, expires_at REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, last_sent REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT, total REAL, address TEXT, created TEXT, status TEXT, payment TEXT, rzp_order_id TEXT);""")
    farm_columns = {r[1] for r in c.execute("PRAGMA table_info(farms)")}
    for name, kind in (("district", "TEXT"), ("taluka", "TEXT"), ("latitude", "REAL"), ("longitude", "REAL")):
        if name not in farm_columns: c.execute(f"ALTER TABLE farms ADD COLUMN {name} {kind}")
    if "company" not in [r[1] for r in c.execute("PRAGMA table_info(products)")]: c.execute("DROP TABLE IF EXISTS products")
    c.execute("CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT, company TEXT, cat TEXT, content TEXT, unit TEXT, dose TEXT, uses TEXT, price REAL, stock INTEGER DEFAULT 100)")
    if True:  # add any new catalogue items without touching existing stock/prices
        c.executemany("INSERT OR IGNORE INTO products(id,name,company,cat,content,unit,dose,uses,price) VALUES(?,?,?,?,?,?,?,?,?)", [(p["id"], p["name"], p["company"], p["cat"], p["content"], p["unit"], p["dose"], p["uses"], p["price"]) for p in PRODUCTS])
    c.commit(); c.close()

RF = None
def load_rf():
    global RF
    try:
        import joblib
        from train_crop_model import train
        RF = joblib.load("model/crop_rf.joblib") if os.path.exists("model/crop_rf.joblib") else train()
    except Exception as e:
        print("Random Forest unavailable, using rule-based scoring:", e)

def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if "uid" not in session: return redirect(url_for("login"))
        return f(*a, **k)
    return w
def admin_required(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("admin"): return redirect(url_for("dashboard"))
        return f(*a, **k)
    return w

# ---------- auth ----------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE phone=?", (request.form["phone"],)).fetchone()
        if u and check_password_hash(u["password"], request.form["password"]):
            session.update(uid=u["id"], name=u["name"], admin=bool(u["is_admin"]))
            return redirect(url_for("dashboard"))
        flash("Wrong phone number or password.")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        try:
            db().execute("INSERT INTO users(name,phone,password,is_admin) VALUES(?,?,?,?)", (f["name"], f["phone"], generate_password_hash(f["password"]), int(f["phone"] == ADMIN_PHONE)))
            db().commit(); flash("Account created. Please log in."); return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This phone number is already registered.")
    return render_template("register.html")

def send_sms(phone, message):
    if not all((TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM)): return False
    digits = "".join(ch for ch in phone if ch.isdigit())
    destination = "+" + digits if phone.strip().startswith("+") else ("+91" + digits if len(digits) == 10 else "+" + digits)
    auth = base64.b64encode(f"{TWILIO_SID}:{TWILIO_TOKEN}".encode()).decode()
    data = urllib.parse.urlencode({"To": destination, "From": TWILIO_FROM, "Body": message}).encode()
    req = urllib.request.Request(f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_SID}/Messages.json", data=data, headers={"Authorization": "Basic " + auth})
    try:
        with urllib.request.urlopen(req, timeout=10) as response: response.read()
        return True
    except Exception as exc:
        app.logger.warning("OTP SMS delivery failed: %s", exc)
        return False

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        now = time.time()
        if request.form.get("action") == "send":
            if not all((TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM)):
                flash("SMS delivery is unavailable. Configure the Twilio settings and try again.")
                return render_template("forgot_password.html")
            user = db().execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone()
            reset = db().execute("SELECT last_sent FROM password_resets WHERE phone=?", (phone,)).fetchone()
            if reset and now - reset["last_sent"] < 60:
                flash("Please wait a minute before requesting another code.")
            elif user:
                otp = f"{secrets.randbelow(1_000_000):06d}"
                if send_sms(phone, f"Your KisanMitra password reset code is {otp}. It expires in 5 minutes."):
                    db().execute("REPLACE INTO password_resets(phone,otp_hash,expires_at,attempts,last_sent) VALUES(?,?,?,?,?)", (phone, generate_password_hash(otp), now + 300, 0, now)); db().commit()
                flash("If this number is registered, a reset code has been sent.")
            else:
                flash("If this number is registered, a reset code has been sent.")
        elif request.form.get("action") == "reset":
            reset = db().execute("SELECT * FROM password_resets WHERE phone=?", (phone,)).fetchone()
            password = request.form.get("password", "")
            if len(password) < 8:
                flash("Use a password with at least 8 characters.")
            elif not reset or reset["expires_at"] < now or reset["attempts"] >= 5:
                flash("The code is invalid or expired. Request a new code.")
            elif not check_password_hash(reset["otp_hash"], request.form.get("otp", "")):
                db().execute("UPDATE password_resets SET attempts=attempts+1 WHERE phone=?", (phone,)); db().commit()
                flash("The code is invalid or expired. Request a new code.")
            else:
                db().execute("UPDATE users SET password=? WHERE phone=?", (generate_password_hash(password), phone))
                db().execute("DELETE FROM password_resets WHERE phone=?", (phone,)); db().commit()
                flash("Password updated. Please log in.")
                return redirect(url_for("login"))
    return render_template("forgot_password.html")

@app.route("/logout")
def logout():
    lang = session.get("lang"); session.clear()
    if lang: session["lang"] = lang
    return redirect(url_for("login"))

# ---------- weather ----------
def get_weather(q="", lat=None, lon=None):
    if not OWM:
        return None
    if lat is None or lon is None:
        if not q:
            return None
        location = {"q": f"{q.strip()},IN", "units": "metric", "appid": OWM}
    else:
        location = {"lat": lat, "lon": lon, "units": "metric", "appid": OWM}
    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params=location,
            timeout=5,
        )
        response.raise_for_status()
        d = response.json()
        return dict(
            temp=d["main"]["temp"],
            humidity=d["main"]["humidity"],
            desc=d["weather"][0]["description"].title(),
            wind=d["wind"]["speed"],
        )
    except requests.RequestException as exc:
        status = exc.response.status_code if exc.response is not None else "network error"
        app.logger.warning("OpenWeather request failed (%s)", status)
        return None
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        app.logger.warning("OpenWeather returned unexpected data: %s", exc)
        return None

@app.route("/api/weather")
@login_required
def api_weather():
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    w = get_weather(request.args.get("q", ""), lat, lon)
    return jsonify(w) if w else (jsonify(error="Weather unavailable for this location. Use GPS coordinates or try a nearby city."), 404)

@app.route("/api/locations")
def api_locations():
    parent_id = request.args.get("parent_id", "")
    index = load_location_index()
    if index is None: return jsonify(error="Bundled location data is unavailable."), 503
    places = index.get(parent_id)
    if places is None: return jsonify(error="Invalid parent location."), 400
    return jsonify([{"id": place_id, "name": name} for place_id, name in places])

def normalize_location_name(name):
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().casefold()
    for prefix in ("national capital territory of", "union territory of", "state of"):
        plain = plain.replace(prefix, "")
    return "".join(character for character in plain if character.isalnum())

def load_location_index():
    global LOCATION_INDEX
    if LOCATION_INDEX is not None: return LOCATION_INDEX
    with LOCATION_INDEX_LOCK:
        if LOCATION_INDEX is not None: return LOCATION_INDEX
        archive_path = os.path.join(os.path.dirname(__file__), "data", "geonames-IN.zip")
        if not os.path.exists(archive_path): return None
        state_names = {normalize_location_name(name): name for name in STATES}
        index = {"india": []}
        admin_rows = []
        try:
            with zipfile.ZipFile(archive_path) as archive:
                with io.TextIOWrapper(archive.open("IN.txt"), encoding="utf-8") as source:
                    for row in csv.reader(source, delimiter="\t"):
                        if len(row) > 13 and row[7] in ("ADM1", "ADM2", "ADM3"):
                            admin_rows.append(row)
                admin1_names = {}
                for row in admin_rows:
                    if row[7] == "ADM1":
                        canonical = state_names.get(normalize_location_name(row[1]))
                        if canonical:
                            admin1_names[row[10]] = canonical
                            index.setdefault(f"s:{row[10]}", [])
                index["india"] = [(f"s:{code}", name) for code, name in admin1_names.items()]
                for row in admin_rows:
                    if row[7] == "ADM2" and row[10] in admin1_names:
                        district_name = row[1].removesuffix(" Division")
                        index.setdefault(f"s:{row[10]}", []).append((f"d:{row[10]}:{row[11]}", district_name))
                    elif row[7] == "ADM3" and row[10] in admin1_names:
                        taluka_id = f"t:{row[10]}:{row[11]}:{row[12]}"
                        index.setdefault(f"d:{row[10]}:{row[11]}", []).append((taluka_id, row[1]))
                        index.setdefault(taluka_id, [])
                with io.TextIOWrapper(archive.open("IN.txt"), encoding="utf-8") as source:
                    for row in csv.reader(source, delimiter="\t"):
                        if len(row) > 12 and row[7] == "PPL" and row[10] in admin1_names:
                            parent_id = f"t:{row[10]}:{row[11]}:{row[12]}"
                            if parent_id in index: index[parent_id].append((row[0], row[1]))
            for places in index.values(): places.sort(key=lambda place: normalize_location_name(place[1]))
            LOCATION_INDEX = index
            return LOCATION_INDEX
        except (OSError, KeyError, zipfile.BadZipFile, UnicodeError) as exc:
            app.logger.warning("Could not load bundled location data: %s", exc)
            return None

@app.route("/api/reverse-location")
def api_reverse_location():
    try:
        latitude, longitude = float(request.args["lat"]), float(request.args["lon"])
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180): raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Valid latitude and longitude are required."), 400
    query = urllib.parse.urlencode({"format": "jsonv2", "lat": latitude, "lon": longitude, "zoom": 18, "addressdetails": 1})
    req = urllib.request.Request("https://nominatim.openstreetmap.org/reverse?" + query, headers={"User-Agent": "KisanMitra/1.0 (farm location lookup)"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response: data = json.load(response)
        address = data.get("address", {})
        district = address.get("state_district") or address.get("district") or address.get("county", "")
        taluka = address.get("county", "") if address.get("county") != district else address.get("city_district", "")
        village = address.get("village") or address.get("hamlet") or address.get("town") or address.get("city") or address.get("suburb", "")
        return jsonify(state=address.get("state", ""), district=district, taluka=taluka, village=village, latitude=latitude, longitude=longitude)
    except Exception:
        return jsonify(error="Could not resolve this location. Enter the details manually."), 502

# ---------- farm ----------
def my_farm():
    r = db().execute("SELECT * FROM farms WHERE user_id=?", (session["uid"],)).fetchone()
    return dict(r) if r else None

@app.route("/farm", methods=["GET", "POST"])
@login_required
def farm():
    if request.method == "POST":
        f = request.form
        db().execute("REPLACE INTO farms(user_id,village,state,area,soil,temp,humidity,rainfall,ph,n,p,k,district,taluka,latitude,longitude) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (session["uid"], f["village"], f["state"], float(f["area"]), f["soil"], float(f["temp"]), float(f["humidity"]), float(f["rainfall"]), float(f["ph"]), float(f["n"]), float(f["p"]), float(f["k"]), f.get("district", ""), f.get("taluka", ""), float(f["latitude"]) if f.get("latitude") else None, float(f["longitude"]) if f.get("longitude") else None))
        db().commit(); return redirect(url_for("dashboard"))
    return render_template("farm.html", f=my_farm(), states=STATES)

# ---------- crop recommendation: Random Forest + rules + live mandi price ----------
def fit(v, lo, hi):
    if lo <= v <= hi: return 1.0
    return max(0.0, 1 - min(abs(v - lo), abs(v - hi)) / (((hi - lo) / 2) or 1))

def recommend(f):
    prices = live_prices([c["mandi"] for c in CROPS], f.get("state"))
    ai = {}
    if RF is not None:
        pr = RF.predict_proba([[f["n"], f["p"], f["k"], f["temp"], f["humidity"], f["ph"], f["rainfall"]]])[0]
        ai = {c: p / (max(pr) or 1) for c, p in zip(RF.classes_, pr)}
    out = []
    for c in CROPS:
        parts = dict(temp=fit(f["temp"], *c["temp"]), humidity=fit(f["humidity"], *c["hum"]), rainfall=fit(f["rainfall"], *c["rain"]), ph=fit(f["ph"], *c["ph"]), soil=1.0 if f["soil"] in c["soils"] else 0.3)
        rule = sum(parts.values()) / 5
        suit = 0.5 * rule + 0.5 * ai[c["name"]] if ai else rule
        if suit < 0.5: continue
        price = prices.get(c["mandi"], c["price"]); y = c["yld"] * (0.7 + 0.3 * suit)
        rev, cost = y * price * f["area"], c["cost"] * f["area"]
        out.append({**c, "price": price, "live": c["mandi"] in prices, "suit": round(suit * 100), "parts": {k: round(v * 100) for k, v in parts.items()}, "yield_total": round(y * f["area"], 1), "revenue": rev, "cost_total": cost, "profit": rev - cost, "roi": round((rev - cost) / cost * 100), "score": suit * (rev - cost)})
    return sorted(out, key=lambda x: -x["score"])[:5]

@app.route("/crops")
@login_required
def crops():
    f = my_farm()
    if not f: return redirect(url_for("farm"))
    return render_template("crops.html", f=f, recs=recommend(f))

# ---------- dashboard ----------
@app.route("/dashboard")
@login_required
def dashboard():
    f = my_farm()
    if not f: return redirect(url_for("farm"))
    recs = recommend(f); orders = db().execute("SELECT * FROM orders WHERE user_id=? AND status!='Awaiting payment'", (session["uid"],)).fetchall()
    spend = {}
    for o in orders:
        for i in json.loads(o["items"]): spend[i["cat"]] = spend.get(i["cat"], 0) + i["sub"]
    top = recs[0] if recs else None
    data = dict(profit=dict(labels=[r["name"] for r in recs], values=[round(r["profit"]) for r in recs]),
                fit=dict(labels=["temp", "humidity", "rainfall", "ph", "soil"], values=list(top["parts"].values()) if top else []),
                spend=dict(labels=list(spend), values=[round(v) for v in spend.values()]))
    return render_template("dashboard.html", f=f, recs=recs, top=top,
                           wx=get_weather(f["village"], f["latitude"], f["longitude"]),
                           weather_configured=bool(OWM),
                           n_orders=len(orders), data=data)

@app.route("/schemes")
@login_required
def schemes():
    return render_template("schemes.html", schemes=SCHEMES, categories=SCHEME_CATEGORIES, last_reviewed=LAST_REVIEWED)

# ---------- CNN disease detection ----------
_model = None
def load_model():
    global _model
    if _model is not None: return _model
    model_path, names_path = "model/plant_cnn.keras", "model/class_names.json"
    if not os.path.exists(model_path) or not os.path.exists(names_path): return None
    try:
        model, names = load_model_weights(model_path, names_path)
        _model = (model, names)
    except Exception:
        app.logger.exception("Could not load the leaf-disease CNN")
        return None
    return _model

@app.route("/disease", methods=["GET", "POST"])
@login_required
def disease():
    res = unsupported_crop = None
    crop_recs = []
    if request.method == "POST":
        selected_crop = request.form.get("crop", "")
        if selected_crop not in {crop["name"] for crop in DISEASE_CROPS}:
            flash("Choose a listed crop.")
        elif selected_crop not in DISEASE_MODEL_CROPS:
            unsupported_crop = selected_crop
        else:
            uploaded = request.files.get("leaf")
            if not uploaded or not uploaded.filename:
                flash("Choose a leaf image to analyze.")
                return render_template("disease.html", r=res, crops=DISEASE_CROPS, model_crops=DISEASE_MODEL_CROPS, selected_crop=selected_crop, crop_recs=crop_recs, organic_methods=ORGANIC_METHODS, organic_categories=ORGANIC_CATEGORIES, organic_sources=ORGANIC_SOURCES)
            m = load_model()
            if not m:
                flash("Leaf analysis is unavailable. Check the CNN model files and server log.")
            else:
                try:
                    import numpy as np
                    from PIL import Image
                    size = m[0].input_shape[1]
                    with Image.open(uploaded.stream) as source:
                        image = source.convert("RGB").resize((size, size))
                        pixels = np.asarray(image, dtype="float32")
                    probabilities = m[0].predict(np.expand_dims(pixels, 0), verbose=0)[0]
                    if len(probabilities) != len(m[1]) or not np.isfinite(probabilities).all():
                        raise ValueError("CNN prediction does not match its class list")
                    model_crop = DISEASE_MODEL_CROPS[selected_crop]
                    eligible = [index for index, name in enumerate(m[1]) if name.partition("___")[0] == model_crop]
                    if len(eligible) < 2 or not any(m[1][index].endswith("___healthy") for index in eligible):
                        raise ValueError(f"CNN lacks healthy and disease classes for selected crop: {selected_crop}")
                    order = sorted(eligible, key=lambda index: probabilities[index], reverse=True)
                    label = m[1][order[0]]
                    tt = treatment(label)
                    tt["crop"] = selected_crop
                    products = [dict(row) for row in (db().execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone() for product_id in tt["product_ids"]) if row]
                    top = [(m[1][index].partition("___")[2].replace("___", " - ").replace("_", " "), round(float(probabilities[index]) * 100, 1)) for index in order[:3]]
                    uploaded.stream.seek(0)
                    filename = f"{secrets.token_hex(8)}_{secure_filename(uploaded.filename) or 'leaf.jpg'}"
                    path = os.path.join(UP, filename); uploaded.save(path)
                    confidence = float(probabilities[order[0]])
                    res = dict(tt, label=label, conf=round(confidence * 100, 1), img=url_for("static", filename=f"uploads/{filename}"), low=confidence < 0.6, top=top, products=products)
                except Exception:
                    app.logger.exception("Leaf image analysis failed")
                    flash("Could not analyze this file. Upload a clear JPG or PNG image of one crop leaf.")
        farm_profile = my_farm()
        if farm_profile and (res or unsupported_crop):
            crop_recs = recommend(farm_profile)[:3]
    return render_template("disease.html", r=res, crops=DISEASE_CROPS, model_crops=DISEASE_MODEL_CROPS, selected_crop=request.form.get("crop", ""), unsupported_crop=unsupported_crop, crop_recs=crop_recs, organic_methods=ORGANIC_METHODS, organic_categories=ORGANIC_CATEGORIES, organic_sources=ORGANIC_SOURCES)

# ---------- shop, cart, payments ----------
GROUPS = {"Pesticides": {"Fungicide", "Insecticide", "Herbicide", "Bactericide", "Miticide", "Bio-product"}, "Fertilizers": {"Fertilizer", "NPK", "Micronutrient"}}
PAYMENT_METHODS = {"upi": "upi", "card": "card", "netbanking": "netbanking", "wallet": "wallet", "paylater": "paylater", "emi": "emi"}

@app.route("/shop")
@login_required
def shop():
    ps = db().execute("SELECT * FROM products").fetchall(); s = request.args.get("s", "").lower().strip()
    shown = [p for p in ps if (not s or s in (p["name"] + p["company"] + p["content"] + p["uses"]).lower())]
    q = request.args.get("cat"); sel = GROUPS.get(q, {q} if q else None)
    shown = [p for p in shown if not sel or p["cat"] in sel]
    return render_template("shop.html", products=shown, cats=sorted({p["cat"] for p in ps}), q=q, s=s)

@app.route("/add/<int:pid>")
@login_required
def add(pid):
    p = db().execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    cart = session.get("cart", {}); have = cart.get(str(pid), 0)
    if p and p["stock"] > have:
        cart[str(pid)] = have + 1; session["cart"] = cart; flash(p["name"] + " added to cart.")
    else: flash("Not enough stock.")
    nxt = request.args.get("next", "")
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else (request.referrer or url_for("shop")))

@app.route("/remove/<int:pid>")
@login_required
def remove(pid):
    cart = session.get("cart", {}); cart.pop(str(pid), None); session["cart"] = cart; return redirect(url_for("cart"))

def cart_items():
    items = []
    for k, q in session.get("cart", {}).items():
        p = db().execute("SELECT * FROM products WHERE id=?", (k,)).fetchone()
        if p: items.append(dict(p, qty=q, sub=p["price"] * q))
    return items, sum(i["sub"] for i in items)

def finalize(o):
    for i in json.loads(o["items"]): db().execute("UPDATE products SET stock=MAX(stock-?,0) WHERE id=?", (i["qty"], i["id"]))
    db().execute("UPDATE orders SET status='Placed' WHERE id=?", (o["id"],)); db().commit(); session["cart"] = {}

@app.route("/cart", methods=["GET", "POST"])
@login_required
def cart():
    items, total = cart_items()
    if request.method == "POST" and items:
        payment = request.form.get("pay", "cod")
        if payment not in ("cod", *PAYMENT_METHODS):
            flash(tr(session.get("lang", "en"), "invalid_payment"))
            return render_template("cart.html", items=items, total=total, selected_payment="cod")
        if payment != "cod":
            flash("Use the secure checkout button to start online payment.")
            return render_template("cart.html", items=items, total=total, selected_payment=payment)
        cur = db().execute("INSERT INTO orders(user_id,items,total,address,created,status,payment) VALUES(?,?,?,?,?,?,?)", (session["uid"], json.dumps(items), total, request.form["address"], datetime.datetime.now().strftime("%d %b %Y %H:%M"), "Placed", "cod"))
        oid = cur.lastrowid; db().commit()
        finalize(db().execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()); flash("Order placed. Pay cash on delivery."); return redirect(url_for("orders"))
    return render_template("cart.html", items=items, total=total)

@app.route("/api/create-order", methods=["POST"])
def api_create_order():
    if "uid" not in session: return jsonify(ok=False, error="Authentication required."), 401
    if not (RZP_ID and RZP_SECRET): return jsonify(ok=False, error="Online payments are not configured."), 503
    data = request.get_json(silent=True)
    if not isinstance(data, dict): return jsonify(ok=False, error="A JSON request is required."), 400
    address = str(data.get("address", "")).strip()
    payment = data.get("payment_method")
    if not address: return jsonify(ok=False, error="Delivery address is required."), 400
    if payment not in PAYMENT_METHODS: return jsonify(ok=False, error="Choose a supported payment method."), 400
    items, total = cart_items()
    if not items: return jsonify(ok=False, error="Your cart is empty."), 400
    amount = int(round(total * 100))
    if amount < 100: return jsonify(ok=False, error="The minimum payment amount is ₹1.00."), 400
    connection = db()
    try:
        cursor = connection.execute("INSERT INTO orders(user_id,items,total,address,created,status,payment) VALUES(?,?,?,?,?,?,?)", (session["uid"], json.dumps(items), total, address, datetime.datetime.now().strftime("%d %b %Y %H:%M"), "Awaiting payment", "online"))
        local_order_id = cursor.lastrowid
        response = requests.post("https://api.razorpay.com/v1/orders", auth=(RZP_ID, RZP_SECRET), json={"amount": amount, "currency": "INR", "receipt": str(local_order_id)}, timeout=15)
        if response.status_code == 401:
            connection.rollback()
            app.logger.error("Razorpay rejected the configured API credentials")
            return jsonify(ok=False, error="Razorpay authentication failed. Check the configured API keys."), 401
        if not response.ok:
            connection.rollback()
            app.logger.error("Razorpay order creation failed with HTTP %s", response.status_code)
            return jsonify(ok=False, error="Razorpay could not create the payment order."), 500
        try:
            gateway_order = response.json()
        except ValueError:
            connection.rollback()
            app.logger.exception("Razorpay returned invalid JSON for order creation")
            return jsonify(ok=False, error="Razorpay returned an invalid response."), 500
        if not isinstance(gateway_order, dict):
            connection.rollback()
            app.logger.error("Razorpay order response was not a JSON object")
            return jsonify(ok=False, error="Razorpay returned an invalid response."), 500
        order_id = gateway_order.get("id")
        if not order_id or gateway_order.get("amount") != amount or gateway_order.get("currency") != "INR":
            connection.rollback()
            app.logger.error("Razorpay returned an incomplete or mismatched order")
            return jsonify(ok=False, error="Razorpay returned an invalid payment order."), 500
        connection.execute("UPDATE orders SET rzp_order_id=? WHERE id=?", (order_id, local_order_id))
        connection.commit()
        return jsonify(order_id=order_id, amount=amount, currency="INR")
    except requests.RequestException:
        connection.rollback()
        app.logger.exception("Razorpay order creation request failed")
        return jsonify(ok=False, error="Could not reach Razorpay. Please try again."), 500
    except (ValueError, TypeError):
        connection.rollback()
        app.logger.exception("Razorpay returned an invalid order response")
        return jsonify(ok=False, error="Razorpay returned an invalid response."), 500

@app.route("/api/verify-payment", methods=["POST"])
@app.route("/pay/verify", methods=["POST"])
def pay_verify():
    if "uid" not in session: return jsonify(ok=False, error="Authentication required."), 401
    if not RZP_SECRET: return jsonify(ok=False, error="Online payments are not configured."), 503
    data = request.get_json(silent=True)
    if not isinstance(data, dict): return jsonify(ok=False, error="A JSON request is required."), 400
    order_id, payment_id, signature = (data.get(key) for key in ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature"))
    if not all(isinstance(value, str) and value for value in (order_id, payment_id, signature)):
        return jsonify(ok=False, error="Order ID, payment ID, and signature are required."), 400
    order = db().execute("SELECT * FROM orders WHERE rzp_order_id=? AND user_id=?", (order_id, session["uid"])).fetchone()
    if not order: return jsonify(ok=False, error="Payment order not found."), 404
    if order["status"] != "Awaiting payment": return jsonify(ok=False, error="This order is no longer awaiting payment."), 400
    signed_payload = f"{order_id}|{payment_id}".encode("utf-8")
    expected_signature = hmac.new(RZP_SECRET.encode("utf-8"), signed_payload, hashlib.sha256).digest()
    try:
        supplied_signature = bytes.fromhex(signature)
    except ValueError:
        return jsonify(ok=False, error="Payment signature verification failed."), 400
    if len(supplied_signature) != len(expected_signature) or not hmac.compare_digest(expected_signature, supplied_signature):
        return jsonify(ok=False, error="Payment signature verification failed."), 400
    o = order
    finalize(o); db().execute("UPDATE orders SET payment='paid online' WHERE id=?", (o["id"],)); db().commit()
    return jsonify(ok=True, message="Payment verified.")

@app.route("/orders")
@login_required
def orders():
    rows = [dict(o, items=json.loads(o["items"])) for o in db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (session["uid"],))]
    return render_template("orders.html", orders=rows)

# ---------- admin ----------
@app.route("/admin")
@login_required
@admin_required
def admin():
    q = lambda s: db().execute(s).fetchone()[0]
    stats = dict(users=q("SELECT COUNT(*) FROM users WHERE is_admin=0"), orders=q("SELECT COUNT(*) FROM orders WHERE status!='Awaiting payment'"), revenue=q("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='Awaiting payment'"))
    ords = [dict(o, items=json.loads(o["items"])) for o in db().execute("SELECT o.*, u.name AS farmer, u.phone FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.id DESC LIMIT 50")]
    return render_template("admin.html", stats=stats, orders=ords, products=db().execute("SELECT * FROM products").fetchall())

@app.route("/admin/order/<int:oid>", methods=["POST"])
@login_required
@admin_required
def admin_order(oid):
    db().execute("UPDATE orders SET status=? WHERE id=?", (request.form["status"], oid)); db().commit(); return redirect(url_for("admin"))

@app.route("/admin/product/<int:pid>", methods=["POST"])
@login_required
@admin_required
def admin_product(pid):
    db().execute("UPDATE products SET price=?, stock=? WHERE id=?", (float(request.form["price"]), int(request.form["stock"]), pid)); db().commit(); return redirect(url_for("admin"))

init(); load_rf()
if __name__ == "__main__": app.run(debug=False)
