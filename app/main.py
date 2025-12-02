from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from . import models, schemas, crud, services
from .database import SessionLocal, engine, Base

# Создание таблиц
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Lead Distribution CRM", version="1.0.0")

# Dependency для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/operators/", response_model=schemas.Operator)
def create_operator(operator: schemas.OperatorCreate, db: Session = Depends(get_db)):
    """
    Создание нового оператора
    """
    return crud.create_operator(db=db, operator=operator)


@app.get("/operators/", response_model=List[schemas.Operator])
def read_operators(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Получение списка операторов
    """
    operators = crud.get_operators(db, skip=skip, limit=limit)
    return operators


@app.put("/operators/{operator_id}/status")
def update_operator_status(
    operator_id: int,
    status: schemas.OperatorStatusUpdate,
    db: Session = Depends(get_db)
):
    """
    Обновление статуса оператора (активен/не активен)
    """
    return crud.update_operator_status(db, operator_id, status.is_active)


@app.put("/operators/{operator_id}/workload-limit")
def update_operator_workload_limit(
    operator_id: int,
    limit: schemas.OperatorWorkloadLimitUpdate,
    db: Session = Depends(get_db)
):
    """
    Обновление лимита нагрузки оператора
    """
    return crud.update_operator_workload_limit(db, operator_id, limit.max_concurrent_leads)


@app.post("/sources/", response_model=schemas.Source)
def create_source(source: schemas.SourceCreate, db: Session = Depends(get_db)):
    """
    Создание нового источника (бота)
    """
    return crud.create_source(db=db, source=source)


@app.post("/sources/{source_id}/operators/")
def assign_operator_to_source(
    source_id: int,
    assignment: schemas.SourceOperatorAssignment,
    db: Session = Depends(get_db)
):
    """
    Назначение оператора на источник с указанием веса
    """
    return crud.assign_operator_to_source(
        db=db,
        source_id=source_id,
        operator_id=assignment.operator_id,
        weight=assignment.weight
    )


@app.post("/leads/contact/", response_model=schemas.Contact)
def create_contact(contact_data: schemas.ContactCreate, db: Session = Depends(get_db)):
    """
    Создание нового обращения (контакта)
    Основной эндпоинт для распределения лидов
    """
    try:
        contact = services.process_contact(db, contact_data)
        return contact
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/leads/", response_model=List[schemas.LeadWithContacts])
def read_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Получение списка лидов с их обращениями
    """
    leads = crud.get_leads_with_contacts(db, skip=skip, limit=limit)
    return leads


@app.get("/stats/distribution/")
def get_distribution_stats(db: Session = Depends(get_db)):
    """
    Получение статистики распределения обращений
    """
    return services.get_distribution_statistics(db)


@app.get("/contacts/", response_model=List[schemas.Contact])
def read_contacts(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Получение списка обращений
    """
    contacts = crud.get_contacts(db, skip=skip, limit=limit)
    return contacts


@app.get("/health/")
def health_check():
    """
    Проверка работоспособности сервиса
    """
    return {"status": "healthy"}