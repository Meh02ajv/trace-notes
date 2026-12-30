from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
class WorkspaceOut(BaseModel):
    model_config=ConfigDict(from_attributes=True); id:int; name:str; type:str; credits_used:float; credits_total:float
class SessionCreate(BaseModel):
    workspace_id:int=1; title:str=Field(min_length=1,max_length=200); folder:str="Unfiled"; source:str="live"; language_in:str="English"; language_out:str="English"; consent_confirmed:bool; consent_policy_version:str="2026-12-11"
class SessionOut(BaseModel):
    model_config=ConfigDict(from_attributes=True); id:int; workspace_id:int; title:str; folder:str; tags:str; source:str; language_in:str; language_out:str; duration_seconds:int; status:str; consent_confirmed:bool; consent_at:datetime|None; consent_policy_version:str|None; original_filename:str|None; created_at:datetime
class SegmentOut(BaseModel):
    model_config=ConfigDict(from_attributes=True); id:int; start_seconds:int; end_seconds:int; speaker:str; text:str; confidence:float
class OutputOut(BaseModel):
    model_config=ConfigDict(from_attributes=True); id:int; type:str; title:str; content:str; citation_seconds:int|None
class SessionDetail(SessionOut): segments:list[SegmentOut]=[]; outputs:list[OutputOut]=[]
class SessionUpdate(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=200); folder:str|None=Field(default=None,max_length=120); tags:str|None=Field(default=None,max_length=500)
class StopIn(BaseModel): duration_seconds:int=Field(ge=0,le=86400)
class SignupIn(BaseModel):
    email:str=Field(min_length=5,max_length=255); password:str=Field(min_length=12,max_length=200); name:str|None=Field(default=None,max_length=100); over_18:bool; accept_terms:bool; marketing_opt_in:bool=False
class LoginIn(BaseModel): email:str=Field(min_length=5,max_length=255); password:str=Field(min_length=1,max_length=200)
class VerifyEmailIn(BaseModel): token:str=Field(min_length=20,max_length=200)
class QuestionIn(BaseModel): question:str=Field(min_length=2,max_length=1000)
class AnswerOut(BaseModel): answer:str; sources:list[SegmentOut]
class SettingsUpdate(BaseModel):
    delete_audio_after_processing:bool|None=None; voice_profile_opt_in:bool|None=None; processing_notifications:bool|None=None; interface_language:str|None=None; output_language:str|None=None; default_export:str|None=None
