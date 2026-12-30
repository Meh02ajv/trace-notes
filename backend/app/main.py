import csv, io, json, zipfile
from contextlib import asynccontextmanager
from pathlib import Path
import hashlib, hmac, secrets, shutil, time
from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import and_, delete, exists, or_, select
from sqlalchemy.orm import Session as DBSession
from .config import BASE_DIR, settings
from .database import Base, SessionLocal, engine, get_db
from .models import Output, Session, Setting, TranscriptSegment, UsageEvent, User, Workspace, utcnow
from .schemas import AnswerOut, LoginIn, QuestionIn, SegmentOut, SessionCreate, SessionDetail, SessionOut, SessionUpdate, SettingsUpdate, SignupIn, StopIn, VerifyEmailIn, WorkspaceOut
from .security import get_current_user, hash_api_key, hash_password, new_api_key, verify_password
from .seed import seed
from .services import answer_question
from . import processing

UPLOAD_DIR=BASE_DIR/"data"/"uploads"; UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
RATE_BUCKETS={}
def enforce_rate_limit(request:Request,scope:str,limit:int,window_seconds:int):
    now=time.time(); key=(scope,request.client.host if request.client else "unknown"); recent=[stamp for stamp in RATE_BUCKETS.get(key,[]) if now-stamp<window_seconds]
    if len(recent)>=limit: raise HTTPException(429,"Too many requests. Wait and try again.")
    recent.append(now); RATE_BUCKETS[key]=recent
@asynccontextmanager
async def lifespan(_:FastAPI):
    if settings.environment == "production" and (settings.seed_demo_data or settings.live_token_secret == "change-this-in-production"):
        raise RuntimeError("Production requires SEED_DEMO_DATA=false and a unique LIVE_TOKEN_SECRET.")
    Base.metadata.create_all(engine)
    if settings.seed_demo_data and settings.environment in {"development", "test"}:
        with SessionLocal() as db: seed(db, settings.demo_api_key)
    with SessionLocal() as db:
        for stuck in db.scalars(select(Session).where(Session.status=="Processing")): stuck.status="Failed"
        db.commit()
    yield
