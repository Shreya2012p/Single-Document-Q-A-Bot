from fastapi.testclient import TestClient
from app.main import app

def test_root_route():
    # Startup loads the embedding model; integration execution needs installed requirements.
    with TestClient(app) as client:
        r=client.get("/")
        assert r.status_code==200 and r.json()["docs"]=="/docs"
