"""
Kamera yönetimi API endpoint'leri
"""
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends, Query
from fastapi.responses import StreamingResponse
from typing import List, Optional, Dict
import cv2
import numpy as np
import asyncio
import json
from datetime import datetime

from app.services.camera_manager import CameraManager, CameraConfig, CameraStatus
from app.core.config import settings

router = APIRouter()

# Global camera manager instance'ı al
def get_camera_manager() -> CameraManager:
    from main import camera_manager
    if camera_manager is None:
        raise HTTPException(status_code=503, detail="Camera manager not initialized")
    return camera_manager

@router.get("/")
async def list_cameras(manager: CameraManager = Depends(get_camera_manager)):
    """Tüm kameraları listele"""
    cameras = []
    for camera_id, camera in manager.get_all_cameras().items():
        cameras.append(manager.get_camera_status(camera_id))
    return {"cameras": cameras, "max_cameras": manager.max_cameras}

@router.post("/add")
async def add_camera(
    camera_id: str,
    name: str,
    rtsp_url: str,
    fps: int = 30,
    resolution: str = "1920x1080",
    cycle_time: int = 10,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Yeni kamera ekle"""
    # Resolution parse et
    width, height = map(int, resolution.split('x'))
    
    config = CameraConfig(
        id=camera_id,
        name=name,
        rtsp_url=rtsp_url,
        fps=fps,
        resolution=(width, height),
        cycle_time=cycle_time
    )
    
    if manager.add_camera(config):
        return {"status": "success", "message": f"Camera {name} added successfully"}
    else:
        raise HTTPException(status_code=400, detail="Failed to add camera")

@router.delete("/{camera_id}")
async def remove_camera(
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera kaldır"""
    if manager.remove_camera(camera_id):
        return {"status": "success", "message": f"Camera {camera_id} removed"}
    else:
        raise HTTPException(status_code=404, detail="Camera not found")

@router.get("/{camera_id}/status")
async def get_camera_status(
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera durumunu getir"""
    status = manager.get_camera_status(camera_id)
    if status:
        return status
    else:
        raise HTTPException(status_code=404, detail="Camera not found")

@router.post("/{camera_id}/control")
async def control_camera(
    camera_id: str,
    action: str,  # pause, resume, restart
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera kontrolü"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    if action == "pause":
        success = manager.pause_camera(camera_id)
    elif action == "resume":
        success = manager.resume_camera(camera_id)
    elif action == "restart":
        camera.disconnect()
        success = camera.connect()
        if success:
            camera.start_capture()
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    if success:
        return {"status": "success", "action": action}
    else:
        raise HTTPException(status_code=500, detail=f"Failed to {action} camera")

@router.post("/{camera_id}/config")
async def update_camera_config(
    camera_id: str,
    fps: Optional[int] = None,
    cycle_time: Optional[int] = None,
    roi_enabled: Optional[bool] = None,
    roi_coordinates: Optional[List[List[int]]] = None,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Kamera konfigürasyonunu güncelle"""
    updates = {}
    if fps is not None:
        updates['fps'] = fps
    if cycle_time is not None:
        updates['cycle_time'] = cycle_time
    if roi_enabled is not None:
        updates['roi_enabled'] = roi_enabled
    if roi_coordinates is not None:
        updates['roi_coordinates'] = [(x, y) for x, y in roi_coordinates]
    
    if manager.update_camera_config(camera_id, **updates):
        return {"status": "success", "updates": updates}
    else:
        raise HTTPException(status_code=404, detail="Camera not found")

@router.get("/{camera_id}/snapshot")
async def get_snapshot(
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """Anlık görüntü al"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    frame = camera.capture_snapshot()
    if frame is None:
        raise HTTPException(status_code=503, detail="Failed to capture snapshot")
    
    # Frame'i JPEG'e çevir
    _, buffer = cv2.imencode('.jpg', frame)
    
    import io
    return StreamingResponse(
        io.BytesIO(buffer.tobytes()),
        media_type="image/jpeg",
        headers={
            "Content-Disposition": f"inline; filename=snapshot_{camera_id}_{datetime.now().isoformat()}.jpg"
        }
    )

@router.get("/{camera_id}/stream")
async def stream_camera(
    camera_id: str,
    quality: int = Query(default=80, ge=10, le=100),
    manager: CameraManager = Depends(get_camera_manager)
):
    """MJPEG stream"""
    camera = manager.get_camera(camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    
    async def generate():
        while True:
            frame = camera.get_frame()
            if frame is not None:
                # JPEG encode
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
                _, buffer = cv2.imencode('.jpg', frame, encode_param)
                
                # MJPEG format
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
            await asyncio.sleep(1/30)  # 30 FPS
    
    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

@router.websocket("/{camera_id}/ws")
async def websocket_stream(
    websocket: WebSocket,
    camera_id: str,
    manager: CameraManager = Depends(get_camera_manager)
):
    """WebSocket üzerinden canlı stream"""
    camera = manager.get_camera(camera_id)
    if not camera:
        await websocket.close(code=4004, reason="Camera not found")
        return
    
    await websocket.accept()
    
    try:
        while True:
            frame = camera.get_frame()
            if frame is not None:
                # Frame'i base64'e çevir
                _, buffer = cv2.imencode('.jpg', frame)
                frame_base64 = buffer.tobytes().hex()
                
                # WebSocket mesajı gönder
                await websocket.send_json({
                    "type": "frame",
                    "camera_id": camera_id,
                    "timestamp": datetime.now().isoformat(),
                    "frame": frame_base64
                })
            
            await asyncio.sleep(1/30)  # 30 FPS
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=4000, reason=str(e))