"""
Kamera yönetim modülü - RTSP bağlantıları ve stream yönetimi
"""
import cv2
import threading
import time
import logging
from typing import Dict, Optional
from datetime import datetime
import numpy as np

from backend.models.camera import CameraConfig, CameraStatus

logger = logging.getLogger(__name__)


class CameraStream:
    """Tek bir kamera stream yöneticisi"""
    
    def __init__(self, config: CameraConfig):
        self.config = config
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_connected = False
        self.last_frame = None
        self.lock = threading.Lock()
        self._running = False
        self._thread = None
        
    def connect(self) -> bool:
        """RTSP kamerasına bağlan"""
        try:
            self.cap = cv2.VideoCapture(self.config.rtsp_url)
            
            # RTSP için optimizasyonlar
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            if self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret:
                    with self.lock:
                        self.last_frame = frame
                    self.is_connected = True
                    logger.info(f"Kamera {self.config.id} ({self.config.name}) bağlandı")
                    return True
            
            logger.error(f"Kamera {self.config.id} bağlantısı başarısız")
            return False
            
        except Exception as e:
            logger.error(f"Kamera {self.config.id} bağlantı hatası: {e}")
            return False
    
    def disconnect(self):
        """Kameradan bağlantıyı kes"""
        self.stop_stream()
        if self.cap:
            self.cap.release()
            self.is_connected = False
            logger.info(f"Kamera {self.config.id} bağlantısı kesildi")
    
    def start_stream(self):
        """Sürekli stream okumaya başla"""
        if not self._running:
            self._running = True
            self._thread = threading.Thread(target=self._stream_loop, daemon=True)
            self._thread.start()
            logger.info(f"Kamera {self.config.id} stream başlatıldı")
    
    def stop_stream(self):
        """Stream okumayı durdur"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            logger.info(f"Kamera {self.config.id} stream durduruldu")
    
    def _stream_loop(self):
        """Sürekli frame okuma döngüsü"""
        while self._running:
            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret:
                    with self.lock:
                        self.last_frame = frame
                else:
                    logger.warning(f"Kamera {self.config.id} frame okunamadı")
                    time.sleep(0.1)
            else:
                time.sleep(1)
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Son frame'i al"""
        with self.lock:
            return self.last_frame.copy() if self.last_frame is not None else None
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """Tek bir frame yakala (anlık)"""
        if not self.is_connected:
            if not self.connect():
                return None
        
        frame = self.get_frame()
        if frame is None and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                return frame
        
        return frame


class CameraManager:
    """Çoklu kamera yöneticisi"""
    
    def __init__(self):
        self.cameras: Dict[int, CameraStream] = {}
        self.configs: Dict[int, CameraConfig] = {}
        
    def add_camera(self, config: CameraConfig) -> bool:
        """Yeni kamera ekle"""
        try:
            if config.id in self.cameras:
                logger.warning(f"Kamera {config.id} zaten mevcut, güncelleniyor")
                self.remove_camera(config.id)
            
            camera = CameraStream(config)
            if camera.connect():
                self.cameras[config.id] = camera
                self.configs[config.id] = config
                
                # Eğer live view aktifse stream'i başlat
                if config.live_view_active:
                    camera.start_stream()
                
                return True
            return False
            
        except Exception as e:
            logger.error(f"Kamera eklenirken hata: {e}")
            return False
    
    def remove_camera(self, camera_id: int):
        """Kamerayı kaldır"""
        if camera_id in self.cameras:
            self.cameras[camera_id].disconnect()
            del self.cameras[camera_id]
            if camera_id in self.configs:
                del self.configs[camera_id]
            logger.info(f"Kamera {camera_id} kaldırıldı")
    
    def update_camera(self, config: CameraConfig) -> bool:
        """Kamera ayarlarını güncelle"""
        if config.id not in self.cameras:
            return self.add_camera(config)
        
        camera = self.cameras[config.id]
        old_config = self.configs[config.id]
        
        # Live view durumu değiştiyse
        if config.live_view_active != old_config.live_view_active:
            if config.live_view_active:
                camera.start_stream()
            else:
                camera.stop_stream()
        
        # Config'i güncelle
        camera.config = config
        self.configs[config.id] = config
        
        return True
    
    def get_camera(self, camera_id: int) -> Optional[CameraStream]:
        """Kamera stream'ini al"""
        return self.cameras.get(camera_id)
    
    def get_all_cameras(self) -> Dict[int, CameraConfig]:
        """Tüm kamera konfigürasyonlarını al"""
        return self.configs.copy()
    
    def get_camera_status(self, camera_id: int) -> Optional[CameraStatus]:
        """Kamera durumunu al"""
        if camera_id not in self.cameras:
            return None
        
        camera = self.cameras[camera_id]
        config = self.configs[camera_id]
        
        return CameraStatus(
            id=config.id,
            name=config.name,
            connected=camera.is_connected,
            live_view_active=config.live_view_active,
            last_analysis=None,  # Bu AI processor tarafından güncellenecek
            total_alerts=0
        )
    
    def cleanup(self):
        """Tüm kaynakları temizle"""
        for camera_id in list(self.cameras.keys()):
            self.remove_camera(camera_id)
