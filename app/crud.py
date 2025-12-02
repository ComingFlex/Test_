from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from . import models, schemas


# Операторы
def create_operator(db: Session, operator: schemas.OperatorCreate):
    db_operator = models.Operator(**operator.model_dump())
    db.add(db_operator)
    db.commit()
    db.refresh(db_operator)
    return db_operator


def get_operators(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Operator).offset(skip).limit(limit).all()


def get_operator(db: Session, operator_id: int):
    return db.query(models.Operator).filter(models.Operator.id == operator_id).first()


def update_operator_status(db: Session, operator_id: int, is_active: bool):
    db_operator = get_operator(db, operator_id)
    if db_operator:
        db_operator.is_active = is_active
        db.commit()
        db.refresh(db_operator)
    return db_operator


def update_operator_workload_limit(db: Session, operator_id: int, limit: int):
    db_operator = get_operator(db, operator_id)
    if db_operator:
        db_operator.max_concurrent_leads = limit
        db.commit()
        db.refresh(db_operator)
    return db_operator


# Источники
def create_source(db: Session, source: schemas.SourceCreate):
    db_source = models.Source(**source.model_dump())
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    return db_source


def get_source(db: Session, source_id: int):
    return db.query(models.Source).filter(models.Source.id == source_id).first()


def assign_operator_to_source(db: Session, source_id: int, operator_id: int, weight: int):
    # Проверяем, существует ли уже такая связь
    existing = db.query(models.SourceOperator).filter(
        models.SourceOperator.source_id == source_id,
        models.SourceOperator.operator_id == operator_id
    ).first()

    if existing:
        existing.weight = weight
    else:
        assignment = models.SourceOperator(
            source_id=source_id,
            operator_id=operator_id,
            weight=weight
        )
        db.add(assignment)

    db.commit()
    return {"message": "Operator assigned to source"}


# Лиды
def get_lead_by_external_id(db: Session, external_id: str):
    return db.query(models.Lead).filter(models.Lead.external_id == external_id).first()


def create_lead(db: Session, lead: schemas.LeadCreate):
    db_lead = models.Lead(**lead.model_dump())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead


def get_or_create_lead(db: Session, external_id: str, email: Optional[str] = None,
                       phone: Optional[str] = None, full_name: Optional[str] = None):
    lead = get_lead_by_external_id(db, external_id)
    if not lead:
        lead_data = schemas.LeadCreate(
            external_id=external_id,
            email=email,
            phone=phone,
            full_name=full_name
        )
        lead = create_lead(db, lead_data)
    return lead


# Обращения
def create_contact(db: Session, contact: schemas.ContactCreate, lead_id: int, operator_id: Optional[int] = None):
    db_contact = models.Contact(
        lead_id=lead_id,
        source_id=contact.source_id,
        operator_id=operator_id,
        message=contact.message
    )
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


def get_contacts(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Contact).offset(skip).limit(limit).all()


def get_contacts_by_operator(db: Session, operator_id: int):
    return db.query(models.Contact).filter(
        models.Contact.operator_id == operator_id,
        models.Contact.status.in_(["new", "in_progress"])
    ).all()


def get_leads_with_contacts(db: Session, skip: int = 0, limit: int = 100):
    leads = db.query(models.Lead).offset(skip).limit(limit).all()
    return leads


def get_source_operators(db: Session, source_id: int):
    return db.query(models.SourceOperator).filter(
        models.SourceOperator.source_id == source_id
    ).all()