from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Database
    db_host: str = Field(default="localhost", env="DB_HOST")
    db_port: int = Field(default=5439, env="DB_PORT")
    db_user: str = Field(default="postgres", env="DB_USER")
    db_password: str = Field(default="secret", env="DB_PASSWORD")
    db_name: str = Field(default="postgres", env="DB_NAME")
    
    @property
    def database_url(self) -> str:
        # Для SQLAlchemy (с asyncpg)
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
    
    @property
    def database_dsn(self) -> str:
        # Для asyncpg (без +asyncpg)
        return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
    
    # RabbitMQ
    rabbitmq_host: str = Field(default="localhost", env="RABBITMQ_HOST")
    rabbitmq_port: int = Field(default=5672, env="RABBITMQ_PORT")
    rabbitmq_user: str = Field(default="guest", env="RABBITMQ_USER")
    rabbitmq_password: str = Field(default="guest", env="RABBITMQ_PASSWORD")
    
    @property
    def rabbitmq_url(self) -> str:
        return f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}@{self.rabbitmq_host}:{self.rabbitmq_port}/"
    
    # API
    api_key: str = Field(default="test-api-key-123", env="API_KEY")
    
    # Processing
    processing_min_delay: int = 2
    processing_max_delay: int = 5
    success_rate: float = 0.9
    
    class Config:
        env_file = ".env"


settings = Settings()