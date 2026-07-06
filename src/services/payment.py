from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from datetime import datetime
import uuid
import json

from src.models.payment import Payment, PaymentStatus
from src.models.outbox import Outbox, OutboxStatus
from src.core.config import settings


class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create_payment(
        self,
        idempotency_key: str,
        amount: float,
        currency: str,
        description: str,
        webhook_url: str,
        meta_data: dict = None
    ) -> Payment:
        # Проверка существующего платежа
        existing = await self.get_payment_by_idempotency_key(idempotency_key)
        if existing:
            return existing
        
        # Создание платежа
        payment = Payment(
            id=uuid.uuid4(),
            idempotency_key=idempotency_key,
            amount=amount,
            currency=currency,
            description=description,
            webhook_url=webhook_url,
            meta_data=meta_data or {},
            status=PaymentStatus.PENDING
        )
        
        self.session.add(payment)
        
        # Создание Outbox записи
        outbox_event = Outbox(
            event_type="payment.created",
            aggregate_id=payment.id,
            payload={
                "payment_id": str(payment.id),
                "idempotency_key": idempotency_key,
                "amount": str(amount),
                "currency": currency,
                "description": description,
                "webhook_url": webhook_url,
                "meta_data": meta_data or {}
            },
            status=OutboxStatus.PENDING
        )
        
        self.session.add(outbox_event)
        
        try:
            await self.session.commit()
            await self.session.refresh(payment)
            await self.session.refresh(outbox_event)
            
            # ✅ Публикуем сообщение в RabbitMQ
            await self._publish_payment_message(payment.id, outbox_event.payload)
            
            return payment
        except IntegrityError:
            await self.session.rollback()
            return await self.get_payment_by_idempotency_key(idempotency_key)
    
    async def _publish_payment_message(self, payment_id: uuid.UUID, payload: dict):
        """Публикация сообщения о платеже в RabbitMQ"""
        try:
            # Импортируем брокер здесь
            from src.main import broker
            
            print(f"📨 Publishing payment {payment_id} to RabbitMQ...")
            print(f"   Payload: {payload}")
            
            # Публикуем в очередь
            await broker.publish(payload, queue="payments.new")
            
            print(f"✅ Message published for payment {payment_id}")
            
            # Обновляем статус Outbox
            from sqlalchemy import update
            stmt = (
                update(Outbox)
                .where(Outbox.aggregate_id == payment_id)
                .values(
                    status=OutboxStatus.PROCESSED,
                    processed_at=datetime.utcnow()
                )
            )
            await self.session.execute(stmt)
            await self.session.commit()
            
            print(f"✅ Outbox updated for payment {payment_id}")
            
        except Exception as e:
            print(f"❌ Failed to publish message: {e}")
            # Статус Outbox остается PENDING для повторной попытки
    
    async def get_payment(self, payment_id: uuid.UUID) -> Payment | None:
        result = await self.session.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        return result.scalar_one_or_none()
    
    async def get_payment_by_idempotency_key(self, idempotency_key: str) -> Payment | None:
        result = await self.session.execute(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        return result.scalar_one_or_none()
    
    async def update_payment_status(
        self,
        payment_id: uuid.UUID,
        status: PaymentStatus,
        processed_at: datetime = None
    ) -> Payment | None:
        payment = await self.get_payment(payment_id)
        if not payment:
            return None
        
        payment.status = status
        payment.processed_at = processed_at or datetime.utcnow()
        
        await self.session.commit()
        await self.session.refresh(payment)
        return payment