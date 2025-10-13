"""
FastAPI route'ları
"""
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
from typing import List, Optional
import cv2
import logging

from backend.models.camera import CameraConfig, CameraStatus, DetectionResult, ROI
from backend.core.camera_manager import CameraManager
from backend.core.ai_processor import AIProcessor
from backend.core.processor import CameraProcessor

logger = logging.getLogger(__name__)

# Router
router = APIRouter()

# Global instances (main.py'den inject edilecek)
camera_manager: Optional[CameraManager] = None
ai_processor: Optional[AIProcessor] = None
camera_processor: Optional[CameraProcessor] = None


def init_routes(cm: CameraManager, ap: AIProcessor, cp: CameraProcessor):
    """Route'ları initialize et"""
    global camera_manager, ai_processor, camera_processor
    camera_manager = cm
    ai_processor = ap
    camera_processor = cp


# ============== Kamera Yönetimi ==============

@router.get("/cameras", response_model=List[CameraConfig])
async def get_cameras():
    """Tüm kameraları listele"""
    cameras = camera_manager.get_all_cameras()
    return list(cameras.values())


@router.post("/cameras", response_model=dict)
async def add_camera(config: CameraConfig):
    """Yeni kamera ekle"""
    success = camera_manager.add_camera(config)
    if success:
        # İşleme başlat
        if config.enabled:
            camera_processor.start_processing(config.id)
        return {"success": True, "message": f"Kamera {config.id} eklendi"}
    raise HTTPException(status_code=400, detail="Kamera eklenemedi")


@router.put("/cameras/{camera_id}", response_model=dict)
async def update_camera(camera_id: int, config: CameraConfig):
    """Kamera ayarlarını güncelle"""
    if camera_id != config.id:
        raise HTTPException(status_code=400, detail="Kamera ID uyuşmazlığı")
    
    success = camera_manager.update_camera(config)
    if success:
        # İşlemeyi yeniden başlat
        if config.enabled:
            camera_processor.restart_processing(camera_id)
        else:
            camera_processor.stop_processing(camera_id)
        return {"success": True, "message": f"Kamera {camera_id} güncellendi"}
    raise HTTPException(status_code=400, detail="Kamera güncellenemedi")


@router.delete("/cameras/{camera_id}", response_model=dict)
async def remove_camera(camera_id: int):
    """Kamera kaldır"""
    camera_processor.stop_processing(camera_id)
    camera_manager.remove_camera(camera_id)
    return {"success": True, "message": f"Kamera {camera_id} kaldırıldı"}


@router.get("/cameras/{camera_id}/status", response_model=CameraStatus)
async def get_camera_status(camera_id: int):
    """Kamera durumunu al"""
    status = camera_manager.get_camera_status(camera_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Kamera bulunamadı")
    
    # Son analiz zamanını ekle
    result = camera_processor.get_latest_result(camera_id)
    if result:
        status.last_analysis = result.timestamp
        status.total_alerts = len(camera_processor.get_alert_history(camera_id))
    
    return status


# ============== Canlı Görüntü ==============

@router.get("/cameras/{camera_id}/stream")
async def get_camera_stream(camera_id: int):
    """Kamera canlı görüntü stream'i (MJPEG)"""
    camera = camera_manager.get_camera(camera_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Kamera bulunamadı")
    
    def generate():
        while True:
            frame = camera.get_frame()
            if frame is None:
                continue
            
            # JPEG'e encode et
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@router.get("/cameras/{camera_id}/snapshot")
async def get_camera_snapshot(camera_id: int):
    """Kameradan anlık görüntü al"""
    camera = camera_manager.get_camera(camera_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Kamera bulunamadı")
    
    frame = camera.capture_frame()
    if frame is None:
        raise HTTPException(status_code=500, detail="Görüntü alınamadı")
    
    ret, buffer = cv2.imencode('.jpg', frame)
    if not ret:
        raise HTTPException(status_code=500, detail="Görüntü encode edilemedi")
    
    return Response(content=buffer.tobytes(), media_type="image/jpeg")


@router.post("/cameras/{camera_id}/live_view/{action}", response_model=dict)
async def toggle_live_view(camera_id: int, action: str):
    """Canlı görüntüyü aç/kapat"""
    if action not in ["start", "stop"]:
        raise HTTPException(status_code=400, detail="Geçersiz aksiyon")
    
    config = camera_manager.configs.get(camera_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Kamera bulunamadı")
    
    config.live_view_active = (action == "start")
    camera_manager.update_camera(config)
    
    return {"success": True, "live_view_active": config.live_view_active}


# ============== Analiz ve Sonuçlar ==============

@router.get("/cameras/{camera_id}/latest_result", response_model=Optional[DetectionResult])
async def get_latest_result(camera_id: int):
    """Son analiz sonucunu al"""
    result = camera_processor.get_latest_result(camera_id)
    return result


@router.get("/cameras/{camera_id}/alerts", response_model=List[DetectionResult])
async def get_alerts(camera_id: int, limit: int = 50):
    """Alert geçmişini al"""
    alerts = camera_processor.get_alert_history(camera_id, limit)
    return alerts


@router.delete("/cameras/{camera_id}/alerts", response_model=dict)
async def clear_alerts(camera_id: int):
    """Alert geçmişini temizle"""
    camera_processor.clear_alert_history(camera_id)
    return {"success": True, "message": "Alert geçmişi temizlendi"}


# ============== ROI Yönetimi ==============

@router.post("/cameras/{camera_id}/roi", response_model=dict)
async def set_roi(camera_id: int, roi: Optional[ROI]):
    """Kamera ROI ayarla"""
    config = camera_manager.configs.get(camera_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Kamera bulunamadı")
    
    config.roi = roi
    camera_manager.update_camera(config)
    camera_processor.restart_processing(camera_id)
    
    return {"success": True, "message": "ROI ayarlandı"}


# ============== Anomali Baseline ==============

@router.post("/cameras/{camera_id}/baseline", response_model=dict)
async def set_baseline(camera_id: int):
    """Anomali tespiti için baseline ayarla"""
    success = camera_processor.set_baseline(camera_id)
    if success:
        return {"success": True, "message": "Baseline ayarlandı"}
    raise HTTPException(status_code=400, detail="Baseline ayarlanamadı")


# ============== İşleme Kontrolü ==============

@router.post("/cameras/{camera_id}/processing/{action}", response_model=dict)
async def control_processing(camera_id: int, action: str):
    """İşleme başlat/durdur"""
    if action not in ["start", "stop", "restart"]:
        raise HTTPException(status_code=400, detail="Geçersiz aksiyon")
    
    if action == "start":
        camera_processor.start_processing(camera_id)
    elif action == "stop":
        camera_processor.stop_processing(camera_id)
    elif action == "restart":
        camera_processor.restart_processing(camera_id)
    
    return {"success": True, "action": action}


# ============== Sistem Durumu ==============

@router.get("/system/status")
async def get_system_status():
    """Sistem durumunu al"""
    import torch
    
    return {
        "cameras_count": len(camera_manager.cameras),
        "cuda_available": torch.cuda.is_available(),
        "device": ai_processor.device if ai_processor else "unknown",
        "model_loaded": ai_processor.model_loaded if ai_processor else False,
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    }
