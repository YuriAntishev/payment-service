"""Полный тест всего потока: API -> RabbitMQ -> Consumer -> БД"""

import asyncio
import httpx
import uuid
import json
import asyncpg
from datetime import datetime

from src.core.config import settings
from src.main import broker


async def test_rabbitmq_direct():
    """Тест 1: Прямая публикация в RabbitMQ"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 1: Прямая публикация в RabbitMQ")
    print("=" * 60)
    
    try:
        await broker.connect()
        print("✅ Подключение к RabbitMQ")
        
        test_message = {
            "test": "direct_publish",
            "timestamp": datetime.now().isoformat(),
            "id": str(uuid.uuid4())
        }
        
        await broker.publish(test_message, queue="payments.new")
        print(f"✅ Сообщение опубликовано: {test_message}")
        
        await broker.close()
        print("✅ Тест 1 пройден!")
        return True
    except Exception as e:
        print(f"❌ Тест 1 провален: {e}")
        return False


async def test_api_create_payment():
    """Тест 2: Создание платежа через API"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 2: Создание платежа через API")
    print("=" * 60)
    
    try:
        async with httpx.AsyncClient() as client:
            headers = {
                "X-API-Key": "test-api-key-123",
                "Idempotency-Key": f"test-{uuid.uuid4().hex[:8]}",
                "Content-Type": "application/json"
            }
            
            data = {
                "amount": 100.50,
                "currency": "RUB",
                "description": f"Тест {datetime.now().strftime('%H:%M:%S')}",
                "webhook_url": "https://webhook.site/test",
                "meta_data": {
                    "test": "api_flow",
                    "timestamp": datetime.now().isoformat()
                }
            }
            
            print(f"📨 Отправка запроса...")
            response = await client.post(
                f"http://localhost:8000/api/v1/payments",
                headers=headers,
                json=data
            )
            
            print(f"Статус: {response.status_code}")
            result = response.json()
            print(f"Ответ: {json.dumps(result, indent=2)}")
            
            if response.status_code == 202:
                print(f"✅ Платеж создан! ID: {result.get('payment_id')}")
                return result.get('payment_id')
            else:
                print(f"❌ Ошибка: {result}")
                return None
                
    except Exception as e:
        print(f"❌ Тест 2 провален: {e}")
        return None


async def test_get_payment(payment_id: str):
    """Тест 3: Получение платежа по ID"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 3: Получение платежа")
    print("=" * 60)
    
    try:
        async with httpx.AsyncClient() as client:
            headers = {
                "X-API-Key": "test-api-key-123"
            }
            
            response = await client.get(
                f"http://localhost:8000/api/v1/payments/{payment_id}",
                headers=headers
            )
            
            print(f"Статус: {response.status_code}")
            result = response.json()
            print(f"Ответ: {json.dumps(result, indent=2)}")
            
            if response.status_code == 200:
                print(f"✅ Платеж получен! Статус: {result.get('status')}")
                return result
            else:
                print(f"❌ Ошибка: {result}")
                return None
                
    except Exception as e:
        print(f"❌ Тест 3 провален: {e}")
        return None


async def test_check_rabbitmq_queue():
    """Тест 4: Проверка очереди RabbitMQ"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 4: Проверка очереди RabbitMQ")
    print("=" * 60)
    
    try:
        import subprocess
        result = subprocess.run(
            ["docker", "exec", "payments-rabbitmq", "rabbitmqctl", "list_queues", "name", "messages_ready"],
            capture_output=True,
            text=True
        )
        
        print("📊 Состояние очередей:")
        for line in result.stdout.split('\n'):
            if 'payments' in line:
                print(f"   {line}")
                # Проверяем количество сообщений
                parts = line.split()
                if len(parts) == 2:
                    queue_name = parts[0]
                    messages = parts[1]
                    print(f"   ✅ {queue_name}: {messages} сообщений")
        
        # Проверяем через UI
        print("\n🔗 Проверьте вручную: http://localhost:15672")
        print("   Логин: guest, Пароль: guest")
        print("   Queues -> payments.new")
        
        return True
        
    except Exception as e:
        print(f"❌ Тест 4 провален: {e}")
        return False


