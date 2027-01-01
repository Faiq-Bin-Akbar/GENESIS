"""Explainable keyword classifier and weighted severity score."""
import math, re
KEYWORDS = {"Flood": "flood water river submerged rain overflow drown",
    "Earthquake": "earthquake quake tremor aftershock seismic",
    "Fire": "fire smoke flames burning blaze explosion",
    "Building Collapse": "collapse collapsed rubble debris building roof"}
BASE = {"Flood": 10, "Earthquake": 15, "Fire": 14, "Building Collapse": 15, "Other": 5}
SKILLS = {"Flood": "Water Rescue", "Earthquake": "Search and Rescue", "Fire": "Fire",
    "Building Collapse": "Search and Rescue", "Other": "Medical"}

def classify(text):
    words = re.findall(r"[a-z]+", text.lower())
    hits = {k: sum(w.startswith(tuple(v.split())) for w in words) for k, v in KEYWORDS.items()}
    best = max(hits, key=hits.get)
    return best if hits[best] else "Other"

def analyze(description, affected=0, injured=0, trapped=0, water_level=0):
    kind = classify(description)
    factors = [(f"{kind} base risk", BASE[kind])]
    for label, value, rate, cap in (("trapped", trapped, 4, 35), ("injured", injured, 1.5, 25),
            ("affected", affected, .05, 15), ("m water", water_level, 8, 20)):
        if value > 0:
            factors.append((f"{value:g} {label}", min(cap, math.ceil(value * rate))))
    if re.search(r"child|elderly|gas leak|spreading|rising", description, re.I):
        factors.append(("vulnerable people or escalating hazard", 10))
    score = min(100, sum(p for _, p in factors))
    priority = "CRITICAL" if score >= 75 else "HIGH" if score >= 50 else "MEDIUM" if score >= 25 else "LOW"
    why = "; ".join(f"{n} (+{p})" for n, p in factors)
    return dict(classification=kind, score=score, priority=priority, explanation=why)

def haversine(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 12742 * math.asin(math.sqrt(h))

def rank_teams(report, teams, kind, score):
    out = []
    for t in teams:
        if t.status != "AVAILABLE" or not t.personnel: continue
        km = haversine(report.latitude, report.longitude, t.latitude, t.longitude)
        match = t.team_type == SKILLS[kind]
        points = 50*match + 35/(1+km/20) + min(15, t.personnel*(score/100))
        out.append((round(points, 1), round(km, 1), match, t))
    return sorted(out, key=lambda x: -x[0])
