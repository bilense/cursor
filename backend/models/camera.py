"""
Kamera veri modelleri
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Tuple
from enum import Enum


class AITaskType(str, Enum):
    """AI görev tipleri"""
    OBJECT_DETECTION = "object_detection"
    ANOMALY_DETECTION = "anomaly_detection"
    CLASSIFICATION = "classification"


class ROI(BaseModel):
    """Region of Interest (İlgi Bölgesi)"""
    x: int = Field(ge=0, description="X koordinatı")
    y: int = Field(ge=0, description="Y koordinatı")
    width: int = Field(gt=0, description="Genişlik")
    height: int = Field(gt=0, description="Yükseklik")


class CameraConfig(BaseModel):
    """Kamera konfigürasyonu"""
    id: int = Field(ge=0, lt=4, description="Kamera ID (0-3)")
    name: str = Field(min_length=1, max_length=100)
    rtsp_url: str = Field(description="RTSP stream URL")
    enabled: bool = Field(default=True)
    live_view_active: bool = Field(default=False, description="Canlı görüntü aktif mi")
    cycle_time: int = Field(default=5, ge=1, le=3600, description="Analiz döngü süresi (saniye)")
    roi: Optional[ROI] = Field(default=None, description="İlgi bölgesi")
    ai_task: AITaskType = Field(default=AITaskType.OBJECT_DETECTION)
    target_classes: Optional[List[str]] = Field(default=None, description="Hedef sınıflar")
    alert_enabled: bool = Field(default=True)


class DetectionResult(BaseModel):
    """Tespit sonucu"""
    camera_id: int
    timestamp: str
    task_type: AITaskType
    detections: List[dict]
    screenshot_path: Optional[str] = None
    alert_triggered: bool = False
    alert_message: Optional[str] = None


class CameraStatus(BaseModel):
    """Kamera durumu"""
    id: int
    name: str
    connected: bool
    live_view_active: bool
    last_analysis: Optional[str] = None
    total_alerts: int = 0
