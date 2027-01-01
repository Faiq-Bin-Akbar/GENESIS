from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from .models import *
from .ai_engine import analyze

def seed():
    if User.query.first(): return print("Already seeded.")
    add = db.session.add
    for name, role in (("admin","admin"), ("coordinator","coordinator"), ("operator","operator")):
        add(User(username=name, role=role, password_hash=generate_password_hash("Demo@12345")))
    for i,(title,text,place,lat,lon,a,inj,tr,w) in enumerate([
        ("Nullah Lai flood","Flood water rising, children stranded","Gawalmandi",33.607,73.056,400,12,8,2.1),
        ("Market fire","Fire and smoke spreading through shops","Raja Bazaar",33.616,73.058,80,6,2,0),
        ("Plaza collapse","Building collapsed, people under rubble","Saddar",33.595,73.050,40,15,11,0),
        ("Tremor damage","Earthquake tremor cracked houses","Bahria Town",33.530,73.120,120,3,0,0),
        ("Road blockage","Fallen tree blocking road","Chaklala",33.601,73.095,10,0,0,0)]):
        r = Report(disaster=Disaster(title=title, disaster_type=analyze(text)["classification"]), description=text,
            location=place, latitude=lat, longitude=lon, affected=a, injured=inj, trapped=tr, water_level=w,
            reported_at=datetime.now()-timedelta(days=i))
        add(Prediction(report=r, **analyze(text,a,inj,tr,w)))
    for n,k,lat,lon,p,e in (("Aqua 1","Water Rescue",33.62,73.07,12,"Boats"),("Fire 7","Fire",33.60,73.04,10,"Fire engine"),
        ("USAR Alpha","Search and Rescue",33.68,73.05,18,"Cutters, sensors"),("Medic 3","Medical",33.58,73.07,6,"Ambulance")):
        add(Team(name=n, team_type=k, latitude=lat, longitude=lon, personnel=p, equipment=e))
    for n,lat,lon,t,f in (("Demo General Hospital",33.63,73.07,500,120),("Demo City Hospital",33.59,73.06,200,35),("Demo Trauma Centre",33.70,73.05,300,0)):
        add(Hospital(name=n, location="Demo area", latitude=lat, longitude=lon, total_beds=t, available_beds=f, facilities="Emergency, ICU", contact="000-000000"))
    for n,lat,lon,c,o in (("School Shelter",33.61,73.08,300,140),("Stadium Shelter",33.64,73.075,900,850),("Community Hall",33.57,73.04,150,20)):
        add(Shelter(name=n, location="Demo area", latitude=lat, longitude=lon, capacity=c, occupied=o, contact="000-000000"))
    for n,q,m in (("Food packs",800,200),("Drinking water (L)",150,500),("Medical kits",40,50),("Blankets",600,100),("Rescue boats",5,3),("First-aid equipment",90,30)):
        add(Resource(name=n, storage="Central warehouse", quantity=q, minimum=m))
    db.session.commit(); print("Demo data added.")