app=FastAPI(title=settings.app_name,version="2.0.0",description="Authenticated local-first Trace Notes API.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])

def owned_workspace(db,user,workspace_id):
    item=db.scalar(select(Workspace).where(and_(Workspace.id==workspace_id,Workspace.owner_id==user.id)))
    if not item: raise HTTPException(404,"Workspace not found.")
    return item
def owned_session(db,user,session_id):
    item=db.scalar(select(Session).join(Workspace).where(and_(Session.id==session_id,Workspace.owner_id==user.id)))
    if not item: raise HTTPException(404,"Session not found.")
    return item

def require_credit(ws):
    if ws.credits_used>=ws.credits_total: raise HTTPException(402,"Your hours for this workspace are used up.")
def queue(db,item,tasks):
    if not settings.ai_api_key: return
    item.status="Processing"; db.commit(); db.refresh(item); tasks.add_task(processing.process,item.id)

@app.post("/api/sessions/{session_id}/process",response_model=SessionOut,status_code=202)
def process_session(session_id:int,tasks:BackgroundTasks,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if not settings.ai_api_key: raise HTTPException(503,"No AI provider is configured on the server.")
    if item.status not in {"Failed","Awaiting provider"}: raise HTTPException(409,"This session cannot be processed now.")
    queue(db,item,tasks); return item
@app.get("/api/sessions/{session_id}/audio")
def session_audio(session_id:int,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    owned_session(db,user,session_id); path=UPLOAD_DIR/f"session-{session_id}"/"audio.mp3"
    if not path.exists(): raise HTTPException(404,"No audio is stored for this session.")
    return FileResponse(path,media_type="audio/mpeg")

@app.get("/api/health")
def health(): return {"status":"ok","environment":settings.environment}
@app.post("/api/signup",status_code=201)
def signup(payload:SignupIn,request:Request,db:DBSession=Depends(get_db)):
    enforce_rate_limit(request,"signup",5,3600)
    if not payload.accept_terms: raise HTTPException(422,"Accept the Terms and Privacy Policy to create an account.")
    if not payload.over_18: raise HTTPException(422,"This local MVP currently supports adults only.")
    email=payload.email.strip().lower()
    if "@" not in email or db.scalar(select(User).where(User.email==email)): raise HTTPException(409,"This email cannot be registered.")
    api_key,api_key_hash=new_api_key(); verification_token=secrets.token_urlsafe(32)
    user=User(email=email,name=(payload.name or email.split("@",1)[0]).strip(),password_hash=hash_password(payload.password),api_key_hash=api_key_hash,email_verified=False,verification_token_hash=hash_api_key(verification_token),locale="en")
    db.add(user); db.flush(); ws=Workspace(owner_id=user.id,name=f"{user.name}'s workspace",type="Student",credits_used=0,credits_total=5); db.add(ws); db.commit()
    response={"api_key":api_key,"user":{"id":user.id,"name":user.name,"email":user.email,"email_verified":False},"workspace_id":ws.id,"marketing_opt_in":payload.marketing_opt_in,"verification_required":True}
    if settings.environment in {"development","test"}: response["verification_token"]=verification_token
    return response
@app.post("/api/login")
def login(payload:LoginIn,request:Request,db:DBSession=Depends(get_db)):
    enforce_rate_limit(request,"login",10,900); user=db.scalar(select(User).where(User.email==payload.email.strip().lower()))
    if not user or not verify_password(payload.password,user.password_hash): raise HTTPException(401,"Email or password is incorrect.")
    api_key,api_key_hash=new_api_key(); user.api_key_hash=api_key_hash; db.commit()
    return {"api_key":api_key,"user":{"id":user.id,"name":user.name,"email":user.email,"email_verified":user.email_verified}}
@app.post("/api/verify-email")
def verify_email(payload:VerifyEmailIn,db:DBSession=Depends(get_db)):
    user=db.scalar(select(User).where(User.verification_token_hash==hash_api_key(payload.token)))
    if not user: raise HTTPException(400,"Verification token is invalid.")
    user.email_verified=True; user.verification_token_hash=None; db.commit(); return {"verified":True}
@app.post("/api/logout",status_code=204)
def logout(user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    _,replacement_hash=new_api_key(); user.api_key_hash=replacement_hash; db.commit(); return Response(status_code=204)
@app.post("/api/trial-upload",status_code=202)
def trial_upload(request:Request,file:UploadFile=File(...),consent_confirmed:bool=Form(...)):
    enforce_rate_limit(request,"trial-upload",10,3600)
    if not consent_confirmed: raise HTTPException(422,"Upload permission must be confirmed.")
    suffix=Path(file.filename or "").suffix.lower(); allowed={".mp3",".wav",".m4a",".pdf",".pptx"}
    if suffix not in allowed: raise HTTPException(415,f"Supported file types: {', '.join(sorted(allowed))}")
    size=0; limit=10*1024*1024
    while chunk:=file.file.read(1024*1024):
        size+=len(chunk)
        if size>limit: raise HTTPException(413,"Trial uploads are limited to 10 MB.")
    return {"status":"validated","filename":Path(file.filename or "upload").name,"bytes":size,"saved":False,"message":"The file was validated but not stored because no processing provider is configured. Create an account after a provider is configured to save results."}
@app.get("/api/me")
def me(user:User=Depends(get_current_user)): return {"id":user.id,"name":user.name,"email":user.email,"locale":user.locale,"email_verified":user.email_verified}
@app.get("/api/workspaces",response_model=list[WorkspaceOut])
def list_workspaces(user:User=Depends(get_current_user),db:DBSession=Depends(get_db)): return list(db.scalars(select(Workspace).where(Workspace.owner_id==user.id).order_by(Workspace.id)))
@app.get("/api/sessions",response_model=list[SessionOut])
def list_sessions(workspace_id:int|None=None,search:str|None=None,status:str|None=None,folder:str|None=None,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    query=select(Session).join(Workspace).where(Workspace.owner_id==user.id).order_by(Session.created_at.desc())
    if workspace_id: query=query.where(Session.workspace_id==workspace_id)
    if search:
        term=f"%{search}%"; transcript_match=exists(select(TranscriptSegment.id).where(and_(TranscriptSegment.session_id==Session.id,TranscriptSegment.text.ilike(term)))); query=query.where(or_(Session.title.ilike(term),Session.folder.ilike(term),transcript_match))
    if status: query=query.where(Session.status==status)
    if folder: query=query.where(Session.folder==folder)
    return list(db.scalars(query))
@app.post("/api/sessions",response_model=SessionOut,status_code=201)
def create_session(payload:SessionCreate,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    if not payload.consent_confirmed: raise HTTPException(422,"Recording permission must be confirmed.")
    ws=owned_workspace(db,user,payload.workspace_id); require_credit(ws)
    item=Session(**payload.model_dump(exclude={"consent_policy_version"}),consent_at=utcnow(),consent_policy_version=payload.consent_policy_version,status="Recording" if payload.source=="live" else "Awaiting provider")
    db.add(item); db.add(UsageEvent(workspace_id=ws.id,stage="session_created",units=0,provider="local")); db.commit(); db.refresh(item); return item
@app.get("/api/sessions/{session_id}",response_model=SessionDetail)
def get_session(session_id:int,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)): return owned_session(db,user,session_id)
@app.patch("/api/sessions/{session_id}",response_model=SessionOut)
def update_session(session_id:int,payload:SessionUpdate,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    for key,value in payload.model_dump(exclude_none=True).items(): setattr(item,key,value.strip())
    db.commit(); db.refresh(item); return item
@app.patch("/api/sessions/{session_id}/transcript/{segment_id}",response_model=SegmentOut)
def edit_segment(session_id:int,segment_id:int,text:str=Form(...),user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    owned_session(db,user,session_id); segment=db.get(TranscriptSegment,segment_id)
    if not segment or segment.session_id!=session_id: raise HTTPException(404,"Transcript segment not found.")
    if not text.strip(): raise HTTPException(422,"Transcript text cannot be empty.")
    segment.text=text.strip(); db.commit(); db.refresh(segment); return segment
@app.post("/api/sessions/{session_id}/ask",response_model=AnswerOut)
def ask(session_id:int,payload:QuestionIn,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if not item.segments: return AnswerOut(answer="This is not covered in the recording.",sources=[])
    answer,sources=answer_question(db,item,payload.question); return AnswerOut(answer=answer,sources=[SegmentOut.model_validate(s) for s in sources])
@app.post("/api/sessions/{session_id}/chunks",status_code=202)
def upload_chunk(session_id:int,chunk:UploadFile=File(...),sequence:int=Form(...),user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if item.source!="live" or item.status!="Recording": raise HTTPException(409,"Session is not accepting audio chunks.")
    folder=UPLOAD_DIR/f"session-{item.id}"; folder.mkdir(exist_ok=True); target=folder/f"{sequence:08d}.webm"; size=0; limit=10*1024*1024
    if target.exists(): return {"sequence":sequence,"bytes":target.stat().st_size,"duplicate":True}
    with target.open("wb") as output:
        while data:=chunk.file.read(1024*1024):
            size+=len(data)
            if size>limit: target.unlink(missing_ok=True); raise HTTPException(413,"Audio chunk exceeds 10 MB.")
            output.write(data)
    db.add(UsageEvent(workspace_id=item.workspace_id,session_id=item.id,stage="live_chunk_bytes",units=float(size),provider="browser")); db.commit()
    return {"sequence":sequence,"bytes":size}
@app.post("/api/sessions/{session_id}/stop",response_model=SessionOut)
def stop_session(session_id:int,payload:StopIn,tasks:BackgroundTasks,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if item.status not in {"Recording","Interrupted"}: raise HTTPException(409,"Session is not active or interrupted.")
    chunk_count=len(list((UPLOAD_DIR/f"session-{item.id}").glob("*.webm")))
    server_duration=max(item.duration_seconds,chunk_count*5)
    item.duration_seconds=server_duration; item.status="Awaiting provider"
    ws=owned_workspace(db,user,item.workspace_id); used_hours=server_duration/3600; ws.credits_used=min(ws.credits_total,ws.credits_used+used_hours)
    db.add(UsageEvent(workspace_id=item.workspace_id,session_id=item.id,stage="recording_stopped",units=used_hours,provider="server_chunk_count")); db.commit(); db.refresh(item)
    if chunk_count: queue(db,item,tasks)
    return item
@app.post("/api/sessions/{session_id}/resume",response_model=SessionOut)
def resume_session(session_id:int,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if item.source!="live" or item.status not in {"Interrupted","Recording"}: raise HTTPException(409,"Only interrupted recordings can be resumed.")
    item.status="Recording"; db.commit(); db.refresh(item); return item
@app.post("/api/sessions/{session_id}/interrupt",response_model=SessionOut)
def interrupt_session(session_id:int,payload:StopIn,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if item.status=="Recording":
        chunk_count=len(list((UPLOAD_DIR/f"session-{item.id}").glob("*.webm"))); server_duration=max(item.duration_seconds,chunk_count*5)
        item.status="Interrupted"; item.duration_seconds=server_duration; db.add(UsageEvent(workspace_id=item.workspace_id,session_id=item.id,stage="recording_interrupted",units=0,provider="server_chunk_count")); db.commit(); db.refresh(item)
    return item
@app.post("/api/sessions/{session_id}/live-token")
def live_token(session_id:int,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    owned_session(db,user,session_id); expires=int(time.time())+300; payload=f"{user.id}:{session_id}:{expires}"; signature=hmac.new(settings.live_token_secret.encode(),payload.encode(),hashlib.sha256).hexdigest(); return {"token":f"{payload}:{signature}","expires":expires}
@app.get("/api/sessions/{session_id}/export")
def export_session(session_id:int,format:str="json",user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    item=owned_session(db,user,session_id)
    if format=="txt":
        body="\n".join(f"{s.start_seconds}s {s.speaker}: {s.text}" for s in item.segments); return Response(body,media_type="text/plain",headers={"Content-Disposition":f'attachment; filename="session-{item.id}.txt"'})
    return {"session":SessionOut.model_validate(item),"transcript":[SegmentOut.model_validate(s) for s in item.segments],"outputs":[{"type":o.type,"title":o.title,"content":o.content,"citation_seconds":o.citation_seconds} for o in item.outputs]}

@app.post("/api/uploads",response_model=SessionOut,status_code=202)
def upload(tasks:BackgroundTasks,file:UploadFile=File(...),workspace_id:int=Form(1),title:str=Form("Uploaded session"),folder:str=Form("Unfiled"),language_in:str=Form("Auto-detect"),language_out:str=Form("English"),consent_confirmed:bool=Form(...),consent_policy_version:str=Form("2026-12-11"),user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    if not consent_confirmed: raise HTTPException(422,"Upload permission must be confirmed.")
    ws=owned_workspace(db,user,workspace_id); require_credit(ws); suffix=Path(file.filename or "").suffix.lower(); allowed={".mp3",".wav",".m4a",".pdf",".pptx"}
    if suffix not in allowed: raise HTTPException(415,f"Supported file types: {', '.join(sorted(allowed))}")
    item=Session(workspace_id=ws.id,title=title,folder=folder,source="upload",language_in=language_in,language_out=language_out,status="Awaiting provider",consent_confirmed=True,consent_at=utcnow(),consent_policy_version=consent_policy_version,original_filename=Path(file.filename or "upload").name)
    db.add(item); db.flush(); target=UPLOAD_DIR/f"{item.id}-{item.original_filename}"; size=0; limit=settings.max_upload_mb*1024*1024
    try:
        with target.open("wb") as output:
            while chunk:=file.file.read(1024*1024):
                size+=len(chunk)
                if size>limit: raise HTTPException(413,f"File exceeds {settings.max_upload_mb} MB.")
                output.write(chunk)
    except Exception:
        target.unlink(missing_ok=True); db.rollback(); raise
    if suffix in processing.AUDIO:
        try: hours=processing.seconds_of(target)/3600
        except Exception: target.unlink(missing_ok=True); db.rollback(); raise HTTPException(422,"This audio file could not be read.")
        pending=sum(s.duration_seconds for s in ws.sessions if s.source=="upload" and s.status!="Ready" and s.id!=item.id)/3600
        if ws.credits_used+pending+hours>ws.credits_total: target.unlink(missing_ok=True); db.rollback(); raise HTTPException(402,"This file is longer than your remaining hours.")
        item.duration_seconds=int(hours*3600)
    item.storage_path=str(target); db.add(UsageEvent(workspace_id=ws.id,session_id=item.id,stage="upload_bytes",units=float(size),provider="local")); db.commit(); db.refresh(item); queue(db,item,tasks); return item

@app.get("/api/settings")
def get_settings(user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    values={"delete_audio_after_processing":True,"voice_profile_opt_in":False,"processing_notifications":True,"interface_language":"en","output_language":"English","default_export":"PDF"}
    for row in db.scalars(select(Setting).where(Setting.user_id==user.id)): values[row.key]=json.loads(row.value)
    return values
@app.put("/api/settings")
def update_settings(payload:SettingsUpdate,user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    for key,value in payload.model_dump(exclude_none=True).items():
        row=db.scalar(select(Setting).where(and_(Setting.user_id==user.id,Setting.key==key))) or Setting(user_id=user.id,key=key,value="null")
        row.value=json.dumps(value); db.add(row)
    db.commit(); return get_settings(user,db)
@app.get("/api/data-export")
def data_export(user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    sessions=list(db.scalars(select(Session).join(Workspace).where(Workspace.owner_id==user.id))); buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,"w",zipfile.ZIP_DEFLATED) as archive:
        profile={"id":user.id,"name":user.name,"email":user.email,"locale":user.locale,"workspaces":[{"id":w.id,"name":w.name,"type":w.type,"credits_used":w.credits_used,"credits_total":w.credits_total} for w in user.workspaces]}; archive.writestr("profile.json",json.dumps(profile,indent=2))
        settings_data=get_settings(user,db); archive.writestr("settings.json",json.dumps(settings_data,indent=2))
        for item in sessions:
            payload={"session":SessionOut.model_validate(item).model_dump(mode="json"),"transcript":[SegmentOut.model_validate(s).model_dump() for s in item.segments],"outputs":[{"type":o.type,"title":o.title,"content":o.content,"citation_seconds":o.citation_seconds} for o in item.outputs]}; archive.writestr(f"sessions/{item.id}.json",json.dumps(payload,indent=2))
    return Response(buffer.getvalue(),media_type="application/zip",headers={"Content-Disposition":'attachment; filename="trace-notes-data.zip"'})
@app.delete("/api/account",status_code=204)
def delete_account(confirmation:str=Header(default="",alias="X-Delete-Confirmation"),user:User=Depends(get_current_user),db:DBSession=Depends(get_db)):
    if confirmation!="DELETE": raise HTTPException(422,"Type DELETE to confirm account deletion.")
    workspace_ids=[w.id for w in user.workspaces]; session_ids=[s.id for w in user.workspaces for s in w.sessions]; paths=[Path(s.storage_path) for w in user.workspaces for s in w.sessions if s.storage_path]
    if workspace_ids: db.execute(delete(UsageEvent).where(UsageEvent.workspace_id.in_(workspace_ids)))
    db.execute(delete(Setting).where(Setting.user_id==user.id)); db.delete(user); db.commit()
    for path in paths: path.unlink(missing_ok=True)
    for session_id in session_ids: shutil.rmtree(UPLOAD_DIR/f"session-{session_id}",ignore_errors=True)
    return Response(status_code=204)

@app.websocket("/api/live/{session_id}")
async def live_session(websocket:WebSocket,session_id:int,token:str=""):
    try:
        user_id_text,token_session_text,expires_text,signature=token.split(":",3); payload=f"{user_id_text}:{token_session_text}:{expires_text}"; expected=hmac.new(settings.live_token_secret.encode(),payload.encode(),hashlib.sha256).hexdigest()
        valid=hmac.compare_digest(signature,expected) and int(expires_text)>=int(time.time()) and int(token_session_text)==session_id
    except (ValueError,TypeError): valid=False; user_id_text="0"
    with SessionLocal() as db:
        item=db.scalar(select(Session).join(Workspace).where(and_(Session.id==session_id,Workspace.owner_id==int(user_id_text)))) if valid else None
    if not item: await websocket.close(code=4401); return
    await websocket.accept()
    try:
        while True:
            payload=await websocket.receive_json(); event=payload.get("event")
            if event=="audio-chunk": await websocket.send_json({"event":"chunk-ack","sequence":payload.get("sequence")})
            elif event=="partial-transcript": await websocket.send_json({"event":"transcript","session_id":session_id,"text":payload.get("text","")})
            elif event=="mark": await websocket.send_json({"event":"marked","at_seconds":payload.get("at_seconds",0)})
            elif event=="stop": await websocket.send_json({"event":"stopped"}); break
            else: await websocket.send_json({"event":"error","message":"Unknown event."})
    except WebSocketDisconnect: return
