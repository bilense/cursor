"""
RTSP Kamera Bağlantı ve Yönetim Modülü
"""
import cv2
import threading
import time
from typing import Optional, Callable, Dict, Any
import numpy as np
from datetime import datetime
import os

class RTSPCamera:
    """RTSP kamera sınıfı"""
    
    def __init__(self, camera_id: int, name: str, rtsp_url: str):
        self.camera_id = camera_id
        self.name = name
        self.rtsp_url = rtsp_url
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_connected = False
        self.is_streaming = False
        self.current_frame: Optional[np.ndarray] = None
        self.frame_lock = threading.Lock()
        self.stream_thread: Optional[threading.Thread] = None
        self.frame_callbacks: Dict[str, Callable] = {}
        
    def connect(self) -> bool:
        """Kameraya bağlan"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Buffer boyutunu küçült
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            # Bağlantıyı test et
            ret, frame = self.cap.read()
            if ret and frame is not None:
                self.is_connected = True
                with self.frame_lock:
                    self.current_frame = frame
                return True
            else:
                self.disconnect()
                return False
                
        except Exception as e:
            print(f"Kamera {self.name} bağlantı hatası: {e}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        """Kamera bağlantısını kes"""
        self.stop_streaming()
        if self.cap:
            self.cap.release()
            self.cap = None
        self.is_connected = False
        with self.frame_lock:
            self.current_frame = None
    
    def start_streaming(self) -> bool:
        """Canlı görüntü akışını başlat"""
        if not self.is_connected:
            if not self.connect():
                return False
        
        if self.is_streaming:
            return True
            
        self.is_streaming = True
        self.stream_thread = threading.Thread(target=self._stream_loop, daemon=True)
        self.stream_thread.start()
        return True
    
    def stop_streaming(self):
        """Canlı görüntü akışını durdur"""
        self.is_streaming = False
        if self.stream_thread and self.stream_thread.is_alive():
            self.stream_thread.join(timeout=2.0)
    
    def _stream_loop(self):
        """Görüntü akış döngüsü"""
        while self.is_streaming and self.cap and self.cap.isOpened():
            try:
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    with self.frame_lock:
                        self.current_frame = frame.copy()
                    
                    # Callback'leri çağır
                    for callback_name, callback in self.frame_callbacks.items():
                        try:
                            callback(self.camera_id, frame.copy())
                        except Exception as e:
                            print(f"Callback {callback_name} hatası: {e}")
                else:
                    # Bağlantı koptu, yeniden bağlanmayı dene
                    print(f"Kamera {self.name} bağlantısı koptu, yeniden bağlanıyor...")
                    self.is_connected = False
                    time.sleep(2)
                    if not self.connect():
                        break
                        
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"Kamera {self.name} akış hatası: {e}")
                time.sleep(1)
    
    def get_current_frame(self) -> Optional[np.ndarray]:
        """Güncel frame'i getir"""
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None
    
    def capture_screenshot(self, save_path: str = None) -> Optional[np.ndarray]:
        """Ekran görüntüsü al"""
        frame = self.get_current_frame()
        if frame is None:
            return None
        
        if save_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"camera_{self.camera_id}_{timestamp}.jpg"
            full_path = os.path.join(save_path, filename)
            os.makedirs(save_path, exist_ok=True)
            cv2.imwrite(full_path, frame)
        
        return frame
    
    def add_frame_callback(self, name: str, callback: Callable):
        """Frame callback ekle"""
        self.frame_callbacks[name] = callback
    
    def remove_frame_callback(self, name: str):
        """Frame callback kaldır"""
        if name in self.frame_callbacks:
            del self.frame_callbacks[name]
    
    def get_camera_info(self) -> Dict[str, Any]:
        """Kamera bilgilerini getir"""
        info = {
            'id': self.camera_id,
            'name': self.name,
            'rtsp_url': self.rtsp_url,
            'is_connected': self.is_connected,
            'is_streaming': self.is_streaming
        }
        
        if self.cap and self.is_connected:
            info.update({
                'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'fps': self.cap.get(cv2.CAP_PROP_FPS)
            })
        
        return info

