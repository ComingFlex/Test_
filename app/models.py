from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class Lead(Base):
    """
    Модель лида (клиента)
    """
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), index=True, nullable=True)
    phone = Column(String(50), index=True, nullable=True)
    full_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    contacts = relationship("Contact", back_populates="lead", cascade="all, delete-orphan")


class Operator(Base):
    """
    Модель оператора
    """
    __tablename__ = "operators"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    max_concurrent_leads = Column(Integer, default=10)  # Лимит одновременных обращений
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    contacts = relationship("Contact", back_populates="operator")
    source_assignments = relationship("SourceOperator", back_populates="operator")


class Source(Base):
    """
    Модель источника (бота)
    """
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    contacts = relationship("Contact", back_populates="source")
    operator_assignments = relationship("SourceOperator", back_populates="source")


class SourceOperator(Base):
    """
    Связующая таблица для весов операторов по источникам
    """
    __tablename__ = "source_operators"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=False)
    weight = Column(Integer, default=10)  # Вес/компетенция оператора для этого источника

    # Связи
    source = relationship("Source", back_populates="operator_assignments")
    operator = relationship("Operator", back_populates="source_assignments")

    # Уникальный индекс для пары источник-оператор
    __table_args__ = ({"sqlite_autoincrement": True},)


class Contact(Base):
    """
    Модель обращения (контакта)
    """
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("operators.id"), nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String(50), default="new")  # new, in_progress, closed
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связи
    lead = relationship("Lead", back_populates="contacts")
    source = relationship("Source", back_populates="contacts")
    operator = relationship("Operator", back_populates="contacts")