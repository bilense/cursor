"""
RTSP Kamera Yönetim Modülü
4 kameraya kadar RTSP bağlantısı ve görüntü yakalama
"""

import cv2
import numpy as np
import logging
import threading
import time
from typing import Dict, Optional, Tuple, List
from queue import Queue, Empty

class CameraManager:
    def __init__(self, config: dict):
        """Kamera yöneticisi başlatıcı"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.cameras = {}
        self.camera_threads = {}
        self.frame_queues = {}
        self.roi_settings = {}
        self.running = False
        
        # Kamera ayarlarını yükle
        self.load_camera_settings()
    
    def load_camera_settings(self):
        """Kamera ayarlarını konfigürasyondan yükle"""
        for camera_id, settings in self.config['cameras'].items():
            if settings['enabled']:
                self.roi_settings[camera_id] = settings['roi']
                self.frame_queues[camera_id] = Queue(maxsize=5)  # Buffer boyutu
    
    def initialize_cameras(self) -> bool:
        """Tüm kameraları başlat"""
        success_count = 0
        
        for camera_id, settings in self.config['cameras'].items():
            if settings['enabled']:
                if self.initialize_single_camera(camera_id, settings):
                    success_count += 1
                else:
                    self.logger.error(f"Kamera {camera_id} başlatılamadı!")
        
        if success_count == 0:
            self.logger.error("Hiçbir kamera başlatılamadı!")
            return False
        
        self.running = True
        self.logger.info(f"{success_count} kamera başarıyla başlatıldı")
        return True
    
    def initialize_single_camera(self, camera_id: str, settings: dict) -> bool:
        """Tek bir kamerayı başlat"""
        try:
            rtsp_url = settings['rtsp_url']
            
            # OpenCV VideoCapture oluştur
            cap = cv2.VideoCapture(rtsp_url)
            
            # RTSP ayarları
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Buffer boyutunu küçült
            cap.set(cv2.CAP_PROP_FPS, 30)  # FPS ayarla
            
            # Bağlantıyı test et
            ret, frame = cap.read()
            if not ret:
                cap.release()
                return False
            
            self.cameras[camera_id] = cap
            
            # Kamera thread'ini başlat
            thread = threading.Thread(
                target=self._camera_capture_loop,
                args=(camera_id,),
                daemon=True
            )
            thread.start()
            self.camera_threads[camera_id] = thread
            
            self.logger.info(f"Kamera {camera_id} başarıyla başlatıldı")
            return True
            
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} başlatma hatası: {e}")
            return False
    
    def _camera_capture_loop(self, camera_id: str):
        """Kamera yakalama döngüsü (thread içinde çalışır)"""
        cap = self.cameras[camera_id]
        frame_queue = self.frame_queues[camera_id]
        
        while self.running:
            try:
                ret, frame = cap.read()
                if ret:
                    # Queue'ya frame ekle (eski frame'leri temizle)
                    if not frame_queue.full():
                        frame_queue.put(frame)
                    else:
                        try:
                            frame_queue.get_nowait()  # Eski frame'i çıkar
                            frame_queue.put(frame)    # Yeni frame'i ekle
                        except Empty:
                            pass
                else:
                    self.logger.warning(f"Kamera {camera_id} frame okuma hatası")
                    time.sleep(0.1)
                    
            except Exception as e:
                self.logger.error(f"Kamera {camera_id} yakalama hatası: {e}")
                time.sleep(1)
    
    def capture_frames(self) -> Dict[str, Optional[np.ndarray]]:
        """Tüm kameralardan frame yakala"""
        frames = {}
        
        for camera_id in self.cameras.keys():
            frames[camera_id] = self.get_latest_frame(camera_id)
        
        return frames
    
    def get_latest_frame(self, camera_id: str) -> Optional[np.ndarray]:
        """Belirli bir kameradan en son frame'i al"""
        if camera_id not in self.frame_queues:
            return None
        
        try:
            frame = self.frame_queues[camera_id].get_nowait()
            return frame
        except Empty:
            return None
    
    def apply_roi(self, camera_id: str, frame: np.ndarray) -> np.ndarray:
        """ROI (Region of Interest) uygula"""
        if camera_id not in self.roi_settings:
            return frame
        
        roi = self.roi_settings[camera_id]
        x, y, w, h = roi
        
        # ROI sınırlarını kontrol et
        h, w_total = frame.shape[:2]
        x = max(0, min(x, w_total - 1))
        y = max(0, min(y, h - 1))
        w = min(w, w_total - x)
        h = min(h, h - y)
        
        return frame[y:y+h, x:x+w]
    
    def set_roi(self, camera_id: str, roi: List[int]):
        """Kamera ROI ayarını güncelle"""
        if camera_id in self.roi_settings:
            self.roi_settings[camera_id] = roi
            self.logger.info(f"Kamera {camera_id} ROI güncellendi: {roi}")
    
    def get_camera_info(self, camera_id: str) -> dict:
        """Kamera bilgilerini al"""
        if camera_id not in self.cameras:
            return {}
        
        cap = self.cameras[camera_id]
        return {
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'roi': self.roi_settings.get(camera_id, [0, 0, 0, 0])
        }
    
    def enable_camera(self, camera_id: str) -> bool:
        """Kamerayı etkinleştir"""
        if camera_id in self.cameras:
            return True
        
        if camera_id in self.config['cameras']:
            settings = self.config['cameras'][camera_id]
            return self.initialize_single_camera(camera_id, settings)
        
        return False
    
    def disable_camera(self, camera_id: str):
        """Kamerayı devre dışı bırak"""
        if camera_id in self.cameras:
            self.cameras[camera_id].release()
            del self.cameras[camera_id]
            
        if camera_id in self.camera_threads:
            del self.camera_threads[camera_id]
            
        if camera_id in self.frame_queues:
            del self.frame_queues[camera_id]
    
    def stop_all_cameras(self):
        """Tüm kameraları durdur"""
        self.running = False
        
        for camera_id, cap in self.cameras.items():
            cap.release()
            self.logger.info(f"Kamera {camera_id} durduruldu")
        
        self.cameras.clear()
        self.camera_threads.clear()
        self.frame_queues.clear()
    
    def get_active_cameras(self) -> List[str]:
        """Aktif kamera listesini al"""
        return list(self.cameras.keys())
    
    def is_camera_active(self, camera_id: str) -> bool:
        """Kameranın aktif olup olmadığını kontrol et"""
        return camera_id in self.cameras and self.cameras[camera_id].isOpened()