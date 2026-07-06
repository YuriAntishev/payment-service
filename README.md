# Payment Processing Service

Асинхронный микросервис для обработки платежей с использованием FastAPI, PostgreSQL, RabbitMQ и паттерна Outbox.

## 🐳 Запуск через Docker Compose

### 1. Быстрый старт

```bash
# Запуск всех сервисов в фоновом режиме
docker-compose up -d --build

# Проверка статуса контейнеров
docker-compose ps

# Просмотр логов веб-сервиса
docker-compose logs -f api
```

### 2. Проверка работоспособности

```bash
# Health check
curl http://localhost:8000/health

# Ожидаемый ответ: {"status":"healthy"}

# Запуск интеграционных тестов
python test_all_flow.py
# Ожидаемый результат: 8/8 тестов пройдено
```

### 3. Доступ к сервисам

| Сервис | URL / Адрес | Логин / Пароль |
| :--- | :--- | :--- |
| **API** | [http://localhost:8000](http://localhost:8000) | - |
| **Swagger UI (Docs)** | [http://localhost:8000/docs](http://localhost:8000/docs) | - |
| **RabbitMQ Management** | [http://localhost:15672](http://localhost:15672) | `guest` / `guest` |
| **PostgreSQL** | `localhost:5439` | `postgres` / `secret` |

---

## 🚀 Примеры использования API (Интеграция)

### 1. Создание платежа

Запрос на создание новой транзакции. Поддерживает идемпотентность для предотвращения повторных списаний.

```bash
curl -X POST "http://localhost:8000/api/v1/payments" \
  -H "X-API-Key: test-api-key-123" \
  -H "Idempotency-Key: test-001" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 100.50,
    "currency": "RUB",
    "description": "Тестовый платеж",
    "webhook_url": "https://webhook.site/test",
    "meta_data": {"order_id": "12345"}
  }'
```

**Ожидаемый ответ (`202 Accepted`):**

```json
{
  "payment_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "created_at": "2026-07-06T17:00:00.000000"
}
```

### 2. Получение информации о платеже

Проверка текущего статуса и деталей платежа по его уникальному идентификатору.

```bash
# Замените {payment_id} на реальный UUID из ответа выше
curl -X GET "http://localhost:8000/api/v1/payments/550e8400-e29b-41d4-a716-446655440000" \
  -H "X-API-Key: test-api-key-123"
```

---

## 🔧 Локальный запуск (без Docker)

### 1. Подготовка окружения и установка зависимостей

```bash
# Создание виртуального окружения
python -m venv venv

# Активация для Windows
venv\Scripts\activate

# Активация для Linux / macOS
source venv/bin/activate

# Обновление pip и установка пакетов
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корневом каталоге проекта:

```env
DB_HOST=localhost
DB_PORT=5439
DB_USER=postgres
DB_PASSWORD=secret
DB_NAME=postgres
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest
API_KEY=test-api-key-123
```

### 3. Запуск инфраструктуры (БД и Очередь)

```bash
# Запуск изолированного PostgreSQL
docker run -d \
  --name postgres-local \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=secret \
  -e POSTGRES_DB=postgres \
  -p 5439:5432 \
  postgres:15-alpine

# Запуск RabbitMQ с веб-интерфейсом
docker run -d \
  --name rabbitmq-local \
  -e RABBITMQ_DEFAULT_USER=guest \
  -e RABBITMQ_DEFAULT_PASS=guest \
  -p 5672:5672 \
  -p 15672:15672 \
  rabbitmq:3-management-alpine
```

### 4. Применение миграций базы данных

```bash
alembic upgrade head
```

### 5. Запуск компонентов приложения

Для корректной работы асинхронной обработки и паттерна Outbox необходимо запустить веб-сервер в терминале:

**Терминал: Веб-сервер API**
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```
*Интерфейс Swagger будет доступен по адресу: http://localhost:8000/docs*
