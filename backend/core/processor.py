"""
Ana işleme modülü - Cycle time yönetimi, screenshot, analiz
"""
import cv2
import threading
import time
import logging
from typing import Dict, Optional, List
from datetime import datetime
from pathlib import Path

from backend.models.camera import CameraConfig, DetectionResult
from backend.core.camera_manager import CameraManager
from backend.core.ai_processor import AIProcessor
from backend.config import SCREENSHOTS_DIR

logger = logging.getLogger(__name__)


class CameraProcessor:
    """Kamera işleme ve analiz yöneticisi"""
    
    def __init__(self, camera_manager: CameraManager, ai_processor: AIProcessor):
        self.camera_manager = camera_manager
        self.ai_processor = ai_processor
        self._processing_threads: Dict[int, threading.Thread] = {}
        self._stop_flags: Dict[int, threading.Event] = {}
        self._latest_results: Dict[int, DetectionResult] = {}
        self._alert_history: Dict[int, List[DetectionResult]] = {}
        
    def start_processing(self, camera_id: int):
        """Belirli bir kamera için işleme başlat"""
        if camera_id in self._processing_threads:
            logger.warning(f"Kamera {camera_id} zaten işleniyor")
            return
        
        config = self.camera_manager.configs.get(camera_id)
        if not config or not config.enabled:
            logger.warning(f"Kamera {camera_id} bulunamadı veya devre dışı")
            return
        
        stop_flag = threading.Event()
        self._stop_flags[camera_id] = stop_flag
        
        thread = threading.Thread(
            target=self._processing_loop,
            args=(camera_id, stop_flag),
            daemon=True
        )
        self._processing_threads[camera_id] = thread
        thread.start()
        
        logger.info(f"Kamera {camera_id} için işleme başlatıldı (Cycle: {config.cycle_time}s)")
    
    def stop_processing(self, camera_id: int):
        """Belirli bir kamera için işleme durdur"""
        if camera_id in self._stop_flags:
            self._stop_flags[camera_id].set()
        
        if camera_id in self._processing_threads:
            thread = self._processing_threads[camera_id]
            thread.join(timeout=5)
            del self._processing_threads[camera_id]
            del self._stop_flags[camera_id]
            
        logger.info(f"Kamera {camera_id} işleme durduruldu")
    
    def _processing_loop(self, camera_id: int, stop_flag: threading.Event):
        """İşleme döngüsü (cycle time ile)"""
        while not stop_flag.is_set():
            try:
                config = self.camera_manager.configs.get(camera_id)
                if not config or not config.enabled:
                    break
                
                camera = self.camera_manager.get_camera(camera_id)
                if not camera:
                    logger.error(f"Kamera {camera_id} bulunamadı")
                    break
                
                # Frame yakala
                frame = camera.capture_frame()
                if frame is None:
                    logger.warning(f"Kamera {camera_id} frame alınamadı")
                    time.sleep(1)
                    continue
                
                # AI analizi yap
                result = self.ai_processor.process_frame(
                    camera_id=camera_id,
                    frame=frame,
                    task_type=config.ai_task,
                    roi=config.roi,
                    target_classes=config.target_classes
                )
                
                # Screenshot kaydet (eğer alert varsa veya her durumda)
                if result.alert_triggered or True:  # Her zaman kaydet
                    screenshot_path = self._save_screenshot(camera_id, frame, result)
                    result.screenshot_path = screenshot_path
                    
                    # Tespit edilen nesneleri çiz
                    annotated_frame = self.ai_processor.draw_detections(
                        frame, result.detections, config.ai_task
                    )
                    # Annotated görüntüyü de kaydet
                    annotated_path = screenshot_path.replace('.jpg', '_annotated.jpg')
                    cv2.imwrite(annotated_path, annotated_frame)
                
                # Sonucu kaydet
                self._latest_results[camera_id] = result
                
                # Alert varsa kaydet
                if result.alert_triggered and config.alert_enabled:
                    if camera_id not in self._alert_history:
                        self._alert_history[camera_id] = []
                    self._alert_history[camera_id].append(result)
                    logger.info(f"Kamera {camera_id} - ALERT: {result.alert_message}")
                
                # Cycle time kadar bekle
                time.sleep(config.cycle_time)
                
            except Exception as e:
                logger.error(f"İşleme döngüsü hatası (Kamera {camera_id}): {e}")
                time.sleep(5)
    
    def _save_screenshot(self, camera_id: int, frame, result: DetectionResult) -> str:
        """Screenshot kaydet"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"camera_{camera_id}_{timestamp}.jpg"
        filepath = SCREENSHOTS_DIR / filename
        
        cv2.imwrite(str(filepath), frame)
        logger.debug(f"Screenshot kaydedildi: {filepath}")
        
        return str(filepath)
    
    def get_latest_result(self, camera_id: int) -> Optional[DetectionResult]:
        """Son analiz sonucunu al"""
        return self._latest_results.get(camera_id)
    
    def get_alert_history(self, camera_id: int, limit: int = 50) -> List[DetectionResult]:
        """Alert geçmişini al"""
        if camera_id not in self._alert_history:
            return []
        return self._alert_history[camera_id][-limit:]
    
    def clear_alert_history(self, camera_id: int):
        """Alert geçmişini temizle"""
        if camera_id in self._alert_history:
            self._alert_history[camera_id] = []
    
    def set_baseline(self, camera_id: int):
        """Anomali tespiti için baseline ayarla"""
        camera = self.camera_manager.get_camera(camera_id)
        if camera:
            frame = camera.capture_frame()
            if frame is not None:
                config = self.camera_manager.configs.get(camera_id)
                self.ai_processor.set_baseline(camera_id, frame, config.roi if config else None)
                logger.info(f"Kamera {camera_id} için baseline ayarlandı")
                return True
        return False
    
    def restart_processing(self, camera_id: int):
        """İşlemeyi yeniden başlat"""
        self.stop_processing(camera_id)
        time.sleep(0.5)
        self.start_processing(camera_id)
    
    def cleanup(self):
        """Tüm işlemleri temizle"""
        camera_ids = list(self._processing_threads.keys())
        for camera_id in camera_ids:
            self.stop_processing(camera_id)
