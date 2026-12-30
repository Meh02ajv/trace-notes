from datetime import UTC, datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def utcnow(): return datetime.now(UTC).replace(tzinfo=None)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    api_key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    locale: Mapped[str] = mapped_column(String(10), default="en")
    workspaces: Mapped[list["Workspace"]] = relationship(cascade="all, delete-orphan")

class Workspace(Base):
    __tablename__ = "workspaces"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(20), default="Student")
    credits_used: Mapped[float] = mapped_column(Float, default=0.0)
    credits_total: Mapped[float] = mapped_column(Float, default=5.0)
    sessions: Mapped[list["Session"]] = relationship(back_populates="workspace", cascade="all, delete-orphan")

class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"))
    title: Mapped[str] = mapped_column(String(200)); folder: Mapped[str] = mapped_column(String(120), default="Unfiled"); tags: Mapped[str] = mapped_column(String(500), default="")
    source: Mapped[str] = mapped_column(String(20), default="upload"); language_in: Mapped[str] = mapped_column(String(80), default="English"); language_out: Mapped[str] = mapped_column(String(80), default="English")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0); status: Mapped[str] = mapped_column(String(30), default="Awaiting provider")
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False); consent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True); consent_policy_version: Mapped[str | None] = mapped_column(String(30), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True); storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    workspace: Mapped[Workspace] = relationship(back_populates="sessions"); segments: Mapped[list["TranscriptSegment"]] = relationship(cascade="all, delete-orphan"); outputs: Mapped[list["Output"]] = relationship(cascade="all, delete-orphan")

class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"
    id: Mapped[int] = mapped_column(primary_key=True); session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id")); start_seconds: Mapped[int] = mapped_column(Integer); end_seconds: Mapped[int] = mapped_column(Integer); speaker: Mapped[str] = mapped_column(String(100), default="Speaker"); text: Mapped[str] = mapped_column(Text); confidence: Mapped[float] = mapped_column(Float, default=1.0)

class Output(Base):
    __tablename__ = "outputs"
    id: Mapped[int] = mapped_column(primary_key=True); session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id")); type: Mapped[str] = mapped_column(String(40)); title: Mapped[str] = mapped_column(String(200)); content: Mapped[str] = mapped_column(Text); citation_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

class Setting(Base):
    __tablename__ = "settings"
    id: Mapped[int] = mapped_column(primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id")); key: Mapped[str] = mapped_column(String(120)); value: Mapped[str] = mapped_column(Text)

class UsageEvent(Base):
    __tablename__ = "usage_events"
    id: Mapped[int] = mapped_column(primary_key=True); workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id")); session_id: Mapped[int | None] = mapped_column(ForeignKey("sessions.id"), nullable=True); stage: Mapped[str] = mapped_column(String(40)); units: Mapped[float] = mapped_column(Float, default=0); provider: Mapped[str] = mapped_column(String(80), default="local"); created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
