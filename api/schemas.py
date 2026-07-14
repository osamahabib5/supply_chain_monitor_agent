"""
Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from uuid import UUID


# ─── Shipment Schemas ───────────────────────────────────────

class ShipmentBase(BaseModel):
    shipment_id: str
    origin_port: str
    destination_port: str
    origin_country: Optional[str] = None
    destination_country: Optional[str] = None
    goods_type: Optional[str] = None
    cargo_weight_kg: Optional[float] = None
    shipping_line: Optional[str] = None
    estimated_departure: Optional[datetime] = None
    estimated_arrival: Optional[datetime] = None
    status: str = "in_transit"


class ShipmentCreate(ShipmentBase):
    pass


class ShipmentResponse(ShipmentBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Risk Assessment Schemas ────────────────────────────────

class RiskAssessmentRequest(BaseModel):
    shipment_id: str = Field(..., description="Shipment ID to assess risk for")
    llm_provider: Optional[str] = Field(None, description="LLM provider: claude, deepseek, gpt4o, groq")


class RiskFactors(BaseModel):
    weather: Optional[float] = None
    geopolitical: Optional[float] = None
    customs: Optional[float] = None
    port_congestion: Optional[float] = None
    supplier: Optional[float] = None


class RiskAssessmentResponse(BaseModel):
    id: UUID
    shipment_id: UUID
    assessment_timestamp: datetime
    risk_level: Optional[str] = None
    risk_score: Optional[float] = None
    risk_factors: Optional[dict] = None
    llm_provider: Optional[str] = None
    llm_response: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Recommendation Schemas ─────────────────────────────────

class AlternativeRoute(BaseModel):
    port: str
    eta: Optional[str] = None
    additional_days: Optional[int] = None
    cost_impact: Optional[float] = None


class RecommendationResponse(BaseModel):
    id: UUID
    risk_assessment_id: Optional[UUID] = None
    shipment_id: Optional[UUID] = None
    recommendation_type: Optional[str] = None
    recommendation_text: Optional[str] = None
    alternative_routes: Optional[list] = None
    estimated_cost_impact: Optional[float] = None
    approved_by_user_id: Optional[UUID] = None
    approval_status: str = "pending"
    approval_timestamp: Optional[datetime] = None
    approval_notes: Optional[str] = None
    executed: bool = False
    execution_timestamp: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RecommendationReviewRequest(BaseModel):
    recommendation_id: str
    action: str = Field(..., description="approve or reject")
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    notes: Optional[str] = None


# ─── Audit Log Schemas ──────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: UUID
    action_type: str
    shipment_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    user_email: Optional[str] = None
    action_details: Optional[dict] = None
    timestamp: datetime
    ip_address: Optional[str] = None
    status: str = "completed"

    model_config = {"from_attributes": True}


# ─── User Schemas ───────────────────────────────────────────

class UserBase(BaseModel):
    email: str
    name: str
    role: Optional[str] = None
    department: Optional[str] = None
    can_approve_recommendations: bool = False


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Agent Assessment Result ────────────────────────────────

class AgentAssessmentResult(BaseModel):
    shipment_id: str
    risk_level: str
    risk_score: float
    risk_factors: dict
    recommendation_type: str
    recommendation_text: str
    alternative_routes: list[dict] = []
    estimated_cost_impact: float = 0.0
    reasoning: str = ""
    llm_provider: str
    awaiting_approval: bool = True


# ─── Health Check ───────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    default_llm_provider: str
