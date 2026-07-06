from contextlib import asynccontextmanager
from fastapi import FastAPI
from faststream.rabbit import RabbitBroker, RabbitQueue
from src.api.routes import router
from src.core.config import settings
from src.consumer.payment_processor import PaymentProcessor

broker = RabbitBroker(settings.rabbitmq_url)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Подключение к RabbitMQ
    await broker.connect()
    
    # Создание очередей с параметрами
    queue_new = RabbitQueue("payments.new", durable=True)
    queue_dlq = RabbitQueue("payments.dlq", durable=True)
    
    # Объявляем очереди
    await broker.declare_queue(queue_new)
    await broker.declare_queue(queue_dlq)
    
    # Инициализация обработчика
    payment_processor = PaymentProcessor(broker)
    
    # ✅ ИСПРАВЛЕНО: передаём объект очереди через queue=
    @broker.subscriber(queue=queue_new)
    async def handle_payment_message(message):
        print(f"📨 Received message: {message}")
        try:
            payment_id = message.get("payment_id")
            webhook_url = message.get("webhook_url")
            
            if not payment_id or not webhook_url:
                raise ValueError("Invalid message format")
            
            await payment_processor.process_payment(payment_id, webhook_url)
            
        except Exception as e:
            print(f"❌ Error processing payment: {e}")
    
    # Запуск брокера
    await broker.start()
    print("✅ Consumer started successfully!")
    
    yield
    
    await broker.close()

app = FastAPI(
    title="Payment Processing Service",
    description="Async payment processing microservice",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}