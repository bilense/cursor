"""
Kamera yönetimi servisi - RTSP stream yönetimi
"""
import asyncio
import cv2
import numpy as np
from typing import Dict, Optional, List, Tuple
from datetime import datetime
import threading
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class CameraStatus(Enum):
    """Kamera durumları"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    PAUSED = "paused"

@dataclass
class CameraConfig:
    """Kamera konfigürasyonu"""
    id: str
    name: str
    rtsp_url: str
    fps: int = 30
    resolution: Tuple[int, int] = (1920, 1080)
    cycle_time: int = 10  # saniye
    enabled: bool = True
    roi_enabled: bool = False
    roi_coordinates: Optional[List[Tuple[int, int]]] = None

class Camera:
    """Tekil kamera instance'ı"""
    
    def __init__(self, config: CameraConfig):
        self.config = config
        self.status = CameraStatus.DISCONNECTED
        self.capture: Optional[cv2.VideoCapture] = None
        self.latest_frame: Optional[np.ndarray] = None
        self.last_capture_time: Optional[datetime] = None
        self.error_message: Optional[str] = None
        self.frame_count = 0
        self.is_running = False
        self._lock = threading.Lock()
        self._capture_thread: Optional[threading.Thread] = None
        
    def connect(self) -> bool:
        """RTSP bağlantısını kur"""
        try:
            self.status = CameraStatus.CONNECTING
            logger.info(f"Kamera bağlanıyor: {self.config.name} - {self.config.rtsp_url}")
            
            # OpenCV capture ayarları
            self.capture = cv2.VideoCapture(self.config.rtsp_url)
            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.capture.set(cv2.CAP_PROP_FPS, self.config.fps)
            
            # Çözünürlük ayarla
            if self.config.resolution:
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.resolution[0])
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.resolution[1])
            
            # Bağlantıyı test et
            ret, frame = self.capture.read()
            if ret and frame is not None:
                self.status = CameraStatus.CONNECTED
                self.latest_frame = frame
                self.last_capture_time = datetime.now()
                logger.info(f"Kamera bağlandı: {self.config.name}")
                return True
            else:
                raise Exception("Frame okunamadı")
                
        except Exception as e:
            self.status = CameraStatus.ERROR
            self.error_message = str(e)
            logger.error(f"Kamera bağlantı hatası {self.config.name}: {e}")
            self.disconnect()
            return False
    
    def disconnect(self):
        """Kamera bağlantısını kes"""
        self.stop_capture()
        if self.capture:
            self.capture.release()
            self.capture = None
        self.status = CameraStatus.DISCONNECTED
        logger.info(f"Kamera bağlantısı kesildi: {self.config.name}")
    
    def start_capture(self):
        """Frame yakalama thread'ini başlat"""
        if not self.is_running:
            self.is_running = True
            self._capture_thread = threading.Thread(target=self._capture_loop)
            self._capture_thread.daemon = True
            self._capture_thread.start()
    
    def stop_capture(self):
        """Frame yakalama thread'ini durdur"""
        self.is_running = False
        if self._capture_thread:
            self._capture_thread.join(timeout=2)
    
    def _capture_loop(self):
        """Sürekli frame yakalama döngüsü"""
        while self.is_running and self.capture:
            try:
                ret, frame = self.capture.read()
                if ret:
                    with self._lock:
                        self.latest_frame = frame
                        self.last_capture_time = datetime.now()
                        self.frame_count += 1
                else:
                    # Yeniden bağlanmayı dene
                    logger.warning(f"Frame okunamadı, yeniden bağlanılıyor: {self.config.name}")
                    self.connect()
                    
            except Exception as e:
                logger.error(f"Capture döngüsü hatası {self.config.name}: {e}")
                self.status = CameraStatus.ERROR
                self.error_message = str(e)
    
    def get_frame(self) -> Optional[np.ndarray]:
        """En son yakalanan frame'i döndür"""
        with self._lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None
    
    def capture_snapshot(self) -> Optional[np.ndarray]:
        """Anlık görüntü yakala"""
        if self.capture and self.status == CameraStatus.CONNECTED:
            ret, frame = self.capture.read()
            if ret:
                self.last_capture_time = datetime.now()
                return frame
        return None
    
    def apply_roi(self, frame: np.ndarray) -> np.ndarray:
        """ROI maskesi uygula"""
        if not self.config.roi_enabled or not self.config.roi_coordinates:
            return frame
        
        # ROI maskesi oluştur
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        roi_points = np.array(self.config.roi_coordinates, dtype=np.int32)
        cv2.fillPoly(mask, [roi_points], 255)
        
        # Maskeyi uygula
        masked_frame = cv2.bitwise_and(frame, frame, mask=mask)
        return masked_frame

