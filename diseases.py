"""Maps every PlantVillage class (38) to a disease group, with advice and recommended product ids (see catalog.py)."""
G = {  # group: (type, cultural advice, fertilizer, foliar NPK, growth hormone, water advice, approx cost per acre INR, product ids)
 "late_blight": ("Fungal (oomycete)", "Remove infected leaves, improve spacing and air flow, spray at first sign and repeat every 7-10 days, alternating products.", "Cut extra nitrogen; add potash (MOP) for tougher tissue.", "13:0:45 foliar @ 5 g/L", "Seaweed extract 2 ml/L after spraying", "Irrigate early morning at the root zone; keep leaves dry overnight.", 1800, [2, 3, 43, 44, 4]),
 "early_blight": ("Fungal", "Remove lower infected leaves, rotate crops, mulch to stop soil splash, spray every 10-14 days.", "Keep nitrogen and potash balanced - hungry plants get blight faster.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Drip or furrow irrigation; avoid wetting leaves.", 1400, [1, 14, 5, 6, 41]),
 "leaf_spot": ("Fungal", "Remove spotted leaves, avoid overhead irrigation, rotate crops, spray every 10-14 days.", "Balanced NPK; add potash if leaves are thin.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Water at the root zone in the morning.", 1300, [14, 1, 5, 7, 41]),
 "rust": ("Fungal", "Remove heavily infected leaves, avoid late nitrogen, use resistant varieties next season.", "Balanced NPK; avoid heavy nitrogen top-dressing.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Avoid overhead irrigation.", 1200, [8, 9, 10, 11]),
 "scab": ("Fungal", "Rake and destroy fallen leaves, prune for airflow, start sprays at bud break.", "Calcium + balanced NPK.", "0:52:34 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Avoid wetting foliage.", 1600, [13, 7, 1, 5, 41]),
 "black_rot": ("Fungal", "Remove mummified fruit and infected shoots, prune for air flow, spray from early growth.", "Potash-rich feeding; avoid excess nitrogen.", "13:0:45 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Drip irrigation; keep canopy dry.", 1700, [13, 9, 1, 7, 47]),
 "mildew": ("Fungal", "Improve airflow, avoid excess nitrogen, spray in cool hours (sulphur can burn leaves above 35 C).", "Balanced NPK with potash.", "13:0:45 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Water at the base; powdery mildew likes dry leaves + humid air.", 1200, [12, 11, 7, 10, 46]),
 "leaf_mold": ("Fungal", "Reduce humidity, ventilate the polyhouse, avoid leaf wetting, remove infected leaves.", "Balanced NPK with calcium.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Drip only; water in the morning.", 1200, [14, 1, 15]),
 "bacterial": ("Bacterial", "Use clean seed or seedlings, avoid working in wet fields, spray copper with Streptocycline. Badly infected plants cannot be cured.", "Avoid heavy nitrogen; add potash and calcium.", "13:0:45 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Drip irrigation; no overhead watering.", 1100, [15, 16, 17, 28]),
 "virus": ("Viral - no chemical cure", "Uproot and destroy infected plants. Control whitefly/aphid vectors, use yellow sticky traps, reflective mulch and virus-free seedlings.", "Feed balanced NPK + micronutrients to keep healthy plants vigorous.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Regular light irrigation; avoid stress.", 1500, [18, 19, 48, 52]),
 "mites": ("Pest (mite)", "Spray the underside of leaves, avoid dusty conditions, rotate miticide groups.", "Balanced NPK; avoid excess nitrogen.", "19:19:19 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Keep soil moist; mites thrive under drought stress.", 1500, [24, 25, 12, 50]),
 "greening": ("Bacterial (psylla-spread) - no cure", "Remove infected trees, control psylla with insecticide, plant disease-free saplings, report to the horticulture department.", "Foliar zinc, manganese and iron plus balanced NPK can prolong vigour.", "19:19:19 foliar @ 5 g/L + Zn", "Seaweed extract 2 ml/L", "Regular irrigation; avoid water stress.", 2000, [18, 19, 48, 36]),
 "esca": ("Fungal (wood disease) - no sure cure", "Prune infected wood in dry weather, seal pruning wounds, remove severely infected vines.", "Balanced feeding; avoid stress.", "13:0:45 foliar @ 5 g/L", "Seaweed extract 2 ml/L", "Avoid drought and flooding.", 1000, [27]),
 "healthy": ("Healthy leaf", "No disease detected. Keep scouting weekly.", "Continue your regular fertilizer schedule.", "Maintain as per crop stage", "None needed", "Normal irrigation schedule.", 0, []),
}
ORGANIC = {
 "late_blight": ["Remove and dispose of infected leaves; keep foliage dry and improve airflow.", "For future planting, ask your KVK about locally approved resistant varieties and Trichoderma seed or soil treatment."],
 "early_blight": ["Rotate with a non-solanaceous crop, mulch to reduce soil splash, and remove infected lower leaves.", "Use well-decomposed compost; compost diseased residues only if the pile reaches a verified sanitizing temperature."],
 "leaf_spot": ["Remove badly affected leaves, avoid overhead watering, and rotate crops.", "Use clean seed or seedlings and mature compost; do not rely on homemade sprays to cure leaf spots."],
 "rust": ["Remove volunteer host plants and infected residue; avoid excess nitrogen and keep a balanced crop canopy.", "Ask your KVK about resistant varieties and locally approved biological seed treatments."],
 "scab": ["Collect and dispose of infected fallen leaves; prune for airflow and avoid wetting foliage.", "Use mature compost and maintain orchard hygiene; biological controls are preventive, not a cure for established scab."],
 "black_rot": ["Remove mummified fruit and infected shoots; prune in dry weather and keep the canopy open.", "Use clean planting material and mature compost; avoid composting visibly diseased fruit unless the pile is properly hot-composted."],
 "mildew": ["Improve spacing and airflow, remove heavily infected leaves, and avoid excess nitrogen.", "If permitted for the crop, use a labeled organic-compatible sulfur product exactly as directed; never spray in hot weather."],
 "leaf_mold": ["Remove affected leaves, improve ventilation, and reduce leaf wetness and excess humidity.", "Use clean seedlings and mature compost; avoid untested foliar mixtures in humid conditions."],
 "bacterial": ["Use clean seed or seedlings, sanitize tools, and avoid handling plants when foliage is wet.", "Remove severely affected plants; compost only through a verified hot-composting process."],
 "virus": ["Remove and safely dispose of infected plants; use clean planting material, reflective mulch, and insect-proof netting where practical.", "Control aphids or whiteflies with monitoring and locally approved biological methods; no spray cures a virus-infected plant."],
 "mites": ["Conserve predatory mites and ladybirds; reduce dust and avoid unnecessary broad-spectrum insecticides.", "A neem-based biopesticide may help with mites only if labeled for the crop and pest; follow its label and patch-test first."],
 "greening": ["Remove confirmed infected trees and replant with certified disease-free saplings.", "Monitor psylla and protect beneficial insects; no organic spray cures an infected tree."],
 "esca": ["Prune infected wood during dry weather, disinfect tools between cuts, and remove severely affected vines.", "Use healthy planting material and maintain soil organic matter with mature compost; no reliable organic cure exists for established Esca."],
 "healthy": ["Build soil with mature compost or vermicompost, use mulch, rotate crops, and base nutrient additions on a soil test.", "Neem cake can be used as a soil amendment where locally recommended; follow the product label and crop guidance."],
}
ORGANIC_NOTE = "Use only fully decomposed, well-handled farmyard manure; never apply fresh animal faeces to crops or edible parts. Camphor, raw cow-urine, jaggery, buttermilk, and neem-leaf-paste sprays are not standardized disease cures and may burn leaves or contaminate produce. Ask your KVK before trying traditional mixtures, and patch-test any permitted product."
MAP = {
 "Apple___Apple_scab": "scab", "Apple___Black_rot": "black_rot", "Apple___Cedar_apple_rust": "rust",
 "Cherry_(including_sour)___Powdery_mildew": "mildew", "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": "leaf_spot",
 "Corn_(maize)___Common_rust_": "rust", "Corn_(maize)___Northern_Leaf_Blight": "leaf_spot",
 "Grape___Black_rot": "black_rot", "Grape___Esca_(Black_Measles)": "esca", "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": "leaf_spot",
 "Orange___Haunglongbing_(Citrus_greening)": "greening", "Peach___Bacterial_spot": "bacterial", "Pepper,_bell___Bacterial_spot": "bacterial",
 "Potato___Early_blight": "early_blight", "Potato___Late_blight": "late_blight", "Squash___Powdery_mildew": "mildew",
 "Strawberry___Leaf_scorch": "leaf_spot", "Tomato___Bacterial_spot": "bacterial", "Tomato___Early_blight": "early_blight",
 "Tomato___Late_blight": "late_blight", "Tomato___Leaf_Mold": "leaf_mold", "Tomato___Septoria_leaf_spot": "leaf_spot",
 "Tomato___Spider_mites Two-spotted_spider_mite": "mites", "Tomato___Target_Spot": "leaf_spot",
 "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "virus", "Tomato___Tomato_mosaic_virus": "virus",
}
def treatment(label):
    crop, _, dis = label.partition("___")
    grp = "healthy" if dis.lower() == "healthy" else MAP.get(label, "leaf_spot")
    typ, advice, fert, npk, hormone, water, cost, pids = G[grp]
    clean = lambda s: s.replace("_", " ").replace("(including sour)", "").replace(" ,", ",").strip()
    return dict(crop=clean(crop), disease=("Healthy" if grp == "healthy" else clean(dis)), group=grp, type=typ, advice=advice, fertilizer=fert, organic=ORGANIC[grp], organic_note=ORGANIC_NOTE, npk=npk, hormone=hormone, water=water, cost=cost, product_ids=pids)