async def test_check_postgres():
    """Тест 5: Проверка данных в PostgreSQL"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 5: Проверка PostgreSQL")
    print("=" * 60)
    
    try:
        # Используем database_dsn для asyncpg
        conn = await asyncpg.connect(settings.database_dsn)
        
        # Проверяем платежи
        payments = await conn.fetch(
            "SELECT id, idempotency_key, amount, currency, status, created_at FROM payments ORDER BY created_at DESC LIMIT 5"
        )
        
        print(f"📊 Последние 5 платежей:")
        for p in payments:
            # Исправлено: используем индексы или get
            payment_id = str(p[0])  # или p['id']
            idempotency_key = p[1]  # или p['idempotency_key']
            amount = p[2]  # или p['amount']
            currency = p[3]  # или p['currency']
            status = p[4]  # или p['status']
            print(f"   {payment_id[:8]}... | {idempotency_key} | {amount} {currency} | {status}")
        
        # Проверяем outbox
        outbox = await conn.fetch(
            "SELECT id, event_type, aggregate_id, status, created_at FROM outbox ORDER BY created_at DESC LIMIT 5"
        )
        
        print(f"\n📊 Последние 5 Outbox записей:")
        for o in outbox:
            outbox_id = str(o[0])  # или o['id']
            event_type = o[1]  # или o['event_type']
            status = o[3]  # или o['status']
            print(f"   {outbox_id[:8]}... | {event_type} | {status}")
        
        await conn.close()
        print("✅ PostgreSQL проверен")
        return True
        
    except Exception as e:
        print(f"❌ Тест 5 провален: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_idempotency():
    """Тест 6: Проверка идемпотентности"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 6: Проверка идемпотентности")
    print("=" * 60)
    
    try:
        idempotency_key = f"idempotency-{uuid.uuid4().hex[:8]}"
        
        async with httpx.AsyncClient() as client:
            headers = {
                "X-API-Key": "test-api-key-123",
                "Idempotency-Key": idempotency_key,
                "Content-Type": "application/json"
            }
            
            data = {
                "amount": 999.99,
                "currency": "USD",
                "description": "Тест идемпотентности",
                "webhook_url": "https://webhook.site/test",
                "meta_data": {"test": "idempotency"}
            }
            
            # Первый запрос
            print(f"📨 Первый запрос с ключом: {idempotency_key}")
            response1 = await client.post(
                f"http://localhost:8000/api/v1/payments",
                headers=headers,
                json=data
            )
            result1 = response1.json()
            print(f"   Ответ: {json.dumps(result1, indent=2)}")
            
            # Второй запрос с тем же ключом
            print(f"\n📨 Второй запрос с тем же ключом")
            response2 = await client.post(
                f"http://localhost:8000/api/v1/payments",
                headers=headers,
                json=data
            )
            result2 = response2.json()
            print(f"   Ответ: {json.dumps(result2, indent=2)}")
            
            # Сравнение
            if result1.get('payment_id') == result2.get('payment_id'):
                print(f"✅ Idempotency работает! ID совпадают: {result1.get('payment_id')}")
                return True
            else:
                print(f"❌ Idempotency не работает! ID разные")
                return False
                
    except Exception as e:
        print(f"❌ Тест 6 провален: {e}")
        return False


