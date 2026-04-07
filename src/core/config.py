from dataclasses import dataclass
from typing import Optional
import os


@dataclass
class DatabaseConfig:
    host: str = "localhost"
    port: int = 5432
    username: str = "postgres"
    password: str = ""
    database: str = "myapp"
    
    @classmethod
    def from_env(cls) -> 'DatabaseConfig':
        return cls(
            host=os.getenv('DB_HOST', cls.host),
            port=int(os.getenv('DB_PORT', str(cls.port))),
            username=os.getenv('DB_USERNAME', cls.username),
            password=os.getenv('DB_PASSWORD', cls.password),
            database=os.getenv('DB_DATABASE', cls.database)
        )


@dataclass
class RedisConfig:
    host: str = "localhost"
    port: int = 6379
    password: Optional[str] = None
    db: int = 0
    
    @classmethod
    def from_env(cls) -> 'RedisConfig':
        return cls(
            host=os.getenv('REDIS_HOST', cls.host),
            port=int(os.getenv('REDIS_PORT', str(cls.port))),
            password=os.getenv('REDIS_PASSWORD'),
            db=int(os.getenv('REDIS_DB', str(cls.db)))
        )


@dataclass
class AppConfig:
    debug: bool = False
    secret_key: str = "dev-secret-key"
    log_level: str = "INFO"
    database: DatabaseConfig = None
    redis: RedisConfig = None
    
    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig.from_env()
        if self.redis is None:
            self.redis = RedisConfig.from_env()
    
    @classmethod
    def from_env(cls) -> 'AppConfig':
        return cls(
            debug=os.getenv('DEBUG', 'false').lower() == 'true',
            secret_key=os.getenv('SECRET_KEY', cls.secret_key),
            log_level=os.getenv('LOG_LEVEL', cls.log_level),
            database=DatabaseConfig.from_env(),
            redis=RedisConfig.from_env()
        )


config = AppConfig.from_env()
