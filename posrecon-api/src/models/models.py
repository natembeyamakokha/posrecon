import uuid
import enum
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Column, String, DateTime, Numeric, Boolean, Integer,
    Text, ForeignKey, Enum as SAEnum, Index, BigInteger
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from src.database import Base


def gen_uuid(): return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    INVESTIGATOR = "investigator"
    VIEWER = "viewer"


class BreakType(str, enum.Enum):
    CASH_DRAWER_NO_SALE = "cash_drawer_no_sale"
    MPESA_SUCCESS_POS_FAILURE = "mpesa_success_pos_failure"
    ITEM_VOID_AFTER_PAYMENT = "item_void_after_payment"
    PRICE_OVERRIDE_NO_APPROVAL = "price_override_no_approval"
    RECEIPT_TOTAL_MISMATCH = "receipt_total_mismatch"
    SHIFT_CASH_SHORTAGE = "shift_cash_shortage"
    SHIFT_CASH_EXCESS = "shift_cash_excess"
    GL_POSTING_GAP = "gl_posting_gap"
    TXN_OUTSIDE_SHIFT = "txn_outside_shift"
    TENDER_AMOUNT_MISMATCH = "tender_amount_mismatch"
    DUPLICATE_TRANSACTION = "duplicate_transaction"
    ML_ANOMALY = "ml_anomaly"


class BreakSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BreakStatus(str, enum.Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    WAIVED = "waived"


class ShiftStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"
    RECONCILED = "reconciled"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    MPESA = "mpesa"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"


# ── API Keys ──────────────────────────────────────────────────────────────────
class APIKey(Base):
    __tablename__ = "api_keys"
    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    key_hash     = Column(String(128), unique=True, nullable=False, index=True)
    key_prefix   = Column(String(16), nullable=False)
    name         = Column(String(100), nullable=False)
    is_active    = Column(Boolean, default=True)
    rate_limit   = Column(Integer, default=10000)
    created_at   = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)


# ── Users ─────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"
    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    email        = Column(String(200), unique=True, nullable=False, index=True)
    full_name    = Column(String(200), nullable=False)
    hashed_pw    = Column(String(200), nullable=False)
    role         = Column(SAEnum(UserRole), default=UserRole.INVESTIGATOR)
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, default=datetime.utcnow)


# ── Terminals ─────────────────────────────────────────────────────────────────
class Terminal(Base):
    __tablename__ = "terminals"
    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    terminal_ref = Column(String(50), unique=True, nullable=False, index=True)
    name         = Column(String(100), nullable=False)
    location     = Column(String(200), nullable=True)
    camera_id    = Column(String(100), nullable=True)
    camera_type  = Column(String(50), default="rtsp")
    is_active    = Column(Boolean, default=True)
    config       = Column(JSONB, default=dict)
    created_at   = Column(DateTime, default=datetime.utcnow)

    shifts       = relationship("Shift", back_populates="terminal", lazy="dynamic")


# ── Cashiers ──────────────────────────────────────────────────────────────────
class Cashier(Base):
    __tablename__ = "cashiers"
    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    cashier_ref  = Column(String(50), unique=True, nullable=False, index=True)
    full_name    = Column(String(200), nullable=False)
    employee_id  = Column(String(50), nullable=True)
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, default=datetime.utcnow)

    shifts       = relationship("Shift", back_populates="cashier", lazy="dynamic")


# ── Shifts ────────────────────────────────────────────────────────────────────
class Shift(Base):
    __tablename__ = "shifts"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    shift_ref       = Column(String(80), unique=True, nullable=False, index=True)
    terminal_id     = Column(UUID(as_uuid=False), ForeignKey("terminals.id"), nullable=False)
    cashier_id      = Column(UUID(as_uuid=False), ForeignKey("cashiers.id"), nullable=False)
    status          = Column(SAEnum(ShiftStatus), default=ShiftStatus.OPEN)
    opened_at       = Column(DateTime, nullable=False)
    closed_at       = Column(DateTime, nullable=True)
    opening_float   = Column(Numeric(18, 2), default=0)
    closing_float   = Column(Numeric(18, 2), nullable=True)
    expected_cash   = Column(Numeric(18, 2), nullable=True)
    match_rate      = Column(Numeric(5, 2), nullable=True)
    break_count     = Column(Integer, default=0)
    risk_rating     = Column(String(20), nullable=True)
    shift_meta      = Column(JSONB, default=dict)
    created_at      = Column(DateTime, default=datetime.utcnow)

    terminal        = relationship("Terminal", back_populates="shifts")
    cashier         = relationship("Cashier", back_populates="shifts")
    transactions    = relationship("Transaction", back_populates="shift", lazy="dynamic")
    breaks          = relationship("Break", back_populates="shift", lazy="dynamic")


# ── Transactions (TimescaleDB hypertable) ─────────────────────────────────────
class Transaction(Base):
    __tablename__ = "transactions"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    shift_id        = Column(UUID(as_uuid=False), ForeignKey("shifts.id"), nullable=False)
    terminal_ref    = Column(String(50), nullable=False)
    cashier_ref     = Column(String(50), nullable=False)
    event_type      = Column(String(50), nullable=False)
    receipt_ref     = Column(String(200), nullable=True, index=True)
    items           = Column(JSONB, default=list)
    receipt_total   = Column(Numeric(18, 2), nullable=False)
    payment_method  = Column(SAEnum(PaymentMethod), nullable=False)
    mpesa_ref       = Column(String(100), nullable=True)
    currency        = Column(String(3), default="KES")
    timestamp       = Column(DateTime, nullable=False, index=True)
    is_void         = Column(Boolean, default=False)
    void_reason     = Column(Text, nullable=True)
    approved_by     = Column(String(100), nullable=True)
    idempotency_key = Column(String(200), unique=True, nullable=True)
    raw_payload     = Column(JSONB, default=dict)
    created_at      = Column(DateTime, default=datetime.utcnow)

    shift           = relationship("Shift", back_populates="transactions")

    __table_args__ = (
        Index("ix_transactions_shift_ts", "shift_id", "timestamp"),
        Index("ix_transactions_cashier_ts", "cashier_ref", "timestamp"),
    )


