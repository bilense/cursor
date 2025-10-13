"""
Konfigürasyon Yönetim Modülü
Sistem ayarlarını yönetir ve kaydeder
"""

import yaml
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime

class ConfigManager:
    def __init__(self, config_path: str = "config.yaml"):
        """Konfigürasyon yöneticisi başlatıcı"""
        self.config_path = config_path
        self.logger = logging.getLogger(__name__)
        self.config = self.load_config()
        self.backup_dir = "config_backups"
        self.create_backup_dir()
    
    def create_backup_dir(self):
        """Backup dizinini oluştur"""
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
    
    def load_config(self) -> Dict[str, Any]:
        """Konfigürasyon dosyasını yükle"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as file:
                    config = yaml.safe_load(file)
                    self.logger.info(f"Konfigürasyon yüklendi: {self.config_path}")
                    return config
            else:
                self.logger.warning(f"Konfigürasyon dosyası bulunamadı: {self.config_path}")
                return self.get_default_config()
        except yaml.YAMLError as e:
            self.logger.error(f"Konfigürasyon dosyası hatası: {e}")
            return self.get_default_config()
        except Exception as e:
            self.logger.error(f"Konfigürasyon yükleme hatası: {e}")
            return self.get_default_config()
    
    def save_config(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Konfigürasyon dosyasını kaydet"""
        try:
            if config is None:
                config = self.config
            
            # Backup oluştur
            self.create_backup()
            
            # Konfigürasyonu kaydet
            with open(self.config_path, 'w', encoding='utf-8') as file:
                yaml.dump(config, file, default_flow_style=False, allow_unicode=True, indent=2)
            
            self.config = config
            self.logger.info(f"Konfigürasyon kaydedildi: {self.config_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Konfigürasyon kaydetme hatası: {e}")
            return False
    
    def create_backup(self):
        """Konfigürasyon backup'ı oluştur"""
        try:
            if os.path.exists(self.config_path):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_filename = f"config_backup_{timestamp}.yaml"
                backup_path = os.path.join(self.backup_dir, backup_filename)
                
                with open(self.config_path, 'r', encoding='utf-8') as src:
                    with open(backup_path, 'w', encoding='utf-8') as dst:
                        dst.write(src.read())
                
                self.logger.info(f"Backup oluşturuldu: {backup_path}")
                
                # Eski backup'ları temizle (son 10'u sakla)
                self.cleanup_old_backups()
                
        except Exception as e:
            self.logger.error(f"Backup oluşturma hatası: {e}")
    
    def cleanup_old_backups(self, keep_count: int = 10):
        """Eski backup'ları temizle"""
        try:
            backup_files = []
            for filename in os.listdir(self.backup_dir):
                if filename.startswith("config_backup_") and filename.endswith(".yaml"):
                    filepath = os.path.join(self.backup_dir, filename)
                    backup_files.append((filepath, os.path.getmtime(filepath)))
            
            # Tarihe göre sırala (en yeni önce)
            backup_files.sort(key=lambda x: x[1], reverse=True)
            
            # Fazla olanları sil
            for filepath, _ in backup_files[keep_count:]:
                os.remove(filepath)
                self.logger.info(f"Eski backup silindi: {filepath}")
                
        except Exception as e:
            self.logger.error(f"Backup temizleme hatası: {e}")
    
    def get_default_config(self) -> Dict[str, Any]:
        """Varsayılan konfigürasyonu al"""
        return {
            'cameras': {
                'camera_1': {
                    'rtsp_url': 'rtsp://admin:password@192.168.1.100:554/stream1',
                    'enabled': True,
                    'roi': [100, 100, 400, 300]
                },
                'camera_2': {
                    'rtsp_url': 'rtsp://admin:password@192.168.1.101:554/stream1',
                    'enabled': False,
                    'roi': [50, 50, 300, 200]
                },
                'camera_3': {
                    'rtsp_url': 'rtsp://admin:password@192.168.1.102:554/stream1',
                    'enabled': False,
                    'roi': [0, 0, 200, 150]
                },
                'camera_4': {
                    'rtsp_url': 'rtsp://admin:password@192.168.1.103:554/stream1',
                    'enabled': False,
                    'roi': [0, 0, 200, 150]
                }
            },
            'ai_models': {
                'object_detection': {
                    'model_path': 'yolov8n.pt',
                    'confidence_threshold': 0.5,
                    'enabled': True
                },
                'anomaly_detection': {
                    'model_path': 'anomaly_model.pkl',
                    'threshold': 0.8,
                    'enabled': True
                },
                'classification': {
                    'model_path': 'classification_model.pkl',
                    'classes': ['defective', 'normal', 'warning'],
                    'enabled': True
                }
            },
            'system': {
                'cycle_time': 5.0,
                'max_cameras': 4,
                'gpu_device': 0,
                'log_level': 'INFO',
                'save_detections': True,
                'output_directory': './detections'
            },
            'notifications': {
                'enabled': True,
                'types': ['email', 'sound', 'log'],
                'email': {
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'username': 'your_email@gmail.com',
                    'password': 'your_password',
                    'recipients': ['admin@company.com']
                }
            }
        }
    
    def update_camera_config(self, camera_id: str, settings: Dict[str, Any]) -> bool:
        """Kamera konfigürasyonunu güncelle"""
        try:
            if 'cameras' not in self.config:
                self.config['cameras'] = {}
            
            self.config['cameras'][camera_id] = settings
            self.logger.info(f"Kamera {camera_id} konfigürasyonu güncellendi")
            return True
            
        except Exception as e:
            self.logger.error(f"Kamera konfigürasyon güncelleme hatası: {e}")
            return False
    
    def update_ai_config(self, model_type: str, settings: Dict[str, Any]) -> bool:
        """AI model konfigürasyonunu güncelle"""
        try:
            if 'ai_models' not in self.config:
                self.config['ai_models'] = {}
            
            self.config['ai_models'][model_type] = settings
            self.logger.info(f"AI model {model_type} konfigürasyonu güncellendi")
            return True
            
        except Exception as e:
            self.logger.error(f"AI model konfigürasyon güncelleme hatası: {e}")
            return False
    
    def update_system_config(self, settings: Dict[str, Any]) -> bool:
        """Sistem konfigürasyonunu güncelle"""
        try:
            if 'system' not in self.config:
                self.config['system'] = {}
            
            self.config['system'].update(settings)
            self.logger.info("Sistem konfigürasyonu güncellendi")
            return True
            
        except Exception as e:
            self.logger.error(f"Sistem konfigürasyon güncelleme hatası: {e}")
            return False
    
    def update_notification_config(self, settings: Dict[str, Any]) -> bool:
        """Bildirim konfigürasyonunu güncelle"""
        try:
            if 'notifications' not in self.config:
                self.config['notifications'] = {}
            
            self.config['notifications'].update(settings)
            self.logger.info("Bildirim konfigürasyonu güncellendi")
            return True
            
        except Exception as e:
            self.logger.error(f"Bildirim konfigürasyon güncelleme hatası: {e}")
            return False
    
    def get_camera_config(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Kamera konfigürasyonunu al"""
        return self.config.get('cameras', {}).get(camera_id)
    
    def get_ai_config(self, model_type: str) -> Optional[Dict[str, Any]]:
        """AI model konfigürasyonunu al"""
        return self.config.get('ai_models', {}).get(model_type)
    
    def get_system_config(self) -> Dict[str, Any]:
        """Sistem konfigürasyonunu al"""
        return self.config.get('system', {})
    
    def get_notification_config(self) -> Dict[str, Any]:
        """Bildirim konfigürasyonunu al"""
        return self.config.get('notifications', {})
    
    def validate_config(self) -> Dict[str, bool]:
        """Konfigürasyonu doğrula"""
        validation_results = {
            'cameras_valid': True,
            'ai_models_valid': True,
            'system_valid': True,
            'notifications_valid': True
        }
        
        # Kamera konfigürasyonu doğrulama
        cameras = self.config.get('cameras', {})
        for camera_id, settings in cameras.items():
            required_fields = ['rtsp_url', 'enabled', 'roi']
            for field in required_fields:
                if field not in settings:
                    validation_results['cameras_valid'] = False
                    self.logger.error(f"Kamera {camera_id} eksik alan: {field}")
        
        # AI modelleri doğrulama
        ai_models = self.config.get('ai_models', {})
        for model_type, settings in ai_models.items():
            if 'enabled' not in settings:
                validation_results['ai_models_valid'] = False
                self.logger.error(f"AI model {model_type} eksik alan: enabled")
        
        # Sistem konfigürasyonu doğrulama
        system = self.config.get('system', {})
        required_system_fields = ['cycle_time', 'max_cameras', 'gpu_device']
        for field in required_system_fields:
            if field not in system:
                validation_results['system_valid'] = False
                self.logger.error(f"Sistem eksik alan: {field}")
        
        return validation_results
    
    def export_config(self, export_path: str) -> bool:
        """Konfigürasyonu dışa aktar"""
        try:
            with open(export_path, 'w', encoding='utf-8') as file:
                yaml.dump(self.config, file, default_flow_style=False, allow_unicode=True, indent=2)
            
            self.logger.info(f"Konfigürasyon dışa aktarıldı: {export_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Konfigürasyon dışa aktarma hatası: {e}")
            return False
    
    def import_config(self, import_path: str) -> bool:
        """Konfigürasyonu içe aktar"""
        try:
            with open(import_path, 'r', encoding='utf-8') as file:
                imported_config = yaml.safe_load(file)
            
            # Konfigürasyonu doğrula
            temp_manager = ConfigManager()
            temp_manager.config = imported_config
            validation_results = temp_manager.validate_config()
            
            if all(validation_results.values()):
                self.config = imported_config
                self.logger.info(f"Konfigürasyon içe aktarıldı: {import_path}")
                return True
            else:
                self.logger.error("İçe aktarılan konfigürasyon geçersiz")
                return False
                
        except Exception as e:
            self.logger.error(f"Konfigürasyon içe aktarma hatası: {e}")
            return False
    
    def reset_to_default(self) -> bool:
        """Konfigürasyonu varsayılana sıfırla"""
        try:
            self.config = self.get_default_config()
            self.logger.info("Konfigürasyon varsayılana sıfırlandı")
            return True
            
        except Exception as e:
            self.logger.error(f"Konfigürasyon sıfırlama hatası: {e}")
            return False