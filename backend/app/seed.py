from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from .models import Output, Session, TranscriptSegment, User, UsageEvent, Workspace, utcnow
from .security import hash_api_key, hash_password

def seed(db: DBSession, api_key: str):
    if db.scalar(select(User.id).limit(1)): return
    user = User(email="camille@example.test", name="Camille", password_hash=hash_password("demo-password-2026"), api_key_hash=hash_api_key(api_key), email_verified=True, locale="en")
    db.add(user); db.flush()
    ws = Workspace(owner_id=user.id, name="Camille's study workspace", type="Student", credits_used=3.5, credits_total=5.0)
    professional = Workspace(owner_id=user.id, name="Camille's professional workspace", type="Professional", credits_used=0.5, credits_total=10.0)
    db.add_all([ws, professional]); db.flush()
    samples=[("Neural Networks — Week 6","Machine Learning","English + French",4680,"Ready"),("Research methods seminar","Research Methods","English",3120,"Ready"),("Thermodynamics — entropy","Physics 204","French",3840,"Awaiting provider"),("Group project planning","Capstone","English",2280,"Failed")]
    for title,folder,language,duration,status in samples:
        item=Session(workspace_id=ws.id,title=title,folder=folder,language_in=language,language_out="English",duration_seconds=duration,status=status,consent_confirmed=True,consent_at=utcnow(),consent_policy_version="2026-12-11")
        db.add(item); db.flush()
        if title.startswith("Neural"):
            for start,end,speaker,text,confidence in [(762,774,"Dr. Morgan","Backpropagation calculates how much each parameter contributed to the final error.",.98),(768,786,"Dr. Morgan","The chain rule lets us move backward through the computational graph, one local derivative at a time.",.99),(786,814,"Dr. Morgan","Le taux d’apprentissage controls the size of each update; too large can overshoot the minimum.",.82)]: db.add(TranscriptSegment(session_id=item.id,start_seconds=start,end_seconds=end,speaker=speaker,text=text,confidence=confidence))
            db.add_all([Output(session_id=item.id,type="summary",title="Backpropagation",content="Backpropagation assigns responsibility for prediction error by applying the chain rule from output toward input.",citation_seconds=768),Output(session_id=item.id,type="summary",title="Learning rate",content="The learning rate controls update size. Large values may skip a minimum; very small values can make progress too slow.",citation_seconds=786)])
            db.add(UsageEvent(workspace_id=ws.id,session_id=item.id,stage="transcription",units=1.3,provider="seed"))
    db.commit()
