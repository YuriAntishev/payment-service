from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
from datetime import datetime
import uuid

from src.core.database import get_db
from src.models.payment import PaymentStatus
from src.services.payment import PaymentService
from src.core.config import settings

router = APIRouter()


class PaymentCreateRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Сумма платежа")
    currency: str = Field(..., pattern="^(RUB|USD|EUR)$", description="Валюта (RUB, USD, EUR)")
    description: str = Field(..., min_length=1, max_length=500, description="Описание")
    webhook_url: HttpUrl = Field(..., description="URL для вебхук уведомлений")
    meta_data: Optional[dict] = Field(default_factory=dict, description="Дополнительные метаданные")


class PaymentCreateResponse(BaseModel):
    payment_id: uuid.UUID
    status: PaymentStatus
    created_at: datetime


class PaymentResponse(BaseModel):
    id: uuid.UUID
    idempotency_key: str
    amount: float
    currency: str
    description: Optional[str]
    meta_data: Optional[dict]  # Исправлено: meta_data вместо metadata
    webhook_url: str
    status: PaymentStatus
    created_at: datetime
    processed_at: Optional[datetime]


def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return x_api_key


@router.post("/payments", status_code=status.HTTP_202_ACCEPTED, response_model=PaymentCreateResponse)
async def create_payment(
    payment_data: PaymentCreateRequest,
    idempotency_key: str = Header(..., description="Idempotency-Key"),
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    service = PaymentService(db)
    payment = await service.create_payment(
        idempotency_key=idempotency_key,
        amount=payment_data.amount,
        currency=payment_data.currency,
        description=payment_data.description,
        webhook_url=str(payment_data.webhook_url),
        meta_data=payment_data.meta_data
    )
    
    return PaymentCreateResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at
    )


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: uuid.UUID,
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    service = PaymentService(db)
    payment = await service.get_payment(payment_id)
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    # Преобразуем meta_data в словарь, если это None
    meta_data = payment.meta_data if payment.meta_data is not None else {}
    
    return PaymentResponse(
        id=payment.id,
        idempotency_key=payment.idempotency_key,
        amount=float(payment.amount),
        currency=payment.currency,
        description=payment.description,
        meta_data=meta_data,  # Исправлено: meta_data вместо metadata
        webhook_url=payment.webhook_url,
        status=payment.status,
        created_at=payment.created_at,
        processed_at=payment.processed_at
    )