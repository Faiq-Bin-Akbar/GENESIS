from datetime import datetime
from functools import wraps
from flask import Blueprint, render_template as page, request, redirect, session, flash, abort, g
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash
from .models import *
from .ai_engine import analyze, rank_teams, haversine

bp = Blueprint("main", __name__)
MANAGE = {"teams": (Team, "name team_type latitude longitude personnel equipment status"),
    "hospitals": (Hospital, "name location latitude longitude total_beds available_beds facilities contact"),
    "shelters": (Shelter, "name location latitude longitude capacity occupied contact"),
    "resources": (Resource, "name storage quantity minimum")}

def roles(*allowed):
    def wrap(f):
        @wraps(f)
        def inner(*a, **k):
            g.user = db.session.get(User, session.get("uid", 0))
            if not g.user: return redirect("/login")
            if allowed and g.user.role not in (*allowed, "admin"): abort(403)
            return f(*a, **k)
        return inner
    return wrap

def log(action): db.session.add(Audit(user_id=g.user.id, action=action))

def save(message):
    try:
        db.session.commit(); flash(message); return True
    except IntegrityError:
        db.session.rollback(); flash("Not saved: duplicate or invalid values."); return False

def number(name, kind=float, low=0, high=10**9):
    value = kind(request.form.get(name) or 0)
    if not low <= value <= high: raise ValueError(name)
    return value

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = User.query.filter_by(username=request.form.get("username", "")).first()
        if u and check_password_hash(u.password_hash, request.form.get("password", "")):
            session.clear(); session["uid"] = u.id; return redirect("/")
        flash("Wrong username or password.")
    return page("login.html")

@bp.post("/logout")
def logout():
    session.clear(); return redirect("/login")

def latest():
    return [(r, r.predictions[-1]) for r in Report.query.order_by(Report.reported_at.desc()) if r.predictions]

@bp.route("/")
@roles()
def dashboard():
    rows, teams, hosp, shel = latest(), Team.query.all(), Hospital.query.all(), Shelter.query.all()
    low = Resource.query.filter(Resource.quantity <= Resource.minimum).count()
    stats = {"Incidents": len(rows), "Critical": sum(p.priority == "CRITICAL" for _, p in rows),
        "High priority": sum(p.priority == "HIGH" for _, p in rows),
        "Teams available": sum(t.status == "AVAILABLE" for t in teams),
        "Teams busy": sum(t.status == "BUSY" for t in teams),
        "Hospital beds": sum(h.available_beds for h in hosp),
        "Shelter places": sum(s.available for s in shel), "Low stock": low}
    def tally(values):
        out = {}
        for v in values: out[v] = out.get(v, 0) + 1
        return out
    charts = [tally(p.classification for _, p in rows), tally(p.priority for _, p in rows),
        tally(r.reported_at.strftime("%m-%d") for r, _ in reversed(rows))]
    color = {"CRITICAL": "#d62839", "HIGH": "#f77f00", "MEDIUM": "#e9b400", "LOW": "#2a9d5b"}
    pins = [[r.latitude, r.longitude, color[p.priority], f"{r.disaster.title}: {p.priority} {p.score}"] for r, p in rows]
    pins += [[t.latitude, t.longitude, "#1d4ed8", f"{t.name}: {t.status}"] for t in teams]
    pins += [[h.latitude, h.longitude, "#7b2cbf", f"{h.name}: {h.available_beds} beds free"] for h in hosp]
    pins += [[s.latitude, s.longitude, "#087f8c", f"{s.name}: {s.available} places free"] for s in shel]
    return page("dashboard.html", stats=stats, charts=charts, pins=pins)

@bp.route("/reports")
@roles()
def reports():
    q, pr = request.args.get("q", "").lower(), request.args.get("priority", "")
    rows = [(r, p) for r, p in latest() if (not pr or p.priority == pr)
            and q in f"{r.disaster.title} {r.location} {p.classification}".lower()]
    return page("reports.html", rows=rows, q=q, pr=pr)

