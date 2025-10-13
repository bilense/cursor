"""
Sistem yönetimi ve monitör API endpoint'leri
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Optional
import psutil
import torch
import cv2
from datetime import datetime
import os
import platform
import GPUtil

router = APIRouter()

@router.get("/info")
async def get_system_info():
    """Sistem bilgilerini getir"""
    # GPU bilgisi
    gpu_info = {}
    if torch.cuda.is_available():
        gpu_info = {
            "available": True,
            "device_count": torch.cuda.device_count(),
            "current_device": torch.cuda.current_device(),
            "device_name": torch.cuda.get_device_name(0),
            "memory_allocated": torch.cuda.memory_allocated(0) / 1024**3,  # GB
            "memory_reserved": torch.cuda.memory_reserved(0) / 1024**3,  # GB
        }
        
        # GPUtil ile daha detaylı bilgi
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                gpu_info.update({
                    "gpu_load": gpu.load * 100,  # %
                    "memory_used": gpu.memoryUsed,  # MB
                    "memory_total": gpu.memoryTotal,  # MB
                    "temperature": gpu.temperature  # C
                })
        except:
            pass
    else:
        gpu_info = {"available": False}
    
    return {
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version()
        },
        "gpu": gpu_info,
        "opencv_version": cv2.__version__,
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda if torch.cuda.is_available() else None
    }

@router.get("/status")
async def get_system_status():
    """Sistem durumu ve kaynak kullanımı"""
    # CPU bilgisi
    cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
    cpu_freq = psutil.cpu_freq()
    
    # Bellek bilgisi
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    # Disk bilgisi
    disk = psutil.disk_usage('/')
    
    # Network bilgisi
    net_io = psutil.net_io_counters()
    
    # Process bilgisi
    process = psutil.Process()
    
    return {
        "timestamp": datetime.now().isoformat(),
        "cpu": {
            "usage_percent": cpu_percent,
            "average_percent": sum(cpu_percent) / len(cpu_percent),
            "frequency_current": cpu_freq.current if cpu_freq else None,
            "frequency_min": cpu_freq.min if cpu_freq else None,
            "frequency_max": cpu_freq.max if cpu_freq else None,
            "core_count": psutil.cpu_count(logical=False),
            "thread_count": psutil.cpu_count(logical=True)
        },
        "memory": {
            "total_gb": memory.total / 1024**3,
            "available_gb": memory.available / 1024**3,
            "used_gb": memory.used / 1024**3,
            "percent": memory.percent
        },
        "swap": {
            "total_gb": swap.total / 1024**3,
            "used_gb": swap.used / 1024**3,
            "percent": swap.percent
        },
        "disk": {
            "total_gb": disk.total / 1024**3,
            "used_gb": disk.used / 1024**3,
            "free_gb": disk.free / 1024**3,
            "percent": disk.percent
        },
        "network": {
            "bytes_sent_gb": net_io.bytes_sent / 1024**3,
            "bytes_recv_gb": net_io.bytes_recv / 1024**3,
            "packets_sent": net_io.packets_sent,
            "packets_recv": net_io.packets_recv
        },
        "process": {
            "cpu_percent": process.cpu_percent(),
            "memory_mb": process.memory_info().rss / 1024**2,
            "num_threads": process.num_threads(),
            "create_time": datetime.fromtimestamp(process.create_time()).isoformat()
        }
    }

@router.get("/storage")
async def get_storage_info():
    """Depolama alanı bilgisi"""
    from app.core.config import settings
    
    storage_path = settings.storage_path_obj
    
    # Depolama klasörü boyutu
    total_size = 0
    file_count = 0
    for dirpath, dirnames, filenames in os.walk(storage_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.exists(fp):
                total_size += os.path.getsize(fp)
                file_count += 1
    
    # Disk kullanımı
    disk = psutil.disk_usage(str(storage_path))
    
    return {
        "storage_path": str(storage_path),
        "used_gb": total_size / 1024**3,
        "file_count": file_count,
        "max_storage_gb": settings.MAX_STORAGE_GB,
        "retention_days": settings.RETENTION_DAYS,
        "disk": {
            "total_gb": disk.total / 1024**3,
            "used_gb": disk.used / 1024**3,
            "free_gb": disk.free / 1024**3,
            "percent": disk.percent
        }
    }

@router.post("/gc")
async def run_garbage_collection():
    """Manuel garbage collection çalıştır"""
    import gc
    
    before_memory = psutil.Process().memory_info().rss / 1024**2  # MB
    
    # Garbage collection
    collected = gc.collect()
    
    # CUDA cache temizle
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    
    after_memory = psutil.Process().memory_info().rss / 1024**2  # MB
    
    return {
        "objects_collected": collected,
        "memory_before_mb": before_memory,
        "memory_after_mb": after_memory,
        "memory_freed_mb": before_memory - after_memory
    }

@router.get("/logs")
async def get_recent_logs(
    lines: int = 100,
    level: Optional[str] = None
):
    """Son log kayıtlarını getir"""
    # TODO: Log dosyasından okuma implementasyonu
    return {
        "logs": [],
        "message": "Log reading not yet implemented"
    }

@router.post("/restart")
async def restart_service(
    service_name: str  # camera_manager, detection_service, notification_service
):
    """Servisi yeniden başlat"""
    from main import camera_manager, detection_service, notification_service
    
    if service_name == "camera_manager":
        if camera_manager:
            await camera_manager.stop()
            await camera_manager.start()
            return {"status": "success", "message": "Camera manager restarted"}
    
    elif service_name == "detection_service":
        if detection_service:
            await detection_service.load_models()
            return {"status": "success", "message": "Detection service reloaded"}
    
    elif service_name == "notification_service":
        if notification_service:
            await notification_service.stop()
            await notification_service.start()
            return {"status": "success", "message": "Notification service restarted"}
    
    else:
        raise HTTPException(status_code=400, detail="Invalid service name")

@router.get("/config")
async def get_configuration():
    """Uygulama konfigürasyonunu getir"""
    from app.core.config import settings
    
    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "debug": settings.DEBUG,
        "max_cameras": settings.MAX_CAMERAS,
        "gpu_enabled": settings.USE_GPU,
        "models": {
            "yolo": settings.YOLO_MODEL,
            "anomaly": settings.ANOMALY_MODEL,
            "classification": settings.CLASSIFICATION_MODEL
        },
        "detection": {
            "confidence": settings.DETECTION_CONFIDENCE,
            "nms_threshold": settings.NMS_THRESHOLD,
            "max_detections": settings.MAX_DETECTIONS
        },
        "cycle_time": {
            "min": settings.MIN_CYCLE_TIME,
            "max": settings.MAX_CYCLE_TIME,
            "default": settings.DEFAULT_CYCLE_TIME
        }
    }