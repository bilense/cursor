"""
Endüstriyel AI Kamera Sistemi - Konfigürasyon Ayarları
"""
import os
from dataclasses import dataclass
from typing import List, Dict, Any
import yaml

@dataclass
class CameraConfig:
    """Kamera konfigürasyonu"""
    id: int
    name: str
    rtsp_url: str
    enabled: bool = True
    roi: Dict[str, int] = None  # {"x": 0, "y": 0, "width": 640, "height": 480}
    
    def __post_init__(self):
        if self.roi is None:
            self.roi = {"x": 0, "y": 0, "width": 640, "height": 480}

@dataclass
class AIConfig:
    """AI Model konfigürasyonu"""
    detection_model: str = "yolov8n.pt"
    classification_model: str = "resnet50"
    anomaly_threshold: float = 0.7
    confidence_threshold: float = 0.5
    use_cuda: bool = True
    device: str = "cuda:0"

@dataclass
class SystemConfig:
    """Sistem konfigürasyonu"""
    max_cameras: int = 4
    cycle_time: int = 5  # saniye
    screenshot_path: str = "data/screenshots"
    log_path: str = "data/logs"
    model_path: str = "models"
    
class Settings:
    """Ana ayarlar sınıfı"""
    
    def __init__(self, config_file: str = "config.yaml"):
        self.config_file = config_file
        self.cameras: List[CameraConfig] = []
        self.ai_config = AIConfig()
        self.system_config = SystemConfig()
        self.load_config()
    
    def load_config(self):
        """Konfigürasyon dosyasını yükle"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
                
            # Kamera ayarlarını yükle
            if 'cameras' in config_data:
                self.cameras = [
                    CameraConfig(**camera_data) 
                    for camera_data in config_data['cameras']
                ]
            
            # AI ayarlarını yükle
            if 'ai' in config_data:
                ai_data = config_data['ai']
                self.ai_config = AIConfig(**ai_data)
            
            # Sistem ayarlarını yükle
            if 'system' in config_data:
                system_data = config_data['system']
                self.system_config = SystemConfig(**system_data)
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """Varsayılan konfigürasyon oluştur"""
        self.cameras = [
            CameraConfig(
                id=1,
                name="Kamera 1",
                rtsp_url="rtsp://192.168.1.100:554/stream1",
                enabled=False
            )
        ]
        self.save_config()
    
    def save_config(self):
        """Konfigürasyonu dosyaya kaydet"""
        config_data = {
            'cameras': [
                {
                    'id': camera.id,
                    'name': camera.name,
                    'rtsp_url': camera.rtsp_url,
                    'enabled': camera.enabled,
                    'roi': camera.roi
                }
                for camera in self.cameras
            ],
            'ai': {
                'detection_model': self.ai_config.detection_model,
                'classification_model': self.ai_config.classification_model,
                'anomaly_threshold': self.ai_config.anomaly_threshold,
                'confidence_threshold': self.ai_config.confidence_threshold,
                'use_cuda': self.ai_config.use_cuda,
                'device': self.ai_config.device
            },
            'system': {
                'max_cameras': self.system_config.max_cameras,
                'cycle_time': self.system_config.cycle_time,
                'screenshot_path': self.system_config.screenshot_path,
                'log_path': self.system_config.log_path,
                'model_path': self.system_config.model_path
            }
        }
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
    
    def add_camera(self, name: str, rtsp_url: str) -> bool:
        """Yeni kamera ekle"""
        if len(self.cameras) >= self.system_config.max_cameras:
            return False
        
        new_id = max([cam.id for cam in self.cameras], default=0) + 1
        new_camera = CameraConfig(
            id=new_id,
            name=name,
            rtsp_url=rtsp_url,
            enabled=True
        )
        self.cameras.append(new_camera)
        self.save_config()
        return True
    
    def remove_camera(self, camera_id: int) -> bool:
        """Kamera sil"""
        self.cameras = [cam for cam in self.cameras if cam.id != camera_id]
        self.save_config()
        return True
    
    def update_camera_roi(self, camera_id: int, roi: Dict[str, int]) -> bool:
        """Kamera ROI güncelle"""
        for camera in self.cameras:
            if camera.id == camera_id:
                camera.roi = roi
                self.save_config()
                return True
        return False
    
    def get_enabled_cameras(self) -> List[CameraConfig]:
        """Aktif kameraları getir"""
        return [cam for cam in self.cameras if cam.enabled]