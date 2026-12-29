from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=True)
    email = Column(String(255), nullable=True)
    risk_tier = Column(String(32), default="Low", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    accounts = relationship("Account", back_populates="customer")
    transactions = relationship("Transaction", back_populates="customer")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    account_number = Column(String(64), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    account_type = Column(String(50), default="Checking", nullable=False)
    balance = Column(Float, default=0.0, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="accounts")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    transaction_id = Column(String(64), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    amount = Column(Float, nullable=False, index=True)
    transaction_type = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    sender_account = Column(String(64), nullable=False)
    receiver_account = Column(String(64), nullable=False)
    location = Column(String(120), nullable=False, index=True)
    merchant_category = Column(String(100), nullable=False, index=True)
    payment_method = Column(String(50), nullable=False)
    device_info = Column(String(255), nullable=True)
    status = Column(String(50), default="Completed", nullable=False)

    # Latest ML prediction summary fields for fast querying/filtering
    fraud_probability = Column(Float, nullable=True)
    risk_score = Column(Integer, nullable=True, index=True)
    risk_classification = Column(String(20), nullable=True, index=True)  # Low, Medium, High
    is_confirmed_fraud = Column(Integer, default=0, nullable=False)  # 0=unconfirmed/legit, 1=confirmed fraud

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="transactions")
    predictions = relationship("FraudPrediction", back_populates="transaction", cascade="all, delete-orphan")
    investigation = relationship("Investigation", back_populates="transaction", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_transactions_ts_risk", "timestamp", "risk_classification"),
    )