@bp.route("/reports/new", methods=["GET", "POST"])
@bp.route("/reports/<int:rid>/edit", methods=["GET", "POST"])
@roles("operator", "coordinator")
def report_form(rid=None):
    r = db.get_or_404(Report, rid) if rid else None
    if request.method == "POST":
        try:
            f = request.form
            text = {k: f[k].strip() for k in ("title", "description", "location")}
            if not all(text.values()) or not f["latitude"] or not f["longitude"]: raise ValueError
            data = dict(description=text["description"], location=text["location"],
                latitude=number("latitude", low=-90, high=90), longitude=number("longitude", low=-180, high=180),
                water_level=number("water_level"), reported_at=datetime.fromisoformat(f["reported_at"]),
                **{k: number(k, int) for k in ("affected", "injured", "trapped")})
        except (ValueError, KeyError):
            flash("Check the form: all fields must be filled with valid values.")
            return page("report_form.html", r=r), 400
        result = analyze(data["description"], **{k: data[k] for k in ("affected", "injured", "trapped", "water_level")})
        if not r: r = Report(disaster=Disaster(), reported_by=g.user.id); db.session.add(r)
        for k, v in data.items(): setattr(r, k, v)
        r.disaster.title, r.disaster.disaster_type = text["title"], result["classification"]
        db.session.add(Prediction(report=r, **result))
        log(f"Saved and analysed report: {text['title']}")
        if save("Report analysed."): return redirect(f"/reports/{r.id}")
    return page("report_form.html", r=r)

@bp.route("/reports/<int:rid>")
@roles()
def detail(rid):
    r = db.get_or_404(Report, rid); p = r.predictions[-1]
    hospitals = sorted(((round(haversine(r.latitude, r.longitude, h.latitude, h.longitude), 1), h)
        for h in Hospital.query.filter(Hospital.available_beds > 0)), key=lambda x: x[0])[:3]
    return page("detail.html", r=r, p=p, hospitals=hospitals,
        teams=rank_teams(r, Team.query.all(), p.classification, p.score)[:3])

@bp.post("/reports/<int:rid>/decide/<int:tid>")
@roles("coordinator")
def decide(rid, tid):
    r = db.get_or_404(Report, rid)
    team = Team.query.filter_by(id=tid).with_for_update().first_or_404()
    status = "ASSIGNED" if request.form.get("choice") == "approve" else "REJECTED"
    if status == "ASSIGNED":
        if team.status != "AVAILABLE":
            flash("That team is not available."); return redirect(f"/reports/{rid}")
        team.status = "BUSY"
    db.session.add(Assignment(report_id=r.id, team_id=team.id, status=status, decided_by=g.user.id))
    log(f"{status}: {team.name} for report {r.id}")
    save(f"Recommendation {status.lower()}.")
    return redirect("/assignments")

@bp.route("/assignments")
@roles()
def assignments():
    return page("assignments.html", rows=Assignment.query.order_by(Assignment.id.desc()),
                logs=Audit.query.order_by(Audit.id.desc()).limit(30))

@bp.post("/assignments/<int:aid>")
@roles("coordinator")
def close(aid):
    a = Assignment.query.filter_by(id=aid).with_for_update().first_or_404()
    status = request.form.get("status")
    if a.status != "ASSIGNED" or status not in ("COMPLETED", "CANCELLED"): abort(400)
    a.status, a.team.status = status, "AVAILABLE"
    log(f"Assignment {a.id} {status}"); save("Assignment updated.")
    return redirect("/assignments")

@bp.route("/manage/<kind>", methods=["GET", "POST"])
@bp.route("/manage/<kind>/<int:item_id>", methods=["GET", "POST"])
@roles()
def manage(kind, item_id=None):
    if kind not in MANAGE: abort(404)
    model, names = MANAGE[kind]; names = names.split()
    item = db.get_or_404(model, item_id) if item_id else None
    if request.method == "POST":
        if g.user.role == "operator": abort(403)
        try:
            data = {}
            for n in names:
                column = model.__table__.c[n]; raw = request.form.get(n, "").strip()
                if not raw: raise ValueError(n)
                data[n] = column.type.python_type(raw)
        except ValueError:
            flash("Fill every field with a valid value."); return redirect(request.path)
        item = item or model()
        for k, v in data.items(): setattr(item, k, v)
        db.session.add(item)
        log(f"{kind} saved: " + ", ".join(f"{k}={v}" for k, v in data.items()))
        save("Saved."); return redirect(f"/manage/{kind}")
    return page("manage.html", kind=kind, names=names, item=item, items=model.query.order_by(model.id))
