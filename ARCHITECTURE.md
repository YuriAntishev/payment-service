# Архитектура Payment Processing Service

```mermaid
graph TB
    subgraph Client
        API_Client[API Client]
        Webhook[Webhook Receiver]
    end
    
    subgraph Server
        FastAPI[FastAPI Application]
        Consumer[Payment Consumer]
        DB[(PostgreSQL)]
        RabbitMQ[RabbitMQ Broker]
    end
    
    API_Client -->|HTTP Request| FastAPI
    FastAPI -->|Create Payment| DB
    FastAPI -->|Publish Event| RabbitMQ
    RabbitMQ -->|Consume| Consumer
    Consumer -->|Update Status| DB
    Consumer -->|Send Notification| Webhook
    Webhook -->|Webhook Callback| API_Client
    
    subgraph "Queues"
        QueueNew[payments.new]
        QueueDLQ[payments.dlq]
    end
    
    RabbitMQ --> QueueNew
    QueueNew -->|3 retries| QueueDLQ
    QueueDLQ -->|Manual Processing| RabbitMQ
```