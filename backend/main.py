"""
FastAPI Ana Uygulama
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
from pathlib import Path

from backend.config import HOST, PORT, LOG_LEVEL
from backend.core.camera_manager import CameraManager
from backend.core.ai_processor import AIProcessor
from backend.core.processor import CameraProcessor
from backend.api.routes import router, init_routes

# Logging konfigürasyonu
logging.basicConfig(
    level=LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastAPI uygulaması
app = FastAPI(
    title="Endüstriyel AI Kamera Sistemi",
    description="Edge AI tabanlı nesne tespiti, anomali tespiti ve sınıflandırma sistemi",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
camera_manager = CameraManager()
ai_processor = AIProcessor()
camera_processor = CameraProcessor(camera_manager, ai_processor)

# Route'ları initialize et
init_routes(camera_manager, ai_processor, camera_processor)

# API routes
app.include_router(router, prefix="/api")

# Static files
BASE_DIR = Path(__file__).parent.parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "frontend" / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def root():
    """Ana sayfa"""
    html_file = BASE_DIR / "frontend" / "templates" / "index.html"
    if html_file.exists():
        return html_file.read_text(encoding='utf-8')
    return "<h1>Endüstriyel AI Kamera Sistemi</h1><p>Frontend yükleniyor...</p>"


@app.on_event("startup")
async def startup_event():
    """Uygulama başlangıç"""
    logger.info("=" * 50)
    logger.info("Endüstriyel AI Kamera Sistemi Başlatılıyor...")
    logger.info("=" * 50)
    
    # AI modelini yükle
    logger.info("AI modeli yükleniyor...")
    ai_processor.load_model()
    
    logger.info(f"Sistem hazır - http://{HOST}:{PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Uygulama kapanış"""
    logger.info("Sistem kapatılıyor...")
    camera_processor.cleanup()
    camera_manager.cleanup()
    logger.info("Sistem kapatıldı")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
