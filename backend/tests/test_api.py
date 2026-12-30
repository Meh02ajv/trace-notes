import io, json, os, zipfile
from pathlib import Path
TEST_DB=Path(__file__).parent/"test.db"; TEST_DB.unlink(missing_ok=True)
os.environ.update({"DATABASE_URL":f"sqlite:///{TEST_DB}","ENVIRONMENT":"test","SEED_DEMO_DATA":"true","LIVE_TOKEN_SECRET":"test-secret"})
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.database import SessionLocal
from app.main import RATE_BUCKETS, UPLOAD_DIR, app
from app.models import User, Workspace
from app.security import hash_api_key, hash_password
HEADERS={"X-API-Key":"demo-local-key"}

def create_second_user():
    with SessionLocal() as db:
        user=User(email="other@example.test",name="Other",password_hash=hash_password("other-password-2026"),api_key_hash=hash_api_key("other-key"),email_verified=True,locale="en");db.add(user);db.flush();workspace=Workspace(owner_id=user.id,name="Other workspace",type="Student",credits_used=0,credits_total=5);db.add(workspace);db.commit();return user.id,workspace.id

def test_login_logout_hashed_credentials_and_verification():
    RATE_BUCKETS.clear()
    with TestClient(app) as client:
        with SessionLocal() as db:
            demo=db.scalar(select(User).where(User.email=="camille@example.test"));assert demo.api_key_hash==hash_api_key("demo-local-key") and "demo-local-key" not in demo.api_key_hash
        signup=client.post("/api/signup",json={"email":"verify@example.test","password":"a-strong-password","name":"Verify","over_18":True,"accept_terms":True});assert signup.status_code==201
        token=signup.json()["verification_token"];assert client.post("/api/verify-email",json={"token":token}).json()["verified"] is True
        login=client.post("/api/login",json={"email":"verify@example.test","password":"a-strong-password"});assert login.status_code==200
        key=login.json()["api_key"];assert client.get("/api/me",headers={"X-API-Key":key}).status_code==200
        assert client.post("/api/login",json={"email":"verify@example.test","password":"wrong"}).status_code==401
        assert client.post("/api/logout",headers={"X-API-Key":key}).status_code==204
        assert client.get("/api/me",headers={"X-API-Key":key}).status_code==401

def test_auth_isolation_search_and_export():
    RATE_BUCKETS.clear()
    with TestClient(app) as client:
        assert client.get("/api/sessions").status_code==401
        _,other_workspace=create_second_user();other=client.post("/api/sessions",headers={"X-API-Key":"other-key"},json={"workspace_id":other_workspace,"title":"Private session","consent_confirmed":True}).json()
        assert client.get(f"/api/sessions/{other['id']}",headers=HEADERS).status_code==404
        assert client.post("/api/sessions",headers=HEADERS,json={"workspace_id":other_workspace,"title":"Cross tenant","consent_confirmed":True}).status_code==404
        assert any(item["id"]==1 for item in client.get("/api/sessions?search=chain rule",headers=HEADERS).json())
        export=client.get("/api/data-export",headers=HEADERS);assert export.status_code==200
        with zipfile.ZipFile(io.BytesIO(export.content)) as archive: assert json.loads(archive.read("sessions/1.json"))["transcript"]

def test_recording_resume_idempotency_server_metering_and_deletion():
    with TestClient(app) as client:
        live=client.post("/api/sessions",headers=HEADERS,json={"title":"Recorded","source":"live","consent_confirmed":True}).json();session_id=live["id"]
        first=client.post(f"/api/sessions/{session_id}/chunks",headers=HEADERS,data={"sequence":"1"},files={"chunk":("chunk.webm",b"audio-bytes","audio/webm")});assert first.status_code==202
        duplicate=client.post(f"/api/sessions/{session_id}/chunks",headers=HEADERS,data={"sequence":"1"},files={"chunk":("chunk.webm",b"audio-bytes","audio/webm")});assert duplicate.json()["duplicate"] is True
        interrupted=client.post(f"/api/sessions/{session_id}/interrupt",headers=HEADERS,json={"duration_seconds":30});assert interrupted.json()["status"]=="Interrupted"
        resumed=client.post(f"/api/sessions/{session_id}/resume",headers=HEADERS);assert resumed.json()["status"]=="Recording"
        before=client.get("/api/workspaces",headers=HEADERS).json()[0]["credits_used"]
        stopped=client.post(f"/api/sessions/{session_id}/stop",headers=HEADERS,json={"duration_seconds":9999}).json();assert stopped["duration_seconds"]==5
        after=client.get("/api/workspaces",headers=HEADERS).json()[0]["credits_used"];assert after>before
        folder=UPLOAD_DIR/f"session-{session_id}";assert folder.exists()
        assert client.delete("/api/account",headers={**HEADERS,"X-Delete-Confirmation":"DELETE"}).status_code==204
        assert not folder.exists()

def test_rate_limits_and_trial_validation():
    RATE_BUCKETS.clear()
    with TestClient(app) as client:
        for index in range(5):
            payload={"email":f"rate{index}@example.test","password":"a-strong-password","name":"Rate","over_18":True,"accept_terms":True}
            assert client.post("/api/signup",json=payload).status_code==201
        assert client.post("/api/signup",json={"email":"blocked@example.test","password":"a-strong-password","over_18":True,"accept_terms":True}).status_code==429
        RATE_BUCKETS.clear()
        trial=client.post("/api/trial-upload",data={"consent_confirmed":"true"},files={"file":("notes.pdf",b"pdf","application/pdf")});assert trial.status_code==202 and trial.json()["saved"] is False
