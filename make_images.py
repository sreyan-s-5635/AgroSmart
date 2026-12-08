"""Generates illustrative pack art (SVG) for every catalogue item -> static/products/<id>.svg
To use a real manufacturer photo, drop <id>.jpg or <id>.png in static/products/ (the shop prefers it)."""
import os, textwrap
from xml.sax.saxutils import escape as E
from catalog import PRODUCTS
COL = {"Fungicide":"#2a7de1","Bactericide":"#00a3a3","Insecticide":"#e5484d","Miticide":"#f08a24","Herbicide":"#b8860b","Bio-product":"#4caf50","Fertilizer":"#2f7d32","NPK":"#8bb800","Micronutrient":"#a0522d","Growth hormone":"#7b5cff","Water":"#219ebc"}
def T(x, y, s, size, fill="#111", w=700, anchor="middle"): return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial,sans-serif" font-weight="{w}" font-size="{size}" fill="{fill}">{E(s)}</text>'
def wrap(t, n, k): return textwrap.wrap(t, n)[:k]
def fs(name, big): return (24 if len(name) <= 10 else 19 if len(name) <= 15 else 15 if len(name) <= 22 else 12) * (1 if big else .85)
LEAF = '<path d="M0 0C14-4 24 6 20 22 6 24-4 12 0 0z" fill="#fff" opacity=".9"/>'
def bag(p, c):
    s = f'<path d="M62 38H238L248 272H52Z" fill="{c}"/><path d="M62 38H238L240 62H60Z" fill="#0003"/><path d="M62 38H238" stroke="#0005" stroke-width="6" stroke-dasharray="6 5"/>'
    s += T(150, 56, p["company"][:24].upper(), 11, "#fff", 800)
    s += f'<rect x="72" y="74" width="156" height="150" rx="8" fill="#fff"/>'
    s += T(150, 100, p["name"], fs(p["name"], True) * .9, "#111", 800)
    if p["grade"]: s += T(150, 142, p["grade"], 30 if len(p["grade"]) < 9 else 22, c, 800); s += T(150, 158, "N - P - K" if p["grade"][0].isdigit() else "", 9, "#777")
    for i, l in enumerate(wrap(p["content"], 26, 2)): s += T(150, 180 + i * 12, l, 9.5, "#333", 600)
    s += T(150, 216, "NEEM COATED" if "Urea" in p["name"] and "Nano" not in p["name"] else "", 10, "#d97706", 800)
    s += T(150, 248, "NET WT. " + p["unit"].replace(" bag", "").upper(), 12, "#fff", 800) + T(150, 264, "Illustrative pack", 7, "#ffffffaa", 400)
    return s
def bottle(p, c):
    s = f'<rect x="122" y="22" width="56" height="28" rx="6" fill="#222"/><rect x="130" y="48" width="40" height="28" fill="#ddd"/><rect x="82" y="74" width="136" height="196" rx="24" fill="{c}"/><rect x="82" y="120" width="136" height="120" fill="#fff"/>'
    s += T(150, 104, p["company"][:20].upper(), 8.5, "#fff", 800) + T(150, 148, p["name"], fs(p["name"], False) * .95, "#111", 800)
    if p["grade"]: s += T(150, 172, p["grade"], 20, c, 800)
    for i, l in enumerate(wrap(p["content"], 24, 3)): s += T(150, (190 if p["grade"] else 168) + i * 12, l, 9, "#333", 600)
    return s + T(150, 258, p["unit"], 11, "#fff", 800)
def pouch(p, c):
    s = f'<path d="M78 42l12-10 12 10 12-10 12 10 12-10 12 10 12-10 12 10 12-10 10 10V268H78Z" fill="{c}"/><rect x="90" y="84" width="120" height="150" rx="6" fill="#fff"/>'
    s += T(150, 68, p["company"][:20].upper(), 9, "#fff", 800) + T(150, 112, p["name"], fs(p["name"], False) * .95, "#111", 800)
    for i, l in enumerate(wrap(p["content"], 22, 4)): s += T(150, 134 + i * 12, l, 9, "#333", 600)
    return s + T(150, 222, p["cat"].upper(), 8.5, c, 800) + T(150, 258, p["unit"], 11, "#fff", 800)
def drip(p, c):
    return f'<circle cx="150" cy="150" r="78" fill="none" stroke="#111" stroke-width="16"/><circle cx="150" cy="150" r="44" fill="none" stroke="#111" stroke-width="12"/><rect x="150" y="70" width="110" height="14" fill="#111"/><circle cx="200" cy="104" r="6" fill="{c}"/><circle cx="230" cy="104" r="6" fill="{c}"/>' + T(150, 280, p["name"], 18, "#111", 800)
def svg(p):
    c = COL.get(p["cat"], "#555"); u = p["unit"]
    liquid = u.endswith(" ml") or u.endswith(" L")
    art = drip(p, c) if p["cat"] == "Water" else bag(p, c) if "bag" in u else bottle(p, c) if liquid else pouch(p, c)
    cap = "" if p["cat"] == "Water" else T(150, 292, f'{p["cat"]} - {u}', 9, "#555", 400)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300"><rect width="300" height="300" fill="{c}" opacity=".10"/>{art}{cap}</svg>'
os.makedirs("static/products", exist_ok=True)
for p in PRODUCTS: open(f"static/products/{p['id']}.svg", "w").write(svg(p))
print("wrote", len(PRODUCTS), "images")