async def test_consumer_processing():
    """Тест 7: Проверка обработки Consumer"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 7: Проверка обработки Consumer")
    print("=" * 60)
    
    try:
        # Создаем платеж
        async with httpx.AsyncClient() as client:
            headers = {
                "X-API-Key": "test-api-key-123",
                "Idempotency-Key": f"consumer-{uuid.uuid4().hex[:8]}",
                "Content-Type": "application/json"
            }
            
            data = {
                "amount": 150.00,
                "currency": "EUR",
                "description": "Тест Consumer",
                "webhook_url": "https://webhook.site/test-consumer",
                "meta_data": {"test": "consumer_processing"}
            }
            
            print("📨 Создание платежа для Consumer...")
            response = await client.post(
                f"http://localhost:8000/api/v1/payments",
                headers=headers,
                json=data
            )
            
            if response.status_code != 202:
                print(f"❌ Ошибка создания платежа: {response.text}")
                return False
            
            result = response.json()
            payment_id = result.get('payment_id')
            print(f"✅ Платеж создан: {payment_id}")
            
            # Ждем обработки
            print("⏳ Ожидание обработки Consumer (10 секунд)...")
            await asyncio.sleep(10)
            
            # Проверяем статус платежа
            headers = {"X-API-Key": "test-api-key-123"}
            response = await client.get(
                f"http://localhost:8000/api/v1/payments/{payment_id}",
                headers=headers
            )
            
            if response.status_code == 200:
                payment = response.json()
                status = payment.get('status')
                processed_at = payment.get('processed_at')
                
                print(f"📊 Статус платежа: {status}")
                print(f"📊 Время обработки: {processed_at}")
                
                if status in ['succeeded', 'failed']:
                    print(f"✅ Consumer обработал платеж! Статус: {status}")
                    return True
                else:
                    print(f"⚠️ Платеж все еще в статусе {status}. Возможно Consumer не запущен")
                    return False
            else:
                print(f"❌ Не удалось получить платеж")
                return False
                
    except Exception as e:
        print(f"❌ Тест 7 провален: {e}")
        return False


async def test_error_scenarios():
    """Тест 8: Проверка обработки ошибок"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ 8: Проверка обработки ошибок")
    print("=" * 60)
    
    tests = [
        {
            "name": "Неверный API Key",
            "headers": {"X-API-Key": "wrong-key", "Idempotency-Key": "test-001"},
            "expected": 401
        },
        {
            "name": "Неверная валюта",
            "data": {"amount": 100, "currency": "XXX", "webhook_url": "https://test.com"},
            "expected": 422
        },
        {
            "name": "Отрицательная сумма",
            "data": {"amount": -100, "currency": "RUB", "webhook_url": "https://test.com"},
            "expected": 422
        },
        {
            "name": "Пустое описание",
            "data": {"amount": 100, "currency": "RUB", "description": "", "webhook_url": "https://test.com"},
            "expected": 422
        }
    ]
    
    success_count = 0
    
    for test in tests:
        print(f"\n📨 Тест: {test['name']}")
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "X-API-Key": "test-api-key-123",
                    "Idempotency-Key": f"error-{uuid.uuid4().hex[:8]}",
                    "Content-Type": "application/json"
                }
                
                # Обновляем заголовки если есть
                if 'headers' in test:
                    headers.update(test['headers'])
                
                # Подготавливаем данные
                data = {
                    "amount": 100,
                    "currency": "RUB",
                    "description": "Test",
                    "webhook_url": "https://webhook.site/test",
                    "meta_data": {}
                }
                if 'data' in test:
                    data.update(test['data'])
                
                response = await client.post(
                    f"http://localhost:8000/api/v1/payments",
                    headers=headers,
                    json=data
                )
                
                if response.status_code == test['expected']:
                    print(f"   ✅ Ожидаемая ошибка {test['expected']} получена")
                    success_count += 1
                else:
                    print(f"   ❌ Ожидался {test['expected']}, получен {response.status_code}")
                    print(f"   Ответ: {response.text[:200]}")
                    
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
    
    print(f"\n📊 Результат: {success_count}/{len(tests)} тестов пройдено")
    return success_count == len(tests)


async def main():
    """Запуск всех тестов"""
    print("=" * 60)
    print("🚀 ЗАПУСК ВСЕХ ТЕСТОВ")
    print("=" * 60)
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = {}
    
    # Сначала проверяем RabbitMQ
    results['direct_publish'] = await test_rabbitmq_direct()
    
    # Проверяем API
    payment_id = await test_api_create_payment()
    if payment_id:
        results['api_create'] = True
        results['api_get'] = await test_get_payment(payment_id)
    else:
        results['api_create'] = False
        results['api_get'] = False
    
    # Проверяем инфраструктуру
    results['rabbitmq_queue'] = await test_check_rabbitmq_queue()
    results['postgres'] = await test_check_postgres()
    
    # Проверяем идемпотентность
    results['idempotency'] = await test_idempotency()
    
    # Проверяем Consumer
    results['consumer'] = await test_consumer_processing()
    
    # Проверяем ошибки
    results['error_handling'] = await test_error_scenarios()
    
    # Итоги
    print("\n" + "=" * 60)
    print("📊 ИТОГИ ТЕСТИРОВАНИЯ")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, passed_flag in results.items():
        status = "✅" if passed_flag else "❌"
        print(f"   {status} {test_name}")
        if passed_flag:
            passed += 1
    
    print(f"\n📈 Результат: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! СИСТЕМА РАБОТАЕТ КОРРЕКТНО!")
    else:
        print(f"\n⚠️ {total - passed} тестов провалено. Проверьте логи.")
        print("\n💡 Советы:")
        print("   1. Проверьте, запущен ли Consumer: python run_consumer.py")
        print("   2. Проверьте логи API и Consumer")
        print("   3. Проверьте RabbitMQ UI: http://localhost:15672")
        print("   4. Проверьте PostgreSQL: docker exec -it postgres-local psql -U postgres -d postgres")
    
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())