"""
ROI (Region of Interest) Yönetim Modülü
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Callable
from PyQt5.QtCore import QRect, QPoint
from PyQt5.QtGui import QPainter, QPen, QColor
from PyQt5.QtWidgets import QWidget

class ROISelector:
    """ROI seçim sınıfı"""
    
    def __init__(self):
        self.roi_data: Dict[str, int] = {"x": 0, "y": 0, "width": 0, "height": 0}
        self.is_selecting = False
        self.start_point: Optional[Tuple[int, int]] = None
        self.end_point: Optional[Tuple[int, int]] = None
        self.selection_callback: Optional[Callable] = None
    
    def start_selection(self, callback: Callable = None):
        """ROI seçimini başlat"""
        self.is_selecting = True
        self.selection_callback = callback
        self.start_point = None
        self.end_point = None
    
    def mouse_press(self, x: int, y: int):
        """Mouse basma eventi"""
        if self.is_selecting:
            self.start_point = (x, y)
    
    def mouse_move(self, x: int, y: int):
        """Mouse hareket eventi"""
        if self.is_selecting and self.start_point:
            self.end_point = (x, y)
    
    def mouse_release(self, x: int, y: int):
        """Mouse bırakma eventi"""
        if self.is_selecting and self.start_point:
            self.end_point = (x, y)
            self.finalize_selection()
    
    def finalize_selection(self):
        """Seçimi tamamla"""
        if self.start_point and self.end_point:
            x1, y1 = self.start_point
            x2, y2 = self.end_point
            
            # Koordinatları düzelt
            x = min(x1, x2)
            y = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            self.roi_data = {
                "x": x,
                "y": y,
                "width": width,
                "height": height
            }
            
            self.is_selecting = False
            
            if self.selection_callback:
                self.selection_callback(self.roi_data.copy())
    
    def get_current_roi(self) -> Dict[str, int]:
        """Güncel ROI'yi getir"""
        return self.roi_data.copy()
    
    def set_roi(self, roi: Dict[str, int]):
        """ROI'yi ayarla"""
        self.roi_data = roi.copy()
    
    def draw_selection(self, image: np.ndarray) -> np.ndarray:
        """Seçim çerçevesini çiz"""
        result_image = image.copy()
        
        # Mevcut ROI'yi çiz
        if self.roi_data["width"] > 0 and self.roi_data["height"] > 0:
            x, y, w, h = self.roi_data["x"], self.roi_data["y"], self.roi_data["width"], self.roi_data["height"]
            cv2.rectangle(result_image, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(result_image, "ROI", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Aktif seçimi çiz
        if self.is_selecting and self.start_point and self.end_point:
            x1, y1 = self.start_point
            x2, y2 = self.end_point
            cv2.rectangle(result_image, (x1, y1), (x2, y2), (255, 0, 0), 2)
        
        return result_image

class ROIManager:
    """ROI yöneticisi - birden fazla kamera için ROI yönetimi"""
    
    def __init__(self):
        self.camera_rois: Dict[int, Dict[str, int]] = {}
        self.roi_selectors: Dict[int, ROISelector] = {}
    
    def get_camera_roi_selector(self, camera_id: int) -> ROISelector:
        """Kamera için ROI seçici getir"""
        if camera_id not in self.roi_selectors:
            self.roi_selectors[camera_id] = ROISelector()
        return self.roi_selectors[camera_id]
    
    def set_camera_roi(self, camera_id: int, roi: Dict[str, int]):
        """Kamera ROI'sini ayarla"""
        self.camera_rois[camera_id] = roi.copy()
        if camera_id in self.roi_selectors:
            self.roi_selectors[camera_id].set_roi(roi)
    
    def get_camera_roi(self, camera_id: int) -> Optional[Dict[str, int]]:
        """Kamera ROI'sini getir"""
        return self.camera_rois.get(camera_id)
    
    def remove_camera_roi(self, camera_id: int):
        """Kamera ROI'sini kaldır"""
        if camera_id in self.camera_rois:
            del self.camera_rois[camera_id]
        if camera_id in self.roi_selectors:
            del self.roi_selectors[camera_id]
    
    def validate_roi(self, roi: Dict[str, int], image_width: int, image_height: int) -> bool:
        """ROI'nin geçerli olup olmadığını kontrol et"""
        if not roi or roi["width"] <= 0 or roi["height"] <= 0:
            return False
        
        if roi["x"] < 0 or roi["y"] < 0:
            return False
        
        if roi["x"] + roi["width"] > image_width:
            return False
        
        if roi["y"] + roi["height"] > image_height:
            return False
        
        return True
    
    def clip_roi_to_image(self, roi: Dict[str, int], image_width: int, image_height: int) -> Dict[str, int]:
        """ROI'yi görüntü sınırlarına kırp"""
        clipped_roi = roi.copy()
        
        # Negatif koordinatları düzelt
        if clipped_roi["x"] < 0:
            clipped_roi["width"] += clipped_roi["x"]
            clipped_roi["x"] = 0
        
        if clipped_roi["y"] < 0:
            clipped_roi["height"] += clipped_roi["y"]
            clipped_roi["y"] = 0
        
        # Görüntü sınırlarını aşan kısımları kırp
        if clipped_roi["x"] + clipped_roi["width"] > image_width:
            clipped_roi["width"] = image_width - clipped_roi["x"]
        
        if clipped_roi["y"] + clipped_roi["height"] > image_height:
            clipped_roi["height"] = image_height - clipped_roi["y"]
        
        # Minimum boyut kontrolü
        if clipped_roi["width"] < 10:
            clipped_roi["width"] = 10
        if clipped_roi["height"] < 10:
            clipped_roi["height"] = 10
        
        return clipped_roi
    
    def extract_roi_from_image(self, image: np.ndarray, roi: Dict[str, int]) -> Optional[np.ndarray]:
        """Görüntüden ROI'yi çıkar"""
        if not self.validate_roi(roi, image.shape[1], image.shape[0]):
            return None
        
        x, y, w, h = roi["x"], roi["y"], roi["width"], roi["height"]
        return image[y:y+h, x:x+w]
    
    def draw_roi_on_image(self, image: np.ndarray, roi: Dict[str, int], 
                         color: Tuple[int, int, int] = (0, 255, 0), 
                         thickness: int = 2, label: str = "ROI") -> np.ndarray:
        """ROI'yi görüntü üzerine çiz"""
        result_image = image.copy()
        
        if not roi or roi["width"] <= 0 or roi["height"] <= 0:
            return result_image
        
        x, y, w, h = roi["x"], roi["y"], roi["width"], roi["height"]
        
        # ROI çerçevesini çiz
        cv2.rectangle(result_image, (x, y), (x + w, y + h), color, thickness)
        
        # Label çiz
        if label:
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
            cv2.rectangle(result_image, (x, y - label_size[1] - 10), 
                         (x + label_size[0], y), color, -1)
            cv2.putText(result_image, label, (x, y - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return result_image
    
    def get_all_camera_rois(self) -> Dict[int, Dict[str, int]]:
        """Tüm kamera ROI'lerini getir"""
        return self.camera_rois.copy()
    
    def save_rois_to_config(self, config_manager):
        """ROI'leri konfigürasyona kaydet"""
        for camera_id, roi in self.camera_rois.items():
            config_manager.update_camera_roi(camera_id, roi)

class PresetROIManager:
    """Önceden tanımlı ROI yöneticisi"""
    
    def __init__(self):
        self.presets: Dict[str, Dict[str, int]] = {}
        self.load_default_presets()
    
    def load_default_presets(self):
        """Varsayılan preset'leri yükle"""
        self.presets = {
            "Tam Ekran": {"x": 0, "y": 0, "width": 1920, "height": 1080},
            "Merkez": {"x": 480, "y": 270, "width": 960, "height": 540},
            "Sol Üst": {"x": 0, "y": 0, "width": 960, "height": 540},
            "Sağ Üst": {"x": 960, "y": 0, "width": 960, "height": 540},
            "Sol Alt": {"x": 0, "y": 540, "width": 960, "height": 540},
            "Sağ Alt": {"x": 960, "y": 540, "width": 960, "height": 540},
            "Üst Yarı": {"x": 0, "y": 0, "width": 1920, "height": 540},
            "Alt Yarı": {"x": 0, "y": 540, "width": 1920, "height": 540},
            "Sol Yarı": {"x": 0, "y": 0, "width": 960, "height": 1080},
            "Sağ Yarı": {"x": 960, "y": 0, "width": 960, "height": 1080}
        }
    
    def add_preset(self, name: str, roi: Dict[str, int]):
        """Yeni preset ekle"""
        self.presets[name] = roi.copy()
    
    def remove_preset(self, name: str) -> bool:
        """Preset sil"""
        if name in self.presets:
            del self.presets[name]
            return True
        return False
    
    def get_preset(self, name: str) -> Optional[Dict[str, int]]:
        """Preset getir"""
        return self.presets.get(name)
    
    def get_all_presets(self) -> Dict[str, Dict[str, int]]:
        """Tüm preset'leri getir"""
        return self.presets.copy()
    
    def adapt_preset_to_image(self, preset_name: str, image_width: int, image_height: int) -> Optional[Dict[str, int]]:
        """Preset'i görüntü boyutuna adapte et"""
        if preset_name not in self.presets:
            return None
        
        preset = self.presets[preset_name].copy()
        
        # Oransal olarak ölçeklendir
        if preset_name == "Tam Ekran":
            preset = {"x": 0, "y": 0, "width": image_width, "height": image_height}
        elif preset_name == "Merkez":
            preset = {
                "x": image_width // 4,
                "y": image_height // 4,
                "width": image_width // 2,
                "height": image_height // 2
            }
        elif preset_name == "Sol Üst":
            preset = {"x": 0, "y": 0, "width": image_width // 2, "height": image_height // 2}
        elif preset_name == "Sağ Üst":
            preset = {"x": image_width // 2, "y": 0, "width": image_width // 2, "height": image_height // 2}
        elif preset_name == "Sol Alt":
            preset = {"x": 0, "y": image_height // 2, "width": image_width // 2, "height": image_height // 2}
        elif preset_name == "Sağ Alt":
            preset = {"x": image_width // 2, "y": image_height // 2, "width": image_width // 2, "height": image_height // 2}
        elif preset_name == "Üst Yarı":
            preset = {"x": 0, "y": 0, "width": image_width, "height": image_height // 2}
        elif preset_name == "Alt Yarı":
            preset = {"x": 0, "y": image_height // 2, "width": image_width, "height": image_height // 2}
        elif preset_name == "Sol Yarı":
            preset = {"x": 0, "y": 0, "width": image_width // 2, "height": image_height}
        elif preset_name == "Sağ Yarı":
            preset = {"x": image_width // 2, "y": 0, "width": image_width // 2, "height": image_height}
        
        return preset