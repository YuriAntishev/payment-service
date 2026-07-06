"""Проверка всех компонентов системы"""

import asyncio
import asyncpg
import httpx
from faststream.rabbit import RabbitBroker, RabbitQueue
from src.core.config import settings
from src.main import broker

async def check_all():
    print("=" * 60)
    print("🔍 ПРОВЕРКА ВСЕХ КОМПОНЕНТОВ")
    print("=" * 60)
    
    results = []
    
    # 1. Проверка PostgreSQL
    print("\n1. Проверка PostgreSQL...")
    try:
        # Используем database_dsn вместо database_url
        conn = await asyncpg.connect(settings.database_dsn)
        result = await conn.fetch("SELECT 1")
        await conn.close()
        print("   ✅ PostgreSQL доступен")
        results.append(("PostgreSQL", True))
    except Exception as e:
        print(f"   ❌ PostgreSQL недоступен: {e}")
        results.append(("PostgreSQL", False))
    
    # 2. Проверка RabbitMQ
    print("\n2. Проверка RabbitMQ...")
    try:
        test_broker = RabbitBroker(settings.rabbitmq_url)
        await test_broker.connect()
        print("   ✅ RabbitMQ доступен")
        results.append(("RabbitMQ", True))
        await test_broker.close()
    except Exception as e:
        print(f"   ❌ RabbitMQ недоступен: {e}")
        results.append(("RabbitMQ", False))
    
    # 3. Проверка API
    print("\n3. Проверка API...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/health")
            if response.status_code == 200:
                print("   ✅ API доступен")
                results.append(("API", True))
            else:
                print(f"   ❌ API вернул статус: {response.status_code}")
                results.append(("API", False))
    except Exception as e:
        print(f"   ❌ API недоступен: {e}")
        results.append(("API", False))
    
    # 4. Проверка Consumer (очереди)
    print("\n4. Проверка Consumer (очереди)...")
    try:
        test_broker = RabbitBroker(settings.rabbitmq_url)
        await test_broker.connect()
        
        # Правильное создание очередей через RabbitQueue
        queue_new = RabbitQueue("payments.new", durable=True)
        queue_dlq = RabbitQueue("payments.dlq", durable=True)
        
        await test_broker.declare_queue(queue_new)
        await test_broker.declare_queue(queue_dlq)
        
        print("   ✅ Очереди созданы")
        results.append(("Consumer", True))
        await test_broker.close()
    except Exception as e:
        print(f"   ❌ Ошибка создания очередей: {e}")
        results.append(("Consumer", False))
    
    # Итог
    print("\n" + "=" * 60)
    print("📊 ИТОГИ:")
    for component, status in results:
        status_text = "✅" if status else "❌"
        print(f"   {status_text} {component}")
    
    all_ok = all(status for _, status in results)
    if all_ok:
        print("\n🎉 ВСЕ КОМПОНЕНТЫ РАБОТАЮТ!")
        print("\n🚀 Запустите Consumer:")
        print("   python run_consumer.py")
    else:
        print("\n⚠️ НЕКОТОРЫЕ КОМПОНЕНТЫ НЕ РАБОТАЮТ!")
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(check_all())