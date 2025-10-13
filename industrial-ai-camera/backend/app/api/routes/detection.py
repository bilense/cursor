"""
AI tespit API endpoint'leri
"""
from fastapi import APIRouter, HTTPException, File, UploadFile, Depends, Body
from typing import List, Optional, Dict
import numpy as np
import cv2
from io import BytesIO
from PIL import Image

from app.services.detection_service import DetectionService, DetectionType
from app.services.camera_manager import CameraManager

router = APIRouter()

# Global service instance'ları al
def get_detection_service() -> DetectionService:
    from main import detection_service
    if detection_service is None or not detection_service.is_ready:
        raise HTTPException(status_code=503, detail="Detection service not ready")
    return detection_service

def get_camera_manager() -> CameraManager:
    from main import camera_manager
    if camera_manager is None:
        raise HTTPException(status_code=503, detail="Camera manager not initialized")
    return camera_manager

@router.post("/detect")
async def detect_in_image(
    file: UploadFile = File(...),
    detection_types: List[str] = Body(default=["object_detection"]),
    confidence: float = Body(default=0.5, ge=0.0, le=1.0),
    iou_threshold: float = Body(default=0.45, ge=0.0, le=1.0),
    service: DetectionService = Depends(get_detection_service)
):
    """Yüklenen görüntüde tespit yap"""
    # Görüntüyü oku
    contents = await file.read()
    image = Image.open(BytesIO(contents))
    image_np = np.array(image)
    
    # BGR'ye çevir (OpenCV formatı)
    if len(image_np.shape) == 2:
        image_np = cv2.cvtColor(image_np, cv2.COLOR_GRAY2BGR)
    elif image_np.shape[2] == 4:
        image_np = cv2.cvtColor(image_np, cv2.COLOR_RGBA2BGR)
    elif image_np.shape[2] == 3:
        image_np = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
    
    # Detection type'ları parse et
    det_types = []
    for dt in detection_types:
        try:
            det_types.append(DetectionType(dt))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid detection type: {dt}")
    
    # Tespiti yap
    result = await service.process_frame(
        image_np,
        camera_id="upload",
        detection_types=det_types,
        confidence=confidence,
        iou_threshold=iou_threshold
    )
    
    return {
        "timestamp": result.timestamp.isoformat(),
        "detections": result.detections,
        "processing_time_ms": result.processing_time,
        "metadata": result.metadata
    }

@router.post("/detect/camera/{camera_id}")
async def detect_in_camera(
    camera_id: str,
    detection_types: List[str] = Body(default=["object_detection"]),
    confidence: float = Body(default=0.5, ge=0.0, le=1.0),
    iou_threshold: float = Body(default=0.45, ge=0.0, le=1.0),
    apply_roi: bool = Body(default=True),
    service: DetectionService = Depends(get_detection_service),
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kameradan anlık görüntü alıp tespit yap"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Snapshot al
    frame = camera.capture_snapshot()
    if frame is None:
        raise HTTPException(status_code=503, detail="Failed to capture frame")
    
    # ROI uygula
    if apply_roi and camera.config.roi_enabled:
        frame = camera.apply_roi(frame)
    
    # Detection type'ları parse et
    det_types = []
    for dt in detection_types:
        try:
            det_types.append(DetectionType(dt))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid detection type: {dt}")
    
    # Tespiti yap
    result = await service.process_frame(
        frame,
        camera_id=camera_id,
        detection_types=det_types,
        confidence=confidence,
        iou_threshold=iou_threshold
    )
    
    return {
        "camera_id": camera_id,
        "timestamp": result.timestamp.isoformat(),
        "detections": result.detections,
        "processing_time_ms": result.processing_time,
        "metadata": result.metadata
    }

@router.get("/classes")
async def get_detection_classes(
    service: DetectionService = Depends(get_detection_service)
):
    """Desteklenen tespit sınıflarını getir"""
    classes = {
        "object_detection": [],
        "classification": []
    }
    
    if service.object_detector:
        classes["object_detection"] = service.object_detector.class_names
    
    if service.classifier:
        classes["classification"] = service.classifier.classes[:10]  # İlk 10 sınıf
    
    return classes

@router.get("/models")
async def get_model_info(
    service: DetectionService = Depends(get_detection_service)
):
    """Yüklü model bilgilerini getir"""
    models = {
        "object_detection": {
            "loaded": service.object_detector is not None,
            "model": "YOLOv8" if service.object_detector else None,
            "device": str(service.device)
        },
        "anomaly_detection": {
            "loaded": service.anomaly_detector is not None,
            "model": "Autoencoder" if service.anomaly_detector else None,
            "device": str(service.device)
        },
        "classification": {
            "loaded": service.classifier is not None,
            "model": "ResNet50" if service.classifier else None,
            "device": str(service.device)
        }
    }
    
    return {
        "models": models,
        "device": str(service.device),
        "is_ready": service.is_ready
    }

@router.post("/track/start/{camera_id}")
async def start_tracking(
    camera_id: str,
    confidence: float = Body(default=0.5, ge=0.0, le=1.0),
    service: DetectionService = Depends(get_detection_service),
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera üzerinde nesne takibi başlat"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # TODO: Tracking task başlat
    
    return {
        "status": "tracking_started",
        "camera_id": camera_id,
        "confidence": confidence
    }

@router.post("/track/stop/{camera_id}")
async def stop_tracking(
    camera_id: str,
    service: DetectionService = Depends(get_detection_service)
):
    """Nesne takibini durdur"""
    # TODO: Tracking task durdur
    
    return {
        "status": "tracking_stopped",
        "camera_id": camera_id
    }