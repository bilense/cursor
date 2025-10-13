"""
AI Tespit Servisi - YOLOv8, Anomali Tespiti, Sınıflandırma
"""
import torch
import numpy as np
import cv2
from typing import List, Dict, Optional, Tuple, Any
from ultralytics import YOLO
from pathlib import Path
import logging
from dataclasses import dataclass
from enum import Enum
import asyncio
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class DetectionType(Enum):
    """Tespit türleri"""
    OBJECT_DETECTION = "object_detection"
    ANOMALY_DETECTION = "anomaly_detection"
    CLASSIFICATION = "classification"

@dataclass
class DetectionResult:
    """Tespit sonucu"""
    type: DetectionType
    timestamp: datetime
    camera_id: str
    detections: List[Dict[str, Any]]
    confidence: float
    processing_time: float  # ms
    frame_id: Optional[int] = None
    metadata: Optional[Dict] = None

class ObjectDetector:
    """YOLOv8 nesne tespit modülü"""
    
    def __init__(self, model_path: str, device: str = 'cuda'):
        self.device = device
        self.model_path = model_path
        self.model: Optional[YOLO] = None
        self.class_names: List[str] = []
        
    def load_model(self):
        """Modeli yükle"""
        try:
            self.model = YOLO(self.model_path)
            self.model.to(self.device)
            self.class_names = self.model.names
            logger.info(f"YOLOv8 model yüklendi: {self.model_path}")
        except Exception as e:
            logger.error(f"Model yükleme hatası: {e}")
            raise
    
    def detect(self, image: np.ndarray, confidence: float = 0.5, 
               iou_threshold: float = 0.45) -> List[Dict]:
        """Nesne tespiti yap"""
        if self.model is None:
            raise ValueError("Model yüklenmemiş")
        
        results = self.model(image, conf=confidence, iou=iou_threshold, device=self.device)
        detections = []
        
        for r in results:
            boxes = r.boxes
            if boxes is not None:
                for box in boxes:
                    detection = {
                        'bbox': box.xyxy[0].tolist(),  # [x1, y1, x2, y2]
                        'confidence': float(box.conf[0]),
                        'class_id': int(box.cls[0]),
                        'class_name': self.class_names[int(box.cls[0])]
                    }
                    detections.append(detection)
        
        return detections
    
    def track(self, image: np.ndarray, confidence: float = 0.5) -> List[Dict]:
        """Nesne takibi yap"""
        if self.model is None:
            raise ValueError("Model yüklenmemiş")
        
        results = self.model.track(image, conf=confidence, persist=True, device=self.device)
        tracked_objects = []
        
        for r in results:
            boxes = r.boxes
            if boxes is not None and boxes.id is not None:
                for i, box in enumerate(boxes):
                    tracked = {
                        'id': int(boxes.id[i]),
                        'bbox': box.xyxy[0].tolist(),
                        'confidence': float(box.conf[0]),
                        'class_id': int(box.cls[0]),
                        'class_name': self.class_names[int(box.cls[0])]
                    }
                    tracked_objects.append(tracked)
        
        return tracked_objects