# ── Payment Events (TimescaleDB hypertable) ───────────────────────────────────
class PaymentEvent(Base):
    __tablename__ = "payment_events"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    transaction_id  = Column(UUID(as_uuid=False), ForeignKey("transactions.id"), nullable=True)
    payment_method  = Column(SAEnum(PaymentMethod), nullable=False)
    external_ref    = Column(String(200), nullable=True, index=True)
    amount          = Column(Numeric(18, 2), nullable=False)
    currency        = Column(String(3), default="KES")
    status          = Column(String(50), nullable=False)
    terminal_ref    = Column(String(50), nullable=False)
    timestamp       = Column(DateTime, nullable=False, index=True)
    raw_payload     = Column(JSONB, default=dict)
    created_at      = Column(DateTime, default=datetime.utcnow)


# ── Video Clips ───────────────────────────────────────────────────────────────
class VideoClip(Base):
    __tablename__ = "video_clips"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    camera_id       = Column(String(100), nullable=False)
    clip_start      = Column(DateTime, nullable=False)
    clip_end        = Column(DateTime, nullable=False)
    minio_path      = Column(String(500), nullable=True)
    thumbnail_path  = Column(String(500), nullable=True)
    sha256_hash     = Column(String(64), nullable=True)
    duration_sec    = Column(Integer, nullable=True)
    extraction_status = Column(String(50), default="pending")
    created_at      = Column(DateTime, default=datetime.utcnow)


# ── Recon Sessions ────────────────────────────────────────────────────────────
class ReconSession(Base):
    __tablename__ = "recon_sessions"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    shift_id        = Column(UUID(as_uuid=False), ForeignKey("shifts.id"), nullable=False)
    session_ref     = Column(String(80), unique=True, nullable=False)
    status          = Column(String(50), default="running")
    total_txns      = Column(Integer, default=0)
    matched_txns    = Column(Integer, default=0)
    match_rate      = Column(Numeric(5, 2), default=0)
    break_count     = Column(Integer, default=0)
    processing_ms   = Column(Integer, nullable=True)
    summary         = Column(JSONB, default=dict)
    started_at      = Column(DateTime, default=datetime.utcnow)
    completed_at    = Column(DateTime, nullable=True)


# ── Breaks ────────────────────────────────────────────────────────────────────
class Break(Base):
    __tablename__ = "breaks"
    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    break_ref       = Column(String(80), unique=True, nullable=False, index=True)
    shift_id        = Column(UUID(as_uuid=False), ForeignKey("shifts.id"), nullable=False)
    video_clip_id   = Column(UUID(as_uuid=False), ForeignKey("video_clips.id"), nullable=True)
    break_type      = Column(SAEnum(BreakType), nullable=False)
    severity        = Column(SAEnum(BreakSeverity), default=BreakSeverity.MEDIUM)
    status          = Column(SAEnum(BreakStatus), default=BreakStatus.OPEN)
    amount          = Column(Numeric(18, 2), nullable=True)
    currency        = Column(String(3), default="KES")
    cashier_ref     = Column(String(50), nullable=True)
    terminal_ref    = Column(String(50), nullable=True)
    transaction_ref = Column(String(200), nullable=True)
    description     = Column(Text, nullable=True)
    root_cause      = Column(Text, nullable=True)
    recommended_action = Column(Text, nullable=True)
    ml_score        = Column(Numeric(5, 4), nullable=True)
    assigned_to     = Column(String(200), nullable=True)
    resolution_notes = Column(Text, nullable=True)
    escalated_at    = Column(DateTime, nullable=True)
    resolved_at     = Column(DateTime, nullable=True)
    event_timestamp = Column(DateTime, nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    shift           = relationship("Shift", back_populates="breaks")
    video_clip      = relationship("VideoClip")
    comments        = relationship("BreakComment", back_populates="break_item", lazy="dynamic")

    __table_args__ = (
        Index("ix_breaks_shift", "shift_id"),
        Index("ix_breaks_status", "status"),
        Index("ix_breaks_severity", "severity"),
    )


# ── Break Comments ────────────────────────────────────────────────────────────
class BreakComment(Base):
    __tablename__ = "break_comments"
    id         = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    break_id   = Column(UUID(as_uuid=False), ForeignKey("breaks.id"), nullable=False)
    author     = Column(String(200), nullable=False)
    comment    = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    break_item = relationship("Break", back_populates="comments")


# ── Audit Log (TimescaleDB hypertable) ────────────────────────────────────────
class AuditLog(Base):
    __tablename__ = "audit_log"
    id         = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    action     = Column(String(100), nullable=False)
    entity     = Column(String(100), nullable=False)
    entity_id  = Column(String(100), nullable=True)
    actor      = Column(String(200), nullable=False)
    details    = Column(JSONB, default=dict)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)