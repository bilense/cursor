#!/usr/bin/env python3
"""
Endüstriyel AI Kamera Sistemi
Nesne tespiti, anomali tespiti ve sınıflandırma yapabilen RTSP kamera sistemi
"""

import sys
import os
import yaml
import logging
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from src.camera_manager import CameraManager
from src.ai_processor import AIProcessor
from src.gui.main_window import MainWindow
from src.notification_system import NotificationSystem

class IndustrialAICameraSystem:
    def __init__(self, config_path="config.yaml"):
        """Ana sistem sınıfı"""
        self.config_path = config_path
        self.config = self.load_config()
        self.setup_logging()
        
        # Bileşenleri başlat
        self.camera_manager = CameraManager(self.config)
        self.ai_processor = AIProcessor(self.config)
        self.notification_system = NotificationSystem(self.config)
        
        # GUI
        self.app = QApplication(sys.argv)
        self.main_window = MainWindow(self)
        
        # Timer ayarları
        self.cycle_timer = QTimer()
        self.cycle_timer.timeout.connect(self.process_cycle)
        
    def load_config(self):
        """Konfigürasyon dosyasını yükle"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            logging.error(f"Konfigürasyon dosyası bulunamadı: {self.config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            logging.error(f"Konfigürasyon dosyası hatası: {e}")
            sys.exit(1)
    
    def setup_logging(self):
        """Logging ayarlarını yapılandır"""
        log_level = getattr(logging, self.config['system']['log_level'].upper())
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('ai_camera_system.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def start_system(self):
        """Sistemi başlat"""
        self.logger.info("Endüstriyel AI Kamera Sistemi başlatılıyor...")
        
        # Kameraları başlat
        if not self.camera_manager.initialize_cameras():
            self.logger.error("Kamera başlatma hatası!")
            return False
        
        # AI modellerini yükle
        if not self.ai_processor.load_models():
            self.logger.error("AI model yükleme hatası!")
            return False
        
        # Cycle timer'ı başlat
        cycle_time = self.config['system']['cycle_time'] * 1000  # ms'ye çevir
        self.cycle_timer.start(cycle_time)
        
        self.logger.info("Sistem başarıyla başlatıldı!")
        return True
    
    def process_cycle(self):
        """Her cycle'da çalışacak ana işlem"""
        try:
            # Aktif kameralardan görüntü al
            frames = self.camera_manager.capture_frames()
            
            for camera_id, frame in frames.items():
                if frame is not None:
                    # ROI uygula
                    roi_frame = self.camera_manager.apply_roi(camera_id, frame)
                    
                    # AI işlemleri
                    detections = self.ai_processor.process_frame(roi_frame, camera_id)
                    
                    # Sonuçları işle
                    if detections:
                        self.handle_detections(camera_id, detections)
                        
        except Exception as e:
            self.logger.error(f"Cycle işleme hatası: {e}")
    
    def handle_detections(self, camera_id, detections):
        """Tespit sonuçlarını işle"""
        for detection in detections:
            self.logger.info(f"Kamera {camera_id}: {detection}")
            
            # Bildirim gönder
            if self.config['notifications']['enabled']:
                self.notification_system.send_notification(
                    camera_id, detection
                )
    
    def run(self):
        """Ana döngüyü başlat"""
        if self.start_system():
            self.main_window.show()
            return self.app.exec_()
        else:
            return 1

if __name__ == "__main__":
    system = IndustrialAICameraSystem()
    sys.exit(system.run())