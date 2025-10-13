"""
AI işleme modülü - YOLO tabanlı nesne tespiti, anomali tespiti, sınıflandırma
"""
import cv2
import torch
import logging
import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime

from backend.models.camera import AITaskType, ROI, DetectionResult
from backend.config import DEVICE, CONFIDENCE_THRESHOLD, IOU_THRESHOLD, YOLO_MODEL_PATH

logger = logging.getLogger(__name__)


class AIProcessor:
    """AI işleme motoru"""
    
    def __init__(self):
        self.device = DEVICE if torch.cuda.is_available() else "cpu"
        self.model = None
        self.model_loaded = False
        
        # Baseline görüntüleri anomali tespiti için
        self.baseline_images: Dict[int, np.ndarray] = {}
        
        logger.info(f"AI Processor başlatıldı - Device: {self.device}")
        
        # CUDA bilgisi
        if torch.cuda.is_available():
            logger.info(f"CUDA kullanılabilir - GPU: {torch.cuda.get_device_name(0)}")
        else:
            logger.warning("CUDA kullanılamıyor, CPU modunda çalışılacak")
    
    def load_model(self, model_path: Optional[Path] = None):
        """YOLO modelini yükle"""
        try:
            if model_path is None:
                model_path = YOLO_MODEL_PATH
            
            # Ultralytics YOLO kullanımı
            from ultralytics import YOLO
            
            if not model_path.exists():
                logger.info(f"Model bulunamadı, indiriliyor: {model_path}")
                self.model = YOLO('yolov8n.pt')  # Nano model (hızlı)
                self.model.save(str(model_path))
            else:
                logger.info(f"Model yükleniyor: {model_path}")
                self.model = YOLO(str(model_path))
            
            # Modeli GPU'ya taşı
            self.model.to(self.device)
            self.model_loaded = True
            logger.info("YOLO modeli başarıyla yüklendi")
            
        except Exception as e:
            logger.error(f"Model yükleme hatası: {e}")
            self.model_loaded = False
    
    def apply_roi(self, frame: np.ndarray, roi: Optional[ROI]) -> Tuple[np.ndarray, Tuple[int, int]]:
        """ROI uygula ve offset bilgisini döndür"""
        if roi is None:
            return frame, (0, 0)
        
        h, w = frame.shape[:2]
        x1 = max(0, roi.x)
        y1 = max(0, roi.y)
        x2 = min(w, roi.x + roi.width)
        y2 = min(h, roi.y + roi.height)
        
        roi_frame = frame[y1:y2, x1:x2]
        return roi_frame, (x1, y1)
    
    def object_detection(self, frame: np.ndarray, roi: Optional[ROI] = None, 
                        target_classes: Optional[List[str]] = None) -> List[Dict]:
        """Nesne tespiti yap"""
        if not self.model_loaded:
            self.load_model()
        
        if not self.model_loaded:
            return []
        
        # ROI uygula
        roi_frame, (offset_x, offset_y) = self.apply_roi(frame, roi)
        
        # YOLO inference
        results = self.model(roi_frame, conf=CONFIDENCE_THRESHOLD, iou=IOU_THRESHOLD, verbose=False)
        
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Sınıf bilgisi
                cls_id = int(box.cls[0])
                class_name = self.model.names[cls_id]
                
                # Hedef sınıflar belirtilmişse filtrele
                if target_classes and class_name not in target_classes:
                    continue
                
                # Koordinatlar (ROI offset'i ile birlikte)
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                x1 += offset_x
                x2 += offset_x
                y1 += offset_y
                y2 += offset_y
                
                conf = float(box.conf[0])
                
                detections.append({
                    "class": class_name,
                    "confidence": conf,
                    "bbox": {
                        "x1": int(x1),
                        "y1": int(y1),
                        "x2": int(x2),
                        "y2": int(y2)
                    }
                })
        
        return detections
    
    def classification(self, frame: np.ndarray, roi: Optional[ROI] = None) -> List[Dict]:
        """Sınıflandırma yap"""
        if not self.model_loaded:
            self.load_model()
        
        if not self.model_loaded:
            return []
        
        # ROI uygula
        roi_frame, _ = self.apply_roi(frame, roi)
        
        # YOLO ile sınıflandırma
        results = self.model(roi_frame, conf=CONFIDENCE_THRESHOLD, verbose=False)
        
        classifications = []
        for result in results:
            # En yüksek güvenilirlikli sonuçları al
            probs = result.probs
            if probs is not None:
                top5_idx = probs.top5
                top5_conf = probs.top5conf
                
                for idx, conf in zip(top5_idx, top5_conf):
                    classifications.append({
                        "class": self.model.names[int(idx)],
                        "confidence": float(conf)
                    })
        
        return classifications
    
    def anomaly_detection(self, frame: np.ndarray, camera_id: int, 
                         roi: Optional[ROI] = None, threshold: float = 0.15) -> List[Dict]:
        """Anomali tespiti yap (baseline görüntü ile karşılaştırma)"""
        # ROI uygula
        roi_frame, _ = self.apply_roi(frame, roi)
        
        # Gri tonlamaya çevir
        gray_frame = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
        
        # Baseline yoksa, bu görüntüyü baseline olarak kaydet
        if camera_id not in self.baseline_images:
            self.baseline_images[camera_id] = gray_frame
            logger.info(f"Kamera {camera_id} için baseline görüntü kaydedildi")
            return []
        
        baseline = self.baseline_images[camera_id]
        
        # Boyut uyumsuzluğu kontrolü
        if gray_frame.shape != baseline.shape:
            baseline = cv2.resize(baseline, (gray_frame.shape[1], gray_frame.shape[0]))
            self.baseline_images[camera_id] = baseline
        
        # Fark hesapla
        diff = cv2.absdiff(gray_frame, baseline)
        
        # Eşikleme
        _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
        
        # Morfolojik işlemler
        kernel = np.ones((5, 5), np.uint8)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        # Konturları bul
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        anomalies = []
        total_diff = np.sum(diff) / (diff.shape[0] * diff.shape[1] * 255)
        
        # Genel anomali kontrolü
        if total_diff > threshold:
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 500:  # Minimum alan
                    x, y, w, h = cv2.boundingRect(contour)
                    anomalies.append({
                        "type": "anomaly",
                        "confidence": min(total_diff / threshold, 1.0),
                        "bbox": {
                            "x1": x,
                            "y1": y,
                            "x2": x + w,
                            "y2": y + h
                        },
                        "area": int(area)
                    })
        
        return anomalies
    
    def set_baseline(self, camera_id: int, frame: np.ndarray, roi: Optional[ROI] = None):
        """Anomali tespiti için baseline görüntüyü ayarla"""
        roi_frame, _ = self.apply_roi(frame, roi)
        gray_frame = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
        self.baseline_images[camera_id] = gray_frame
        logger.info(f"Kamera {camera_id} için yeni baseline ayarlandı")
    
    def process_frame(self, camera_id: int, frame: np.ndarray, 
                     task_type: AITaskType, roi: Optional[ROI] = None,
                     target_classes: Optional[List[str]] = None) -> DetectionResult:
        """Frame'i işle ve sonuç döndür"""
        timestamp = datetime.now().isoformat()
        detections = []
        alert_triggered = False
        alert_message = None
        
        try:
            if task_type == AITaskType.OBJECT_DETECTION:
                detections = self.object_detection(frame, roi, target_classes)
                if detections:
                    alert_triggered = True
                    alert_message = f"{len(detections)} nesne tespit edildi"
            
            elif task_type == AITaskType.CLASSIFICATION:
                detections = self.classification(frame, roi)
                if detections:
                    alert_triggered = True
                    top_class = detections[0]["class"]
                    alert_message = f"Sınıf: {top_class}"
            
            elif task_type == AITaskType.ANOMALY_DETECTION:
                detections = self.anomaly_detection(frame, camera_id, roi)
                if detections:
                    alert_triggered = True
                    alert_message = f"{len(detections)} anomali tespit edildi"
        
        except Exception as e:
            logger.error(f"Frame işleme hatası: {e}")
        
        return DetectionResult(
            camera_id=camera_id,
            timestamp=timestamp,
            task_type=task_type,
            detections=detections,
            alert_triggered=alert_triggered,
            alert_message=alert_message
        )
    
    def draw_detections(self, frame: np.ndarray, detections: List[Dict], 
                       task_type: AITaskType) -> np.ndarray:
        """Tespitleri görüntü üzerine çiz"""
        output = frame.copy()
        
        for detection in detections:
            if "bbox" in detection:
                bbox = detection["bbox"]
                x1, y1 = bbox["x1"], bbox["y1"]
                x2, y2 = bbox["x2"], bbox["y2"]
                
                # Renk seçimi
                if task_type == AITaskType.ANOMALY_DETECTION:
                    color = (0, 0, 255)  # Kırmızı
                else:
                    color = (0, 255, 0)  # Yeşil
                
                # Kutu çiz
                cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
                
                # Label
                if "class" in detection:
                    label = f"{detection['class']}: {detection['confidence']:.2f}"
                elif "type" in detection:
                    label = f"{detection['type']}: {detection['confidence']:.2f}"
                else:
                    label = "Detection"
                
                # Label arkaplanı
                (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(output, (x1, y1 - 20), (x1 + w, y1), color, -1)
                cv2.putText(output, label, (x1, y1 - 5), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return output
