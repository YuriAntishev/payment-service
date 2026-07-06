"""Consumer для обработки сообщений из RabbitMQ"""

from src.consumer.payment_processor import PaymentProcessor

__all__ = ["PaymentProcessor"]