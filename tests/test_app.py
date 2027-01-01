import pytest
from app import create_app
from app.models import *
from app.seed import seed
from app.ai_engine import analyze, haversine

@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all(); seed(); yield app.test_client()

def login(c, name="coordinator"):
    c.post("/login", data={"username": name, "password": "Demo@12345"})

def test_ai_and_distance():
    assert analyze("flood water rising", trapped=10, injured=10, water_level=2)["priority"] == "CRITICAL"
    assert analyze("fallen tree")["priority"] == "LOW"
    assert 110 < haversine(0, 0, 0, 1) < 112

def test_pages_and_auth(client):
    assert client.get("/").status_code == 302
    login(client)
    for url in ["/", "/reports", "/reports/1", "/reports/1/edit", "/reports/new", "/assignments",
                "/manage/teams", "/manage/hospitals/1", "/manage/shelters", "/manage/resources"]:
        assert client.get(url).status_code == 200, url

def test_report_validation_and_analysis(client):
    login(client, "operator")
    data = dict(title="T", description="fire", location="X", latitude="33", longitude="73", affected="1",
                injured="0", trapped="0", water_level="0", reported_at="2026-12-31T10:00")
    assert client.post("/reports/new", data=data).status_code == 302
    assert client.post("/reports/new", data={**data, "latitude": "200"}).status_code == 400
    assert client.post("/reports/1/decide/1").status_code == 403

def test_no_double_assignment(client):
    login(client)
    for rid in (1, 2):
        client.post(f"/reports/{rid}/decide/1", data={"choice": "approve"})
    assert Assignment.query.filter_by(status="ASSIGNED").count() == 1
    client.post("/assignments/1", data={"status": "COMPLETED"})
    assert db.session.get(Team, 1).status == "AVAILABLE"
