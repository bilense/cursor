"""
Sistem konfigürasyonu
"""
import os
from pathlib import Path

# Temel dizinler
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
LOGS_DIR = DATA_DIR / "logs"
AI_MODELS_DIR = BASE_DIR / "ai_models"

# Dizinleri oluştur
for dir_path in [SCREENSHOTS_DIR, LOGS_DIR, AI_MODELS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Kamera ayarları
MAX_CAMERAS = 4
DEFAULT_CYCLE_TIME = 5  # saniye

# AI Model ayarları
DEVICE = "cuda"  # NVIDIA 1650Ti için
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45

# YOLO model yolu
YOLO_MODEL_PATH = AI_MODELS_DIR / "yolov8n.pt"

# API ayarları
HOST = "0.0.0.0"
PORT = 8000

# Loglama
LOG_LEVEL = "INFO"
