from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List


class OperatorBase(BaseModel):
    name: str
    is_active: bool = True
    max_concurrent_leads: int = 10


class OperatorCreate(OperatorBase):
    pass


class Operator(OperatorBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class OperatorStatusUpdate(BaseModel):
    is_active: bool


class OperatorWorkloadLimitUpdate(BaseModel):
    max_concurrent_leads: int


class SourceBase(BaseModel):
    name: str
    description: Optional[str] = None


class SourceCreate(SourceBase):
    pass


class Source(SourceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class SourceOperatorAssignment(BaseModel):
    operator_id: int
    weight: int = 10


class LeadBase(BaseModel):
    external_id: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None


class LeadCreate(LeadBase):
    pass


class Lead(LeadBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ContactBase(BaseModel):
    source_id: int
    message: Optional[str] = None
    external_id: str  # Для идентификации лида


class ContactCreate(ContactBase):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None


class Contact(ContactBase):
    id: int
    lead_id: int
    operator_id: Optional[int]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ContactWithDetails(Contact):
    lead: Lead
    source: Source
    operator: Optional[Operator] = None


class LeadWithContacts(Lead):
    contacts: List[Contact]


class DistributionStats(BaseModel):
    source_id: int
    source_name: str
    operator_id: Optional[int]
    operator_name: Optional[str]
    contact_count: int
    percentage: float