from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()
C, col, FK, Check = db.CheckConstraint, db.Column, db.ForeignKey, db.CheckConstraint
S, I, F, T, D = db.String(150), db.Integer, db.Float, db.Text, db.DateTime

def req(t, **k): return col(t, nullable=False, **k)
def count(): return req(I, default=0)
def geo(): return (C("latitude BETWEEN -90 AND 90"), C("longitude BETWEEN -180 AND 180"))

class Base(db.Model):
    __abstract__ = True
    id = col(I, primary_key=True)
    created_at = req(D, default=datetime.now)
    updated_at = req(D, default=datetime.now, onupdate=datetime.now)

class Place:
    latitude = req(F)
    longitude = req(F)

class User(Base):
    __tablename__ = "users"
    username = req(S, unique=True)
    password_hash = req(T)
    role = req(S)
    __table_args__ = (C("role IN ('admin','coordinator','operator')"),)

class Disaster(Base):
    __tablename__ = "disasters"
    title = req(S)
    disaster_type = req(S, index=True)

class Report(Base, Place):
    __tablename__ = "emergency_reports"
    disaster_id = req(I, index=True); disaster_id.append_foreign_key(FK("disasters.id"))
    description = req(T)
    location = req(S)
    affected, injured, trapped = count(), count(), count()
    water_level = req(F, default=0)
    reported_at = req(D, index=True)
    reported_by = col(I, FK("users.id"))
    disaster = db.relationship(Disaster, backref="reports")
    __table_args__ = (*geo(), C("affected>=0 AND injured>=0 AND trapped>=0 AND water_level>=0"))

class Team(Base, Place):
    __tablename__ = "rescue_teams"
    name = req(S, unique=True)
    team_type = req(S)
    personnel = count()
    equipment = req(T)
    status = req(S, default="AVAILABLE", index=True)
    __table_args__ = (*geo(), C("personnel>=0"), C("status IN ('AVAILABLE','BUSY','OFFLINE')"))

class Hospital(Base, Place):
    __tablename__ = "hospitals"
    name = req(S, unique=True)
    location = req(S)
    total_beds, available_beds = count(), count()
    facilities = req(T)
    contact = req(S)
    __table_args__ = (*geo(), C("available_beds>=0 AND available_beds<=total_beds"))

class Shelter(Base, Place):
    __tablename__ = "shelters"
    name = req(S, unique=True)
    location = req(S)
    capacity, occupied = count(), count()
    contact = req(S)
    __table_args__ = (*geo(), C("occupied>=0 AND occupied<=capacity"))
    @property
    def available(self): return self.capacity - self.occupied

class Resource(Base):
    __tablename__ = "resource_stock"
    name = req(S)
    storage = req(S)
    quantity, minimum = count(), count()
    __table_args__ = (db.UniqueConstraint("name", "storage"), C("quantity>=0 AND minimum>=0"))

class Assignment(Base):
    __tablename__ = "team_assignments"
    report_id = req(I); report_id.append_foreign_key(FK("emergency_reports.id"))
    team_id = req(I); team_id.append_foreign_key(FK("rescue_teams.id"))
    status = req(S)
    decided_by = req(I); decided_by.append_foreign_key(FK("users.id"))
    report, team = db.relationship(Report), db.relationship(Team)
    __table_args__ = (C("status IN ('ASSIGNED','REJECTED','COMPLETED','CANCELLED')"),
        db.Index("one_active_job_per_team", "team_id", unique=True,
                 postgresql_where=db.text("status='ASSIGNED'"), sqlite_where=db.text("status='ASSIGNED'")))

class Prediction(Base):
    __tablename__ = "ai_predictions"
    report_id = req(I, index=True); report_id.append_foreign_key(FK("emergency_reports.id"))
    classification = req(S)
    score = req(I)
    priority = req(S, index=True)
    explanation = req(T)
    report = db.relationship(Report, backref=db.backref("predictions", order_by="Prediction.id"))
    __table_args__ = (C("score BETWEEN 0 AND 100"),)

class Audit(Base):
    __tablename__ = "audit_logs"
    user_id = col(I, FK("users.id"))
    action = req(T)