class AnomalyDetector:
    """Anomali tespit modülü (Autoencoder tabanlı)"""
    
    def __init__(self, model_path: str, device: str = 'cuda'):
        self.device = device
        self.model_path = model_path
        self.model: Optional[torch.nn.Module] = None
        self.threshold: float = 0.02  # Reconstruction error threshold
        
    def load_model(self):
        """Modeli yükle"""
        try:
            # Basit bir Autoencoder modeli (örnek)
            class SimpleAutoencoder(torch.nn.Module):
                def __init__(self):
                    super().__init__()
                    self.encoder = torch.nn.Sequential(
                        torch.nn.Conv2d(3, 16, 3, stride=2, padding=1),
                        torch.nn.ReLU(),
                        torch.nn.Conv2d(16, 32, 3, stride=2, padding=1),
                        torch.nn.ReLU(),
                        torch.nn.Conv2d(32, 64, 3, stride=2, padding=1),
                        torch.nn.ReLU(),
                    )
                    self.decoder = torch.nn.Sequential(
                        torch.nn.ConvTranspose2d(64, 32, 3, stride=2, padding=1, output_padding=1),
                        torch.nn.ReLU(),
                        torch.nn.ConvTranspose2d(32, 16, 3, stride=2, padding=1, output_padding=1),
                        torch.nn.ReLU(),
                        torch.nn.ConvTranspose2d(16, 3, 3, stride=2, padding=1, output_padding=1),
                        torch.nn.Sigmoid(),
                    )
                
                def forward(self, x):
                    encoded = self.encoder(x)
                    decoded = self.decoder(encoded)
                    return decoded
            
            self.model = SimpleAutoencoder()
            
            # Eğer kaydedilmiş model varsa yükle
            if Path(self.model_path).exists():
                self.model.load_state_dict(torch.load(self.model_path, map_location=self.device))
            
            self.model.to(self.device)
            self.model.eval()
            logger.info("Anomali tespit modeli yüklendi")
            
        except Exception as e:
            logger.error(f"Anomali modeli yükleme hatası: {e}")
            # Model dosyası yoksa basit threshold tabanlı anomali tespiti kullan
            self.model = None
    
    def detect(self, image: np.ndarray) -> Dict:
        """Anomali tespiti yap"""
        if self.model is None:
            # Basit istatistiksel anomali tespiti
            return self._statistical_anomaly_detection(image)
        
        # Deep learning tabanlı anomali tespiti
        try:
            # Görüntüyü preprocessing
            img_tensor = self._preprocess_image(image)
            
            with torch.no_grad():
                reconstructed = self.model(img_tensor)
                
            # Reconstruction error hesapla
            mse = torch.mean((img_tensor - reconstructed) ** 2).item()
            
            is_anomaly = mse > self.threshold
            
            return {
                'is_anomaly': is_anomaly,
                'anomaly_score': float(mse),
                'threshold': self.threshold,
                'anomaly_regions': self._find_anomaly_regions(img_tensor, reconstructed)
            }
            
        except Exception as e:
            logger.error(f"Anomali tespit hatası: {e}")
            return self._statistical_anomaly_detection(image)
    
    def _preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """Görüntü ön işleme"""
        # Resize to fixed size
        img_resized = cv2.resize(image, (256, 256))
        # Normalize
        img_normalized = img_resized.astype(np.float32) / 255.0
        # Convert to tensor
        img_tensor = torch.from_numpy(img_normalized).permute(2, 0, 1).unsqueeze(0)
        return img_tensor.to(self.device)
    
    def _find_anomaly_regions(self, original: torch.Tensor, reconstructed: torch.Tensor) -> List[Dict]:
        """Anomali bölgelerini tespit et"""
        # Pixel-wise difference
        diff = torch.abs(original - reconstructed)
        diff_np = diff.squeeze().permute(1, 2, 0).cpu().numpy()
        
        # Threshold uygula
        gray_diff = cv2.cvtColor((diff_np * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
        _, binary = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)
        
        # Contour bul
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        regions = []
        for contour in contours:
            if cv2.contourArea(contour) > 100:  # Min alan filtresi
                x, y, w, h = cv2.boundingRect(contour)
                regions.append({
                    'bbox': [x, y, x+w, y+h],
                    'area': float(cv2.contourArea(contour)),
                    'confidence': float(np.mean(gray_diff[y:y+h, x:x+w]) / 255.0)
                })
        
        return regions
    
    def _statistical_anomaly_detection(self, image: np.ndarray) -> Dict:
        """Basit istatistiksel anomali tespiti"""
        # HSV color space'e çevir
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # İstatistikleri hesapla
        mean_brightness = np.mean(hsv[:, :, 2])
        std_brightness = np.std(hsv[:, :, 2])
        
        # Basit threshold
        is_anomaly = mean_brightness < 50 or mean_brightness > 200 or std_brightness < 10
        
        return {
            'is_anomaly': is_anomaly,
            'anomaly_score': float(abs(mean_brightness - 128) / 128),
            'method': 'statistical',
            'stats': {
                'mean_brightness': float(mean_brightness),
                'std_brightness': float(std_brightness)
            }
        }

class Classifier:
    """Görüntü sınıflandırma modülü"""
    
    def __init__(self, model_path: str, device: str = 'cuda'):
        self.device = device
        self.model_path = model_path
        self.model: Optional[torch.nn.Module] = None
        self.classes: List[str] = []
        
    def load_model(self):
        """Modeli yükle"""
        try:
            # ResNet50 kullan (örnek)
            from torchvision import models, transforms
            
            self.model = models.resnet50(pretrained=True)
            self.model.to(self.device)
            self.model.eval()
            
            # ImageNet sınıfları (örnek)
            self.classes = ['class_' + str(i) for i in range(1000)]
            
            # Transform pipeline
            self.transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                   std=[0.229, 0.224, 0.225])
            ])
            
            logger.info("Sınıflandırma modeli yüklendi")
            
        except Exception as e:
            logger.error(f"Sınıflandırma modeli yükleme hatası: {e}")
            self.model = None
    
    def classify(self, image: np.ndarray, top_k: int = 5) -> List[Dict]:
        """Görüntü sınıflandırma"""
        if self.model is None:
            return []
        
        try:
            # Preprocessing
            img_tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                outputs = self.model(img_tensor)
                probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            
            # Top-k predictions
            top_probs, top_classes = torch.topk(probabilities, top_k)
            
            predictions = []
            for i in range(top_k):
                predictions.append({
                    'class_id': int(top_classes[i]),
                    'class_name': self.classes[int(top_classes[i])],
                    'confidence': float(top_probs[i])
                })
            
            return predictions
            
        except Exception as e:
            logger.error(f"Sınıflandırma hatası: {e}")
            return []

