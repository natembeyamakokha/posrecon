from pydantic import BaseModel, Field, field_validator, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
from enum import Enum


class PaymentMethod(str, Enum):
    CASH = "cash"
    MPESA = "mpesa"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"


class BreakSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BreakStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    WAIVED = "waived"


# ── Auth ──────────────────────────────────────────────────────────────────────
class APIKeyCreate(BaseModel):
    name: str
    rate_limit: int = 10000


class APIKeyResponse(BaseModel):
    id: str
    key: str
    key_prefix: str
    name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: str
    password: str


# ── Terminal ──────────────────────────────────────────────────────────────────
class TerminalCreate(BaseModel):
    terminal_ref: str
    name: str
    location: Optional[str] = None
    camera_id: Optional[str] = None
    camera_type: str = "rtsp"


class TerminalOut(BaseModel):
    id: str
    terminal_ref: str
    name: str
    location: Optional[str]
    camera_id: Optional[str]
    is_active: bool
    created_at: datetime
    class Config: from_attributes = True


# ── Cashier ───────────────────────────────────────────────────────────────────
class CashierCreate(BaseModel):
    cashier_ref: str
    full_name: str
    employee_id: Optional[str] = None


class CashierOut(BaseModel):
    id: str
    cashier_ref: str
    full_name: str
    employee_id: Optional[str]
    is_active: bool
    created_at: datetime
    class Config: from_attributes = True


# ── Shift ─────────────────────────────────────────────────────────────────────
class ShiftOpen(BaseModel):
    terminal_ref: str
    cashier_ref: str
    opening_float: Decimal = Decimal("0")


class ShiftClose(BaseModel):
    closing_float: Decimal


class ShiftOut(BaseModel):
    id: str
    shift_ref: str
    status: str
    opened_at: datetime
    closed_at: Optional[datetime]
    opening_float: Decimal
    closing_float: Optional[Decimal]
    match_rate: Optional[float]
    break_count: int
    risk_rating: Optional[str]
    created_at: datetime
    class Config: from_attributes = True


# ── POS Event (webhook intake) ────────────────────────────────────────────────
class SaleItem(BaseModel):
    sku: str
    description: Optional[str] = None
    qty: Decimal
    unit_price: Decimal
    total: Decimal


class POSEvent(BaseModel):
    event_type: str
    terminal_id: str
    cashier_id: str
    shift_id: Optional[str] = None
    timestamp: datetime
    items: List[SaleItem] = []
    receipt_total: Decimal = Decimal("0")
    payment_method: PaymentMethod = PaymentMethod.CASH
    mpesa_ref: Optional[str] = None
    receipt_ref: Optional[str] = None
    currency: str = "KES"
    is_void: bool = False
    void_reason: Optional[str] = None
    approved_by: Optional[str] = None
    idempotency_key: Optional[str] = None


class PaymentEvent(BaseModel):
    payment_method: PaymentMethod
    external_ref: Optional[str] = None
    amount: Decimal
    currency: str = "KES"
    status: str
    terminal_id: str
    timestamp: datetime
    raw_payload: Dict[str, Any] = {}


# ── Break ─────────────────────────────────────────────────────────────────────
class BreakOut(BaseModel):
    id: str
    break_ref: str
    shift_id: str
    break_type: str
    severity: BreakSeverity
    status: BreakStatus
    amount: Optional[Decimal]
    currency: str
    cashier_ref: Optional[str]
    terminal_ref: Optional[str]
    description: Optional[str]
    root_cause: Optional[str]
    recommended_action: Optional[str]
    ml_score: Optional[float]
    assigned_to: Optional[str]
    event_timestamp: Optional[datetime]
    video_clip_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    class Config: from_attributes = True


class BreakUpdate(BaseModel):
    status: Optional[BreakStatus] = None
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None


class BreakComment(BaseModel):
    author: str
    comment: str


# ── Recon ─────────────────────────────────────────────────────────────────────
class ReconResult(BaseModel):
    session_ref: str
    shift_id: str
    status: str
    total_txns: int
    matched_txns: int
    match_rate: float
    break_count: int
    processing_ms: int
    risk_rating: str
    breaks: List[Dict[str, Any]]
    summary: Dict[str, Any]


# ── Video ─────────────────────────────────────────────────────────────────────
class VideoClipOut(BaseModel):
    id: str
    camera_id: str
    clip_start: datetime
    clip_end: datetime
    presigned_url: Optional[str]
    thumbnail_url: Optional[str]
    duration_sec: Optional[int]
    extraction_status: str
    class Config: from_attributes = True