class RTSPCameraManager:
    """RTSP kamera yöneticisi"""
    
    def __init__(self):
        self.cameras: Dict[int, RTSPCamera] = {}
        self.cycle_timer: Optional[threading.Timer] = None
        self.cycle_callbacks: Dict[str, Callable] = {}
        self.cycle_time = 5  # saniye
        self.is_cycle_running = False
    
    def add_camera(self, camera_id: int, name: str, rtsp_url: str) -> bool:
        """Kamera ekle"""
        if camera_id in self.cameras:
            return False
        
        camera = RTSPCamera(camera_id, name, rtsp_url)
        self.cameras[camera_id] = camera
        return True
    
    def remove_camera(self, camera_id: int) -> bool:
        """Kamera kaldır"""
        if camera_id not in self.cameras:
            return False
        
        camera = self.cameras[camera_id]
        camera.disconnect()
        del self.cameras[camera_id]
        return True
    
    def connect_camera(self, camera_id: int) -> bool:
        """Kameraya bağlan"""
        if camera_id not in self.cameras:
            return False
        return self.cameras[camera_id].connect()
    
    def disconnect_camera(self, camera_id: int) -> bool:
        """Kamera bağlantısını kes"""
        if camera_id not in self.cameras:
            return False
        self.cameras[camera_id].disconnect()
        return True
    
    def start_camera_stream(self, camera_id: int) -> bool:
        """Kamera akışını başlat"""
        if camera_id not in self.cameras:
            return False
        return self.cameras[camera_id].start_streaming()
    
    def stop_camera_stream(self, camera_id: int) -> bool:
        """Kamera akışını durdur"""
        if camera_id not in self.cameras:
            return False
        self.cameras[camera_id].stop_streaming()
        return True
    
    def get_camera_frame(self, camera_id: int) -> Optional[np.ndarray]:
        """Kamera frame'ini getir"""
        if camera_id not in self.cameras:
            return None
        return self.cameras[camera_id].get_current_frame()
    
    def capture_screenshot(self, camera_id: int, save_path: str = None) -> Optional[np.ndarray]:
        """Kameradan ekran görüntüsü al"""
        if camera_id not in self.cameras:
            return None
        return self.cameras[camera_id].capture_screenshot(save_path)
    
    def get_all_camera_info(self) -> Dict[int, Dict[str, Any]]:
        """Tüm kamera bilgilerini getir"""
        return {
            camera_id: camera.get_camera_info() 
            for camera_id, camera in self.cameras.items()
        }
    
    def add_frame_callback(self, camera_id: int, callback_name: str, callback: Callable):
        """Kameraya frame callback ekle"""
        if camera_id in self.cameras:
            self.cameras[camera_id].add_frame_callback(callback_name, callback)
    
    def remove_frame_callback(self, camera_id: int, callback_name: str):
        """Kameradan frame callback kaldır"""
        if camera_id in self.cameras:
            self.cameras[camera_id].remove_frame_callback(callback_name)
    
    def start_cycle_capture(self, cycle_time: int = None):
        """Döngüsel görüntü alma başlat"""
        if cycle_time:
            self.cycle_time = cycle_time
        
        self.is_cycle_running = True
        self._schedule_next_cycle()
    
    def stop_cycle_capture(self):
        """Döngüsel görüntü alma durdur"""
        self.is_cycle_running = False
        if self.cycle_timer:
            self.cycle_timer.cancel()
    
    def _schedule_next_cycle(self):
        """Sonraki döngüyü planla"""
        if not self.is_cycle_running:
            return
        
        self.cycle_timer = threading.Timer(self.cycle_time, self._execute_cycle)
        self.cycle_timer.start()
    
    def _execute_cycle(self):
        """Döngü işlemini gerçekleştir"""
        # Tüm aktif kameralardan görüntü al
        for camera_id, camera in self.cameras.items():
            if camera.is_connected:
                frame = camera.get_current_frame()
                if frame is not None:
                    # Cycle callback'lerini çağır
                    for callback_name, callback in self.cycle_callbacks.items():
                        try:
                            callback(camera_id, frame.copy())
                        except Exception as e:
                            print(f"Cycle callback {callback_name} hatası: {e}")
        
        # Sonraki döngüyü planla
        self._schedule_next_cycle()
    
    def add_cycle_callback(self, name: str, callback: Callable):
        """Cycle callback ekle"""
        self.cycle_callbacks[name] = callback
    
    def remove_cycle_callback(self, name: str):
        """Cycle callback kaldır"""
        if name in self.cycle_callbacks:
            del self.cycle_callbacks[name]
    
    def disconnect_all(self):
        """Tüm kameraları kapat"""
        self.stop_cycle_capture()
        for camera in self.cameras.values():
            camera.disconnect()