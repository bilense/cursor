"""
Konfigürasyon ayarları
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    """Uygulama ayarları"""
    
    # Temel ayarlar
    APP_NAME: str = "Industrial AI Camera System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=True, env="DEBUG")
    
    # API ayarları
    API_PREFIX: str = "/api"
    BACKEND_HOST: str = Field(default="0.0.0.0", env="BACKEND_HOST")
    BACKEND_PORT: int = Field(default=8000, env="BACKEND_PORT")
    
    # Veritabanı
    DATABASE_URL: str = Field(
        default="sqlite:///./industrial_camera.db",
        env="DATABASE_URL"
    )
    
    # Redis (bildirimler için)
    REDIS_HOST: str = Field(default="localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(default=6379, env="REDIS_PORT")
    REDIS_DB: int = Field(default=0, env="REDIS_DB")
    
    # GPU ayarları
    USE_GPU: bool = Field(default=True, env="USE_GPU")
    CUDA_DEVICE: int = Field(default=0, env="CUDA_DEVICE")
    
    # Kamera ayarları
    MAX_CAMERAS: int = Field(default=4, env="MAX_CAMERAS")
    DEFAULT_FPS: int = Field(default=30, env="DEFAULT_FPS")
    DEFAULT_RESOLUTION: str = Field(default="1920x1080", env="DEFAULT_RESOLUTION")
    RTSP_TIMEOUT: int = Field(default=10, env="RTSP_TIMEOUT")  # saniye
    
    # Tespit ayarları
    DETECTION_CONFIDENCE: float = Field(default=0.5, env="DETECTION_CONFIDENCE")
    NMS_THRESHOLD: float = Field(default=0.45, env="NMS_THRESHOLD")
    MAX_DETECTIONS: int = Field(default=100, env="MAX_DETECTIONS")
    
    # Model ayarları
    YOLO_MODEL: str = Field(default="yolov8n.pt", env="YOLO_MODEL")
    ANOMALY_MODEL: str = Field(default="autoencoder.pth", env="ANOMALY_MODEL")
    CLASSIFICATION_MODEL: str = Field(default="resnet50.pth", env="CLASSIFICATION_MODEL")
    MODELS_DIR: str = Field(default="models", env="MODELS_DIR")
    
    # Cycle time ayarları (saniye cinsinden)
    MIN_CYCLE_TIME: int = Field(default=1, env="MIN_CYCLE_TIME")
    MAX_CYCLE_TIME: int = Field(default=3600, env="MAX_CYCLE_TIME")
    DEFAULT_CYCLE_TIME: int = Field(default=10, env="DEFAULT_CYCLE_TIME")
    
    # Depolama ayarları
    STORAGE_PATH: str = Field(default="./data/storage", env="STORAGE_PATH")
    MAX_STORAGE_GB: int = Field(default=100, env="MAX_STORAGE_GB")
    RETENTION_DAYS: int = Field(default=30, env="RETENTION_DAYS")
    
    # Bildirim ayarları
    NOTIFICATION_QUEUE_SIZE: int = Field(default=1000, env="NOTIFICATION_QUEUE_SIZE")
    NOTIFICATION_BATCH_SIZE: int = Field(default=10, env="NOTIFICATION_BATCH_SIZE")
    
    # Güvenlik
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        env="SECRET_KEY"
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # CORS ayarları
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="ALLOWED_ORIGINS"
    )
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        
    @property
    def storage_path_obj(self) -> Path:
        """Path objesi olarak storage yolu"""
        path = Path(self.STORAGE_PATH)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def models_path_obj(self) -> Path:
        """Path objesi olarak models yolu"""
        path = Path(self.MODELS_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

# Global settings instance
settings = Settings()