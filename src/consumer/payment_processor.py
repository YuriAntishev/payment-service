import asyncio
import random
import httpx
from datetime import datetime
from typing import Optional
import uuid

from src.models.payment import PaymentStatus
from src.services.payment import PaymentService
from src.core.database import AsyncSessionLocal


class PaymentProcessor:
    def __init__(self, broker):
        self.broker = broker
        self.max_retries = 3
        self.retry_delays = [1, 5, 15]
        self.success_rate = 0.9
        self.min_delay = 2
        self.max_delay = 5
    
    async def process_payment(self, payment_id: str, webhook_url: str):
        """Обработка платежа с retry логикой"""
        print(f"🔄 Processing payment: {payment_id}")
        
        retry_count = 0
        last_error: Optional[str] = None
        
        while retry_count < self.max_retries:
            try:
                print(f"   Attempt {retry_count + 1}/{self.max_retries}")
                
                # 1. Эмуляция обработки (2-5 сек)
                delay = random.uniform(self.min_delay, self.max_delay)
                await asyncio.sleep(delay)
                print(f"   ⏳ Processing completed in {delay:.2f}s")
                
                # 2. Имитация результата (90% успех)
                success = random.random() < self.success_rate
                status = PaymentStatus.SUCCEEDED if success else PaymentStatus.FAILED
                print(f"   📊 Result: {'SUCCESS' if success else 'FAILURE'}")
                
                # 3. Обновление статуса в БД
                await self.update_payment_status(payment_id, status)
                print(f"   ✅ Payment {payment_id} status updated to: {status}")
                
                # 4. Отправка webhook
                await self.send_webhook(payment_id, webhook_url, status)
                print(f"   ✅ Webhook sent for {payment_id}")
                
                return  # Успех - выходим из цикла
                
            except Exception as e:
                last_error = str(e)
                retry_count += 1
                print(f"   ❌ Error: {e}")
                
                if retry_count < self.max_retries:
                    wait_time = self.retry_delays[retry_count - 1]
                    print(f"   ⏳ Retry in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    # Все попытки исчерпаны - отправляем в DLQ
                    print(f"   💀 All retries failed, sending to DLQ")
                    await self.send_to_dlq(payment_id, webhook_url, last_error)
                    raise
    
    async def update_payment_status(self, payment_id: str, status: PaymentStatus):
        """Обновление статуса платежа в БД"""
        async with AsyncSessionLocal() as session:
            service = PaymentService(session)
            payment_id_uuid = uuid.UUID(payment_id)
            await service.update_payment_status(
                payment_id=payment_id_uuid,
                status=status,
                processed_at=datetime.utcnow()
            )
    
    async def send_webhook(self, payment_id: str, webhook_url: str, status: PaymentStatus):
        """Отправка webhook уведомления"""
        webhook_data = {
            "payment_id": payment_id,
            "status": status.value,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        print(f"   📨 Sending webhook to {webhook_url}")
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(webhook_url, json=webhook_data)
                response.raise_for_status()
                print(f"   ✅ Webhook response: {response.status_code}")
            except httpx.TimeoutException:
                raise Exception(f"Webhook timeout after 10s")
            except Exception as e:
                raise Exception(f"Webhook error: {str(e)}")
    
    async def send_to_dlq(self, payment_id: str, webhook_url: str, error: str):
        """Отправка в Dead Letter Queue"""
        dlq_data = {
            "payment_id": payment_id,
            "webhook_url": webhook_url,
            "error": error,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            await self.broker.publish(dlq_data, queue="payments.dlq")
            print(f"   📨 Sent to DLQ: {payment_id}")
        except Exception as e:
            print(f"   ❌ Failed to send to DLQ: {e}")