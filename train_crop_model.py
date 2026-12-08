"""Train the Random Forest crop model. Usage: python train_crop_model.py [Crop_recommendation.csv]
Features: N, P, K, temperature, humidity, pH, rainfall. The Kaggle 'Crop Recommendation' CSV covers some of our crops
(rice, maize, cotton ...); the others are filled with synthetic data built from the ranges in data.py."""
import sys, csv, os, numpy as np, joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from data import CROPS

def build(csv_path=None):
    rng = np.random.default_rng(42); X, y, real = [], [], set()
    if csv_path and os.path.exists(csv_path):
        ours = {c["name"].lower(): c["name"] for c in CROPS}
        for r in csv.DictReader(open(csv_path)):
            if r["label"].lower() in ours:
                X.append([float(r[k]) for k in ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]]); y.append(ours[r["label"].lower()]); real.add(r["label"].lower())
    for c in CROPS:
        if c["name"].lower() in real: continue
        n, p, k = [min(float(v), 140) for v in c["npk"].split(":")]
        u = lambda lo, hi: rng.uniform(lo - (hi - lo) * .15, hi + (hi - lo) * .15)
        for _ in range(300):
            X.append([rng.normal(n, 15), rng.normal(p, 10), rng.normal(k, 10), u(*c["temp"]), u(*c["hum"]), u(*c["ph"]), u(*c["rain"])]); y.append(c["name"])
    return np.array(X), np.array(y)

def train(csv_path=None):
    X, y = build(csv_path)
    Xt, Xv, yt, yv = train_test_split(X, y, test_size=.2, random_state=1)
    rf = RandomForestClassifier(150, random_state=1).fit(Xt, yt)
    print("Validation accuracy: %.1f%%" % (rf.score(Xv, yv) * 100))
    rf = RandomForestClassifier(150, random_state=1).fit(X, y)
    os.makedirs("model", exist_ok=True); joblib.dump(rf, "model/crop_rf.joblib"); return rf

if __name__ == "__main__": train(sys.argv[1] if len(sys.argv) > 1 else None)
