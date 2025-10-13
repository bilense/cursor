"""
ROI (Region of Interest) yönetimi API endpoint'leri
"""
from fastapi import APIRouter, HTTPException, Depends, Body
from typing import List, Dict, Optional, Tuple
import numpy as np
import cv2
from pydantic import BaseModel

from app.services.camera_manager import CameraManager

router = APIRouter()

class ROIPoint(BaseModel):
    x: int
    y: int

class ROIConfig(BaseModel):
    points: List[ROIPoint]
    name: Optional[str] = "ROI"
    color: Optional[Tuple[int, int, int]] = (0, 255, 0)
    enabled: bool = True

# Global camera manager instance'ı al
def get_camera_manager() -> CameraManager:
    from main import camera_manager
    if camera_manager is None:
        raise HTTPException(status_code=503, detail="Camera manager not initialized")
    return camera_manager

@router.post("/{camera_id}/set")
async def set_roi(
    camera_id: str,
    roi: ROIConfig,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera için ROI ayarla"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # ROI noktalarını tuple listesine çevir
    roi_coordinates = [(p.x, p.y) for p in roi.points]
    
    # En az 3 nokta gerekli (polygon için)
    if len(roi_coordinates) < 3:
        raise HTTPException(status_code=400, detail="ROI requires at least 3 points")
    
    # Kamera konfigürasyonunu güncelle
    success = manager.update_camera_config(
        camera_id,
        roi_coordinates=roi_coordinates,
        roi_enabled=roi.enabled
    )
    
    if success:
        return {
            "status": "success",
            "message": f"ROI set for camera {camera_id}",
            "roi": {
                "points": roi_coordinates,
                "enabled": roi.enabled
            }
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to set ROI")

@router.get("/{camera_id}")
async def get_roi(
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera ROI bilgisini getir"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    return {
        "camera_id": camera_id,
        "roi_enabled": camera.config.roi_enabled,
        "roi_coordinates": camera.config.roi_coordinates
    }

@router.delete("/{camera_id}")
async def clear_roi(
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera ROI'sini temizle"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    success = manager.update_camera_config(
        camera_id,
        roi_coordinates=None,
        roi_enabled=False
    )
    
    if success:
        return {"status": "success", "message": f"ROI cleared for camera {camera_id}"}
    else:
        raise HTTPException(status_code=500, detail="Failed to clear ROI")

@router.post("/{camera_id}/preview")
async def preview_roi(
    camera_id: str,
    roi_points: List[ROIPoint] = Body(...),
    manager: CameraManager = Depends(get_camera_manager)
):
    """ROI önizlemesi için görüntü döndür"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Snapshot al
    frame = camera.get_frame()
    if frame is None:
        raise HTTPException(status_code=503, detail="Failed to get frame")
    
    # ROI çiz
    roi_coordinates = [(p.x, p.y) for p in roi_points]
    if len(roi_coordinates) >= 3:
        # Polygon çiz
        pts = np.array(roi_coordinates, np.int32)
        pts = pts.reshape((-1, 1, 2))
        cv2.polylines(frame, [pts], True, (0, 255, 0), 2)
        
        # Yarı saydam dolgu
        overlay = frame.copy()
        cv2.fillPoly(overlay, [pts], (0, 255, 0))
        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
    
    # JPEG'e çevir
    _, buffer = cv2.imencode('.jpg', frame)
    import io
    from fastapi.responses import StreamingResponse
    
    return StreamingResponse(
        io.BytesIO(buffer.tobytes()),
        media_type="image/jpeg"
    )

@router.post("/{camera_id}/validate")
async def validate_roi(
    camera_id: str,
    roi_points: List[ROIPoint] = Body(...),
    manager: CameraManager = Depends(get_camera_manager)
):
    """ROI noktalarını doğrula"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    # Resolution kontrolü
    width, height = camera.config.resolution
    
    errors = []
    for i, point in enumerate(roi_points):
        if point.x < 0 or point.x >= width:
            errors.append(f"Point {i+1}: x coordinate out of bounds (0-{width-1})")
        if point.y < 0 or point.y >= height:
            errors.append(f"Point {i+1}: y coordinate out of bounds (0-{height-1})")
    
    if len(roi_points) < 3:
        errors.append("At least 3 points required for ROI")
    
    # Polygon self-intersection kontrolü
    if len(roi_points) >= 3 and not errors:
        coords = [(p.x, p.y) for p in roi_points]
        if is_self_intersecting(coords):
            errors.append("ROI polygon is self-intersecting")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "resolution": f"{width}x{height}"
    }

def is_self_intersecting(points: List[Tuple[int, int]]) -> bool:
    """Polygon'un kendisiyle kesişip kesişmediğini kontrol et"""
    n = len(points)
    for i in range(n):
        p1 = points[i]
        p2 = points[(i + 1) % n]
        
        for j in range(i + 2, n):
            if j == n - 1 and i == 0:
                continue
            p3 = points[j]
            p4 = points[(j + 1) % n]
            
            if lines_intersect(p1, p2, p3, p4):
                return True
    
    return False

def lines_intersect(p1, p2, p3, p4):
    """İki çizginin kesişip kesişmediğini kontrol et"""
    def ccw(A, B, C):
        return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])
    
    return ccw(p1, p3, p4) != ccw(p2, p3, p4) and ccw(p1, p2, p3) != ccw(p1, p2, p4)