class DetectionService:
    """Ana tespit servisi"""
    
    def __init__(self, device: str = 'cuda'):
        self.device = torch.device(device if torch.cuda.is_available() else 'cpu')
        logger.info(f"Detection service using device: {self.device}")
        
        # Modüller
        self.object_detector: Optional[ObjectDetector] = None
        self.anomaly_detector: Optional[AnomalyDetector] = None
        self.classifier: Optional[Classifier] = None
        
        self.is_ready = False
        
    async def load_models(self):
        """Tüm modelleri yükle"""
        try:
            # Object Detection
            self.object_detector = ObjectDetector(
                model_path='yolov8n.pt',
                device=str(self.device)
            )
            self.object_detector.load_model()
            
            # Anomaly Detection
            self.anomaly_detector = AnomalyDetector(
                model_path='models/anomaly_model.pth',
                device=str(self.device)
            )
            self.anomaly_detector.load_model()
            
            # Classification
            self.classifier = Classifier(
                model_path='models/classifier.pth',
                device=str(self.device)
            )
            self.classifier.load_model()
            
            self.is_ready = True
            logger.info("Tüm AI modelleri yüklendi")
            
        except Exception as e:
            logger.error(f"Model yükleme hatası: {e}")
            self.is_ready = False
    
    async def process_frame(self, frame: np.ndarray, camera_id: str,
                           detection_types: List[DetectionType],
                           **kwargs) -> DetectionResult:
        """Frame işleme ve tespit"""
        if not self.is_ready:
            raise RuntimeError("Detection service hazır değil")
        
        start_time = datetime.now()
        all_detections = []
        metadata = {}
        
        # Object Detection
        if DetectionType.OBJECT_DETECTION in detection_types:
            if self.object_detector:
                objects = self.object_detector.detect(
                    frame,
                    confidence=kwargs.get('confidence', 0.5),
                    iou_threshold=kwargs.get('iou_threshold', 0.45)
                )
                all_detections.extend([
                    {**obj, 'type': 'object'} for obj in objects
                ])
                metadata['object_count'] = len(objects)
        
        # Anomaly Detection
        if DetectionType.ANOMALY_DETECTION in detection_types:
            if self.anomaly_detector:
                anomaly = self.anomaly_detector.detect(frame)
                if anomaly['is_anomaly']:
                    all_detections.append({
                        'type': 'anomaly',
                        'score': anomaly['anomaly_score'],
                        'regions': anomaly.get('anomaly_regions', [])
                    })
                metadata['anomaly_detected'] = anomaly['is_anomaly']
                metadata['anomaly_score'] = anomaly['anomaly_score']
        
        # Classification
        if DetectionType.CLASSIFICATION in detection_types:
            if self.classifier:
                classifications = self.classifier.classify(frame, top_k=3)
                all_detections.extend([
                    {**cls, 'type': 'classification'} for cls in classifications
                ])
                if classifications:
                    metadata['top_class'] = classifications[0]['class_name']
        
        # Processing time
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return DetectionResult(
            type=detection_types[0] if len(detection_types) == 1 else DetectionType.OBJECT_DETECTION,
            timestamp=datetime.now(),
            camera_id=camera_id,
            detections=all_detections,
            confidence=kwargs.get('confidence', 0.5),
            processing_time=processing_time,
            metadata=metadata
        )
    
    def draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """Tespitleri görüntü üzerine çiz"""
        annotated = frame.copy()
        
        for det in detections:
            if det['type'] == 'object' and 'bbox' in det:
                # Nesne kutusu çiz
                x1, y1, x2, y2 = [int(x) for x in det['bbox']]
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # Label
                label = f"{det['class_name']}: {det['confidence']:.2f}"
                cv2.putText(annotated, label, (x1, y1 - 10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            elif det['type'] == 'anomaly' and 'regions' in det:
                # Anomali bölgelerini çiz
                for region in det.get('regions', []):
                    x1, y1, x2, y2 = region['bbox']
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(annotated, "ANOMALY", (x1, y1 - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        return annotated