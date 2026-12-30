import shutil
import subprocess
import pytest
from fastapi.testclient import TestClient
import test_api  # sets the test environment
from app import processing
from app.config import Settings, settings
from app.main import RATE_BUCKETS, app

def test_demo_off_by_default():
    assert Settings.model_fields["seed_demo_data"].default is False

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_upload_to_summary_and_audio_with_stub_provider(tmp_path, monkeypatch):
    RATE_BUCKETS.clear()
    wav = tmp_path / "a.wav"
    subprocess.run(["ffmpeg", "-f", "lavfi", "-i", "sine=duration=2", str(wav)], check=True, capture_output=True)
    monkeypatch.setattr(settings, "ai_api_key", "stub")
    def fake(path, **kw):
        if "audio" in path: return {"segments": [{"start": 0, "end": 2, "text": "La backpropagation"}]}
        number = kw["json"]["messages"][1]["content"].split("]")[0][1:]
        return {"choices": [{"message": {"content": '{"summary":[{"title":"T","content":"C","id":%s}],"flashcards":[{"question":"Q","answer":"A","id":%s}]}' % (number, number)}}]}
    monkeypatch.setattr(processing, "call", fake)
    with TestClient(app) as client:
        user = client.post("/api/signup", json={"email": "n@x.test", "password": "a-long-password-1", "over_18": True, "accept_terms": True}).json()
        head = {"X-API-Key": user["api_key"]}
        client.put("/api/settings", headers=head, json={"delete_audio_after_processing": False})
        made = client.post("/api/uploads", headers=head, data={"workspace_id": user["workspace_id"], "consent_confirmed": "true"}, files={"file": ("a.wav", wav.read_bytes())}).json()
        done = client.get(f"/api/sessions/{made['id']}", headers=head).json()
        assert done["status"] == "Ready" and len(done["outputs"]) == 2
        assert client.get(f"/api/sessions/{made['id']}/audio", headers=head).status_code == 200
        client.delete("/api/account", headers={**head, "X-Delete-Confirmation": "DELETE"})