class CameraManager:
    """Çoklu kamera yönetim servisi"""
    
    def __init__(self, max_cameras: int = 4):
        self.max_cameras = max_cameras
        self.cameras: Dict[str, Camera] = {}
        self.is_running = False
        self._cycle_tasks: Dict[str, asyncio.Task] = {}
        
    async def start(self):
        """Servis başlat"""
        self.is_running = True
        logger.info(f"Kamera yöneticisi başlatıldı (Max: {self.max_cameras} kamera)")
    
    async def stop(self):
        """Servis durdur"""
        self.is_running = False
        
        # Tüm cycle task'ları iptal et
        for task in self._cycle_tasks.values():
            task.cancel()
        
        # Tüm kameraları kapat
        for camera in self.cameras.values():
            camera.disconnect()
        
        logger.info("Kamera yöneticisi durduruldu")
    
    def add_camera(self, config: CameraConfig) -> bool:
        """Yeni kamera ekle"""
        if len(self.cameras) >= self.max_cameras:
            logger.error(f"Maksimum kamera sayısına ulaşıldı: {self.max_cameras}")
            return False
        
        if config.id in self.cameras:
            logger.warning(f"Kamera zaten mevcut: {config.id}")
            return False
        
        camera = Camera(config)
        if camera.connect():
            camera.start_capture()
            self.cameras[config.id] = camera
            
            # Cycle time task'ı başlat
            if config.cycle_time > 0:
                self._start_cycle_task(config.id)
            
            logger.info(f"Kamera eklendi: {config.name}")
            return True
        
        return False
    
    def remove_camera(self, camera_id: str) -> bool:
        """Kamera kaldır"""
        if camera_id in self.cameras:
            # Cycle task'ı durdur
            if camera_id in self._cycle_tasks:
                self._cycle_tasks[camera_id].cancel()
                del self._cycle_tasks[camera_id]
            
            # Kamerayı kapat
            self.cameras[camera_id].disconnect()
            del self.cameras[camera_id]
            
            logger.info(f"Kamera kaldırıldı: {camera_id}")
            return True
        
        return False
    
    def get_camera(self, camera_id: str) -> Optional[Camera]:
        """Kamera instance'ı getir"""
        return self.cameras.get(camera_id)
    
    def get_all_cameras(self) -> Dict[str, Camera]:
        """Tüm kameraları getir"""
        return self.cameras
    
    def get_camera_status(self, camera_id: str) -> Optional[Dict]:
        """Kamera durumu getir"""
        camera = self.get_camera(camera_id)
        if camera:
            return {
                "id": camera.config.id,
                "name": camera.config.name,
                "status": camera.status.value,
                "fps": camera.config.fps,
                "resolution": f"{camera.config.resolution[0]}x{camera.config.resolution[1]}",
                "frame_count": camera.frame_count,
                "last_capture": camera.last_capture_time.isoformat() if camera.last_capture_time else None,
                "error": camera.error_message,
                "cycle_time": camera.config.cycle_time,
                "roi_enabled": camera.config.roi_enabled
            }
        return None
    
    def _start_cycle_task(self, camera_id: str):
        """Cycle time görevi başlat"""
        async def cycle_capture():
            camera = self.get_camera(camera_id)
            if not camera:
                return
            
            while self.is_running and camera.config.enabled:
                try:
                    # Cycle time bekle
                    await asyncio.sleep(camera.config.cycle_time)
                    
                    # Snapshot al
                    frame = camera.capture_snapshot()
                    if frame is not None:
                        # ROI uygula
                        if camera.config.roi_enabled:
                            frame = camera.apply_roi(frame)
                        
                        # Frame'i işleme gönder (detection service'e)
                        # Bu kısım detection service entegrasyonunda yapılacak
                        logger.debug(f"Cycle snapshot alındı: {camera_id}")
                        
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Cycle task hatası {camera_id}: {e}")
        
        # Task'ı başlat
        self._cycle_tasks[camera_id] = asyncio.create_task(cycle_capture())
    
    def update_camera_config(self, camera_id: str, **kwargs) -> bool:
        """Kamera konfigürasyonunu güncelle"""
        camera = self.get_camera(camera_id)
        if not camera:
            return False
        
        # Cycle time güncellemesi
        if 'cycle_time' in kwargs:
            old_cycle = camera.config.cycle_time
            camera.config.cycle_time = kwargs['cycle_time']
            
            # Task'ı yeniden başlat
            if camera_id in self._cycle_tasks:
                self._cycle_tasks[camera_id].cancel()
            if camera.config.cycle_time > 0:
                self._start_cycle_task(camera_id)
        
        # ROI güncellemesi
        if 'roi_coordinates' in kwargs:
            camera.config.roi_coordinates = kwargs['roi_coordinates']
            camera.config.roi_enabled = bool(kwargs['roi_coordinates'])
        
        # Diğer parametreler
        for key, value in kwargs.items():
            if hasattr(camera.config, key):
                setattr(camera.config, key, value)
        
        logger.info(f"Kamera konfigürasyonu güncellendi: {camera_id}")
        return True
    
    def pause_camera(self, camera_id: str) -> bool:
        """Kamera akışını duraklat"""
        camera = self.get_camera(camera_id)
        if camera:
            camera.stop_capture()
            camera.status = CameraStatus.PAUSED
            return True
        return False
    
    def resume_camera(self, camera_id: str) -> bool:
        """Kamera akışını devam ettir"""
        camera = self.get_camera(camera_id)
        if camera:
            camera.start_capture()
            camera.status = CameraStatus.CONNECTED
            return True
        return False