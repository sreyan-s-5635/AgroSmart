# All money values are in INR (₹). Prices are indicative - update them from your local mandi / dealer.
# yield = quintals per acre, price = ₹ per quintal, cost = cultivation cost ₹ per acre
CROPS = [
 dict(name="Rice", mandi="Rice",      temp=(20,35), hum=(60,90), rain=(1000,2000), ph=(5.5,7.0), soils=["clay","loamy"],         yld=20,  price=2300, cost=25000, days=120, npk="120:60:40", water="1200-1500 mm; keep 5 cm standing water"),
 dict(name="Wheat", mandi="Wheat",     temp=(10,25), hum=(40,70), rain=(500,1000),  ph=(6.0,7.5), soils=["loamy","clay"],         yld=18,  price=2275, cost=20000, days=120, npk="120:60:40", water="4-6 irrigations"),
 dict(name="Maize", mandi="Maize",     temp=(18,32), hum=(50,80), rain=(600,1100),  ph=(5.5,7.5), soils=["loamy","sandy"],        yld=25,  price=2200, cost=18000, days=100, npk="120:60:40", water="500-600 mm; critical at tasseling"),
 dict(name="Cotton", mandi="Cotton",    temp=(21,35), hum=(50,80), rain=(600,1200),  ph=(5.8,8.0), soils=["black","loamy"],        yld=8,   price=7000, cost=30000, days=170, npk="100:50:50", water="700-1000 mm"),
 dict(name="Sugarcane", mandi="Sugarcane", temp=(20,35), hum=(60,85), rain=(1000,1800), ph=(6.0,8.0), soils=["loamy","black","clay"], yld=350, price=340,  cost=60000, days=365, npk="250:100:120", water="1500-2500 mm; drip saves ~40%"),
 dict(name="Soybean", mandi="Soyabean",   temp=(20,32), hum=(60,85), rain=(600,1000),  ph=(6.0,7.0), soils=["loamy","black"],        yld=8,   price=4800, cost=15000, days=100, npk="30:60:40", water="450-700 mm"),
 dict(name="Groundnut", mandi="Groundnut", temp=(22,32), hum=(50,75), rain=(500,1000),  ph=(6.0,7.0), soils=["sandy","loamy"],        yld=10,  price=6300, cost=22000, days=110, npk="25:50:75", water="500-600 mm"),
 dict(name="Tomato", mandi="Tomato",    temp=(18,30), hum=(50,80), rain=(600,1100),  ph=(6.0,7.0), soils=["loamy","sandy"],        yld=100, price=1500, cost=60000, days=110, npk="120:80:80", water="Drip: every 2-3 days"),
 dict(name="Onion", mandi="Onion",     temp=(13,30), hum=(50,70), rain=(500,800),   ph=(6.0,7.0), soils=["loamy","sandy"],        yld=60,  price=1500, cost=40000, days=130, npk="100:50:60", water="Light irrigation every 7-10 days"),
 dict(name="Jowar", mandi="Jowar(Sorghum)",     temp=(25,35), hum=(40,65), rain=(400,800),   ph=(6.0,8.0), soils=["black","loamy","sandy"],yld=8,   price=3200, cost=10000, days=110, npk="80:40:40", water="Drought tolerant; 2-3 irrigations"),
]

