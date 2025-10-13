"""
Endüstriyel AI Kamera Sistemi - Ana Backend Servisi
"""
import os
import sys
from pathlib import Path
from typing import Optional
import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

# Modül importları
from app.api.routes import camera, detection, roi, notification, system
from app.core.config import settings
from app.core.database import engine, Base
from app.services.camera_manager import CameraManager
from app.services.detection_service import DetectionService
from app.services.notification_service import NotificationService

# Veritabanı tablolarını oluştur
Base.metadata.create_all(bind=engine)

# Global servis instance'ları
camera_manager: Optional[CameraManager] = None
detection_service: Optional[DetectionService] = None
notification_service: Optional[NotificationService] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama yaşam döngüsü yönetimi"""
    global camera_manager, detection_service, notification_service
    
    # Startup
    print("🚀 Endüstriyel AI Kamera Sistemi başlatılıyor...")
    
    # Servisleri başlat
    camera_manager = CameraManager(max_cameras=4)
    detection_service = DetectionService(device='cuda' if settings.USE_GPU else 'cpu')
    notification_service = NotificationService()
    
    # Model yükleme
    await detection_service.load_models()
    
    # Servis başlatma
    await camera_manager.start()
    await notification_service.start()
    
    print("✅ Sistem hazır!")
    
    yield
    
    # Shutdown
    print("🛑 Sistem kapatılıyor...")
    await camera_manager.stop()
    await notification_service.stop()
    print("👋 Sistem kapatıldı.")

# FastAPI uygulaması
app = FastAPI(
    title="Industrial AI Camera System",
    description="Yerel yapay zekalı endüstriyel kamera sistemi",
    version="1.0.0",
    lifespan=lifespan
)

# CORS ayarları
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production'da spesifik origin'ler belirtilmeli
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static dosyalar (upload edilen görüntüler vb.)
static_path = Path("static")
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# API rotalarını ekle
app.include_router(camera.router, prefix="/api/cameras", tags=["Cameras"])
app.include_router(detection.router, prefix="/api/detection", tags=["Detection"])
app.include_router(roi.router, prefix="/api/roi", tags=["ROI"])
app.include_router(notification.router, prefix="/api/notifications", tags=["Notifications"])
app.include_router(system.router, prefix="/api/system", tags=["System"])

@app.get("/")
async def root():
    """Ana endpoint - sistem durumu"""
    return {
        "status": "online",
        "message": "Industrial AI Camera System",
        "version": "1.0.0",
        "gpu_available": settings.USE_GPU,
        "max_cameras": 4
    }

@app.get("/health")
async def health_check():
    """Sağlık kontrolü endpoint'i"""
    return {
        "status": "healthy",
        "services": {
            "camera_manager": camera_manager is not None and camera_manager.is_running,
            "detection_service": detection_service is not None and detection_service.is_ready,
            "notification_service": notification_service is not None and notification_service.is_running
        }
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )