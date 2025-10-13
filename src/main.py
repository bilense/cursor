"""
Endüstriyel AI Kamera Sistemi - Ana Uygulama
"""
import sys
import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import numpy as np

# PyQt5 imports
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QObject, pyqtSignal

# Proje modülleri
from src.config.settings import Settings
from src.camera.rtsp_handler import RTSPCameraManager
from src.ai.models import AIProcessor
from src.utils.roi_manager import ROIManager
from src.utils.notification_system import NotificationManager, create_default_rules
from src.utils.cycle_manager import CycleManager, create_default_tasks
from src.gui.main_window import MainWindow

class ApplicationController(QObject):
    """Ana uygulama kontrolcüsü"""
    
    # Sinyaller
    notification_received = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        
        # Konfigürasyon
        self.settings = Settings()
        
        # Ana bileşenler
        self.camera_manager = None
        self.ai_processor = None
        self.roi_manager = None
        self.notification_manager = None
        self.cycle_manager = None
        
        # GUI
        self.main_window = None
        
        # Başlatma
        self.initialize_components()
        self.setup_logging()
        
    def setup_logging(self):
        """Logging kurulumu"""
        os.makedirs("data/logs", exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('data/logs/application.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        self.logger.info("Uygulama başlatıldı")
    
    def initialize_components(self):
        """Ana bileşenleri başlat"""
        try:
            # Kamera yöneticisi
            self.camera_manager = RTSPCameraManager()
            
            # AI işlemci
            self.ai_processor = AIProcessor(self.settings)
            
            # ROI yöneticisi
            self.roi_manager = ROIManager()
            
            # Bildirim yöneticisi
            self.notification_manager = NotificationManager()
            create_default_rules(self.notification_manager)
            
            # Cycle yöneticisi
            self.cycle_manager = CycleManager(
                self.camera_manager,
                self.ai_processor,
                self.notification_manager,
                self.settings.system_config.screenshot_path
            )
            
            # Kameraları yükle
            self.load_cameras()
            
            # Varsayılan görevleri oluştur
            create_default_tasks(self.cycle_manager, self.settings.cameras)
            
            # Cycle süresini ayarla
            self.cycle_manager.set_cycle_time(self.settings.system_config.cycle_time)
            
            self.logger.info("Tüm bileşenler başarıyla başlatıldı")
            
        except Exception as e:
            self.logger.error(f"Bileşen başlatma hatası: {e}")
            raise
    
    def load_cameras(self):
        """Kameraları yükle"""
        for camera_config in self.settings.cameras:
            success = self.camera_manager.add_camera(
                camera_config.id,
                camera_config.name,
                camera_config.rtsp_url
            )
            
            if success:
                # ROI ayarla
                if camera_config.roi:
                    self.roi_manager.set_camera_roi(camera_config.id, camera_config.roi)
                
                self.logger.info(f"Kamera yüklendi: {camera_config.name}")
            else:
                self.logger.warning(f"Kamera yüklenemedi: {camera_config.name}")
    
    def create_gui(self):
        """GUI oluştur"""
        self.main_window = MainWindow(self)
        
        # Bildirim bağlantısı
        self.notification_manager.add_notification_callback(
            "gui", self.main_window.add_notification
        )
        
        return self.main_window
    
    # Kamera kontrol metodları
    def connect_camera(self, camera_id: int) -> bool:
        """Kameraya bağlan"""
        try:
            success = self.camera_manager.connect_camera(camera_id)
            if success:
                self.logger.info(f"Kamera {camera_id} bağlandı")
                self.notification_manager.create_system_notification(
                    f"Kamera {camera_id} Bağlandı",
                    "Kamera başarıyla bağlandı"
                )
            else:
                self.logger.warning(f"Kamera {camera_id} bağlanamadı")
                self.notification_manager.create_system_notification(
                    f"Kamera {camera_id} Bağlantı Hatası",
                    "Kamera bağlantısı başarısız"
                )
            return success
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} bağlantı hatası: {e}")
            return False
    
    def disconnect_camera(self, camera_id: int) -> bool:
        """Kamera bağlantısını kes"""
        try:
            success = self.camera_manager.disconnect_camera(camera_id)
            if success:
                self.logger.info(f"Kamera {camera_id} bağlantısı kesildi")
            return success
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} bağlantı kesme hatası: {e}")
            return False
    
    def start_camera_stream(self, camera_id: int) -> bool:
        """Kamera akışını başlat"""
        try:
            success = self.camera_manager.start_camera_stream(camera_id)
            if success:
                self.logger.info(f"Kamera {camera_id} akışı başlatıldı")
            return success
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} akış başlatma hatası: {e}")
            return False
    
    def stop_camera_stream(self, camera_id: int) -> bool:
        """Kamera akışını durdur"""
        try:
            success = self.camera_manager.stop_camera_stream(camera_id)
            if success:
                self.logger.info(f"Kamera {camera_id} akışı durduruldu")
            return success
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} akış durdurma hatası: {e}")
            return False
    
    def get_camera_frame(self, camera_id: int) -> Optional[np.ndarray]:
        """Kamera frame'ini getir"""
        return self.camera_manager.get_camera_frame(camera_id)
    
    def get_camera_info(self) -> Dict[int, Dict[str, Any]]:
        """Kamera bilgilerini getir"""
        return self.camera_manager.get_all_camera_info()
    
    def capture_screenshot(self, camera_id: int) -> bool:
        """Ekran görüntüsü al"""
        try:
            frame = self.camera_manager.capture_screenshot(
                camera_id, self.settings.system_config.screenshot_path
            )
            if frame is not None:
                self.logger.info(f"Kamera {camera_id} ekran görüntüsü alındı")
                self.notification_manager.create_system_notification(
                    f"Ekran Görüntüsü Alındı",
                    f"Kamera {camera_id} ekran görüntüsü kaydedildi"
                )
                return True
            return False
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} ekran görüntüsü hatası: {e}")
            return False
    
    # ROI kontrol metodları
    def set_camera_roi(self, camera_id: int, roi: Dict[str, int]) -> bool:
        """Kamera ROI'sini ayarla"""
        try:
            self.roi_manager.set_camera_roi(camera_id, roi)
            
            # Konfigürasyonu güncelle
            self.settings.update_camera_roi(camera_id, roi)
            
            self.logger.info(f"Kamera {camera_id} ROI ayarlandı: {roi}")
            return True
        except Exception as e:
            self.logger.error(f"Kamera {camera_id} ROI ayarlama hatası: {e}")
            return False
    
    def get_camera_roi(self, camera_id: int) -> Optional[Dict[str, int]]:
        """Kamera ROI'sini getir"""
        return self.roi_manager.get_camera_roi(camera_id)
    
    # Cycle kontrol metodları
    def start_cycle(self) -> bool:
        """Cycle'ı başlat"""
        try:
            return self.cycle_manager.start_cycle()
        except Exception as e:
            self.logger.error(f"Cycle başlatma hatası: {e}")
            return False
    
    def stop_cycle(self) -> bool:
        """Cycle'ı durdur"""
        try:
            return self.cycle_manager.stop_cycle()
        except Exception as e:
            self.logger.error(f"Cycle durdurma hatası: {e}")
            return False
    
    def set_cycle_time(self, cycle_time: int):
        """Cycle süresini ayarla"""
        try:
            self.cycle_manager.set_cycle_time(cycle_time)
            self.settings.system_config.cycle_time = cycle_time
            self.settings.save_config()
        except Exception as e:
            self.logger.error(f"Cycle süresi ayarlama hatası: {e}")
    
    def execute_manual_cycle(self) -> Dict[str, Any]:
        """Manuel cycle çalıştır"""
        try:
            return self.cycle_manager.execute_manual_cycle()
        except Exception as e:
            self.logger.error(f"Manuel cycle hatası: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_cycle_status(self) -> Dict[str, Any]:
        """Cycle durumunu getir"""
        try:
            return self.cycle_manager.get_cycle_status()
        except Exception as e:
            self.logger.error(f"Cycle durum getirme hatası: {e}")
            return {}
    
    # AI kontrol metodları
    def process_image_manual(self, camera_id: int, task_type: str = "detection") -> Dict[str, Any]:
        """Manuel görüntü işleme"""
        try:
            frame = self.get_camera_frame(camera_id)
            if frame is None:
                return {'error': 'Kamera frame alınamadı'}
            
            roi = self.get_camera_roi(camera_id)
            result = self.ai_processor.process_image(frame, roi, task_type)
            
            # Bildirimleri işle
            self.notification_manager.process_ai_result(camera_id, result)
            
            return result
        except Exception as e:
            self.logger.error(f"Manuel görüntü işleme hatası: {e}")
            return {'error': str(e)}
    
    def shutdown(self):
        """Uygulamayı kapat"""
        try:
            self.logger.info("Uygulama kapatılıyor...")
            
            # Cycle'ı durdur
            if self.cycle_manager:
                self.cycle_manager.stop_cycle()
            
            # Kameraları kapat
            if self.camera_manager:
                self.camera_manager.disconnect_all()
            
            # Bildirim sistemini kapat
            if self.notification_manager:
                self.notification_manager.stop_cleanup_thread()
            
            # Konfigürasyonu kaydet
            self.settings.save_config()
            
            self.logger.info("Uygulama başarıyla kapatıldı")
            
        except Exception as e:
            self.logger.error(f"Kapatma hatası: {e}")

def main():
    """Ana fonksiyon"""
    try:
        # QApplication oluştur
        app = QApplication(sys.argv)
        app.setApplicationName("Endüstriyel AI Kamera Sistemi")
        app.setApplicationVersion("1.0.0")
        
        # Uygulama kontrolcüsü
        controller = ApplicationController()
        
        # GUI oluştur ve göster
        main_window = controller.create_gui()
        main_window.show()
        
        # Başlangıç bildirimi
        controller.notification_manager.create_system_notification(
            "Sistem Başlatıldı",
            "Endüstriyel AI Kamera Sistemi hazır"
        )
        
        # Uygulamayı çalıştır
        exit_code = app.exec_()
        
        # Temizlik
        controller.shutdown()
        
        return exit_code
        
    except Exception as e:
        print(f"Uygulama başlatma hatası: {e}")
        
        # Hata mesajı göster
        if 'app' in locals():
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Critical)
            msg.setWindowTitle("Başlatma Hatası")
            msg.setText(f"Uygulama başlatılamadı:\n{str(e)}")
            msg.exec_()
        
        return 1

if __name__ == "__main__":
    sys.exit(main())