_gen = dict(hormone="Seaweed extract (2 ml/L) as general growth booster", water="Avoid overhead watering; irrigate early morning at the root zone")
TREATMENTS = {
 "Tomato___Late_blight": dict(disease="Tomato Late Blight", fertilizer="Reduce nitrogen; apply potash (MOP)", pesticide="Mancozeb 75% WP @ 2.5 g/L", insecticide="Not required (fungal)", npk="19:19:19 foliar @ 5 g/L after recovery", cost=650, **_gen),
 "Tomato___Early_blight": dict(disease="Tomato Early Blight", fertilizer="Balanced NPK + calcium", pesticide="Chlorothalonil 75% WP @ 2 g/L", insecticide="Not required (fungal)", npk="19:19:19 foliar @ 5 g/L", cost=600, **_gen),
 "Tomato___Leaf_Mold": dict(disease="Tomato Leaf Mold", fertilizer="Balanced NPK", pesticide="Copper oxychloride 50% WP @ 3 g/L", insecticide="Not required (fungal)", npk="19:19:19 foliar @ 5 g/L", cost=550, **_gen),
 "Potato___Late_blight": dict(disease="Potato Late Blight", fertilizer="Potash-rich (MOP) top dressing", pesticide="Metalaxyl + Mancozeb @ 2.5 g/L", insecticide="Not required (fungal)", npk="13:0:45 foliar @ 5 g/L", cost=800, **_gen),
 "Potato___Early_blight": dict(disease="Potato Early Blight", fertilizer="Balanced NPK; avoid N deficiency", pesticide="Mancozeb @ 2.5 g/L", insecticide="Not required (fungal)", npk="19:19:19 foliar @ 5 g/L", cost=600, **_gen),
 "Corn_(maize)___Common_rust_": dict(disease="Maize Common Rust", fertilizer="Balanced NPK; add zinc sulphate 25 kg/ha", pesticide="Propiconazole 25% EC @ 1 ml/L", insecticide="Not required (fungal)", npk="20:20:0:13 foliar @ 5 g/L", cost=700, **_gen),
 "Apple___Apple_scab": dict(disease="Apple Scab", fertilizer="Calcium nitrate + balanced NPK", pesticide="Captan 50% WP @ 2 g/L", insecticide="Not required (fungal)", npk="12:61:0 foliar @ 5 g/L", cost=900, **_gen),
 "Grape___Black_rot": dict(disease="Grape Black Rot", fertilizer="Potash (SOP) + organic compost", pesticide="Mancozeb @ 2.5 g/L", insecticide="Not required (fungal)", npk="0:52:34 foliar @ 5 g/L", cost=850, **_gen),
}
DEFAULT_TREATMENT = dict(fertilizer="Balanced NPK as per soil test", pesticide="Ask your Krishi Vigyan Kendra (KVK) for the right fungicide", insecticide="Neem oil 5 ml/L if insects are present", npk="19:19:19 foliar @ 5 g/L", cost=500, **_gen)
HEALTHY = dict(disease="Healthy", fertilizer="Continue regular schedule", pesticide="None needed", insecticide="None needed", npk="Maintain as per crop stage", cost=0, **_gen)

# Shop catalogue (₹)
PRODUCTS = [
 dict(id=1,  name="Urea (46% N)",              cat="Fertilizer",   unit="45 kg bag", price=266),
 dict(id=2,  name="DAP (18:46:0)",             cat="Fertilizer",   unit="50 kg bag", price=1350),
 dict(id=3,  name="MOP (Potash)",              cat="Fertilizer",   unit="50 kg bag", price=1700),
 dict(id=4,  name="NPK 19:19:19 (water soluble)", cat="NPK",       unit="1 kg",      price=180),
 dict(id=5,  name="NPK 20:20:20",              cat="NPK",          unit="1 kg",      price=190),
 dict(id=6,  name="Mancozeb 75% WP",           cat="Pesticide",    unit="500 g",     price=250),
 dict(id=7,  name="Copper Oxychloride 50% WP", cat="Pesticide",    unit="500 g",     price=320),
 dict(id=8,  name="Chlorothalonil 75% WP",     cat="Pesticide",    unit="500 g",     price=420),
 dict(id=9,  name="Imidacloprid 17.8% SL",     cat="Insecticide",  unit="100 ml",    price=450),
 dict(id=10, name="Neem Oil (10000 ppm)",      cat="Insecticide",  unit="1 L",       price=400),
 dict(id=11, name="Gibberellic Acid (GA3)",    cat="Growth hormone", unit="50 g",    price=350),
 dict(id=12, name="Seaweed Extract",           cat="Growth hormone", unit="1 L",     price=500),
 dict(id=13, name="Drip Irrigation Kit",       cat="Water",        unit="1 acre kit", price=18000),
 dict(id=14, name="Hybrid Tomato Seeds",       cat="Seeds",        unit="10 g",      price=350),
 dict(id=15, name="Hybrid Maize Seeds",        cat="Seeds",        unit="4 kg",      price=1100),
]
