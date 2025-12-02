import random
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from . import models, schemas, crud


def get_operator_workload(db: Session, operator_id: int) -> int:
    """
    Получение текущей нагрузки оператора (количество активных обращений)
    """
    return len(crud.get_contacts_by_operator(db, operator_id))


def get_available_operators_for_source(db: Session, source_id: int) -> List[models.SourceOperator]:
    """
    Получение доступных операторов для источника с учетом их нагрузки
    """
    source_operators = crud.get_source_operators(db, source_id)

    available_operators = []
    for so in source_operators:
        operator = so.operator
        # Проверяем активность оператора
        if not operator.is_active:
            continue

        # Проверяем нагрузку
        current_workload = get_operator_workload(db, operator.id)
        if current_workload >= operator.max_concurrent_leads:
            continue

        available_operators.append(so)

    return available_operators


def select_operator_by_weight(available_operators: List[models.SourceOperator]) -> Optional[models.Operator]:
    """
    Выбор оператора на основе весов (вероятностный метод)
    """
    if not available_operators:
        return None

    # Создаем список весов
    weights = [so.weight for so in available_operators]

    # Выбираем оператора с вероятностью, пропорциональной весу
    total_weight = sum(weights)
    if total_weight == 0:
        return None

    # Генерируем случайное число
    rand = random.uniform(0, total_weight)

    # Выбираем оператора на основе весов
    cumulative = 0
    for so in available_operators:
        cumulative += so.weight
        if rand <= cumulative:
            return so.operator

    # На всякий случай возвращаем первого
    return available_operators[0].operator


def process_contact(db: Session, contact_data: schemas.ContactCreate) -> models.Contact:
    """
    Основная функция обработки нового обращения
    """
    # 1. Находим или создаем лида
    lead = crud.get_or_create_lead(
        db=db,
        external_id=contact_data.external_id,
        email=contact_data.email,
        phone=contact_data.phone,
        full_name=contact_data.full_name
    )

    # 2. Получаем доступных операторов для источника
    available_source_operators = get_available_operators_for_source(db, contact_data.source_id)

    # 3. Выбираем оператора
    selected_operator = None
    if available_source_operators:
        selected_operator = select_operator_by_weight(available_source_operators)

    # 4. Создаем обращение
    contact = crud.create_contact(
        db=db,
        contact=contact_data,
        lead_id=lead.id,
        operator_id=selected_operator.id if selected_operator else None
    )

    # Загружаем связанные данные для ответа
    db.refresh(contact)
    return contact


def get_distribution_statistics(db: Session):
    """
    Получение статистики распределения обращений
    """
    stats = db.query(
        models.Source.id.label("source_id"),
        models.Source.name.label("source_name"),
        models.Operator.id.label("operator_id"),
        models.Operator.name.label("operator_name"),
        func.count(models.Contact.id).label("contact_count")
    ).join(
        models.Contact, models.Contact.source_id == models.Source.id
    ).outerjoin(
        models.Operator, models.Contact.operator_id == models.Operator.id
    ).group_by(
        models.Source.id, models.Operator.id
    ).all()

    # Рассчитываем проценты
    total_contacts = db.query(func.count(models.Contact.id)).scalar() or 1

    result = []
    for stat in stats:
        percentage = (stat.contact_count / total_contacts) * 100
        result.append({
            "source_id": stat.source_id,
            "source_name": stat.source_name,
            "operator_id": stat.operator_id,
            "operator_name": stat.operator_name,
            "contact_count": stat.contact_count,
            "percentage": round(percentage, 2)
        })

    return result