"""SQLite via SQLAlchemy. Stores ONLY class-level data: teacher validation labels (keyed by an
ephemeral item id, never a log id), tip feedback counters and PII-rejection counters."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, DateTime, Integer, String, create_engine, func, select
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .paths import VAR_DIR


class Base(DeclarativeBase):
    pass


class ValidationLabel(Base):
    __tablename__ = "validation_labels"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)  # ephemeral uuid4, not a log id
    class_code: Mapped[str] = mapped_column(String(12), index=True)
    model_label: Mapped[str] = mapped_column(String(10))  # ENG|CRE|MAN|SHA|unclear (abstained)
    teacher_label: Mapped[str] = mapped_column(String(10))  # ENG|CRE|MAN|SHA|unclear|disagree
    was_uncertain: Mapped[bool] = mapped_column(Boolean, default=False)
    labelled_week: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class TipFeedback(Base):
    __tablename__ = "tip_feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_code: Mapped[str] = mapped_column(String(12), index=True)
    tip_id: Mapped[str] = mapped_column(String(64))
    useful: Mapped[int] = mapped_column(Integer, default=0)
    not_useful: Mapped[int] = mapped_column(Integer, default=0)


class Counter(Base):
    __tablename__ = "counters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_code: Mapped[str] = mapped_column(String(12), index=True)
    name: Mapped[str] = mapped_column(String(32))
    value: Mapped[int] = mapped_column(Integer, default=0)


_sessions: dict[str, sessionmaker] = {}


def db_url() -> str:
    path = os.environ.get("NAVIGATOR_DB")
    if path == ":memory:":
        return "sqlite+pysqlite:///:memory:"
    p = Path(path) if path else VAR_DIR / "navigator.sqlite3"
    p.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite+pysqlite:///{p.as_posix()}"


def session() -> Session:
    url = db_url()
    if url not in _sessions:
        kw = {"poolclass": StaticPool} if url.endswith(":memory:") else {}
        eng = create_engine(url, future=True, connect_args={"check_same_thread": False}, **kw)
        Base.metadata.create_all(eng)
        _sessions[url] = sessionmaker(eng, expire_on_commit=False)
    return _sessions[url]()


def bump_counter(class_code: str, name: str, by: int = 1) -> None:
    with session() as s, s.begin():
        row = s.scalar(select(Counter).where(Counter.class_code == class_code, Counter.name == name))
        if row is None:
            s.add(Counter(class_code=class_code, name=name, value=by))
        else:
            row.value += by


def get_counter(class_code: str, name: str) -> int:
    with session() as s:
        return int(s.scalar(select(func.coalesce(func.sum(Counter.value), 0)).where(
            Counter.class_code == class_code, Counter.name == name)) or 0)


def tip_feedback(class_code: str, tip_id: str, useful: bool) -> dict:
    with session() as s, s.begin():
        row = s.scalar(select(TipFeedback).where(TipFeedback.class_code == class_code, TipFeedback.tip_id == tip_id))
        if row is None:
            row = TipFeedback(class_code=class_code, tip_id=tip_id, useful=0, not_useful=0)
            s.add(row)
        if useful:
            row.useful += 1
        else:
            row.not_useful += 1
        return {"tip_id": tip_id, "useful": row.useful, "not_useful": row.not_useful}


def tip_feedback_counts(class_code: str) -> dict[str, dict]:
    with session() as s:
        rows = s.scalars(select(TipFeedback).where(TipFeedback.class_code == class_code)).all()
        return {r.tip_id: {"useful": r.useful, "not_useful": r.not_useful} for r in rows}
