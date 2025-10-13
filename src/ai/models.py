"""
AI Modelleri - Nesne Tespiti, Anomali Tespiti ve Sınıflandırma
"""
import torch
import torch.nn as nn
import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Dict, Any, Tuple, Optional
import torchvision.transforms as transforms
from sklearn.ensemble import IsolationForest
import pickle
import os
from datetime import datetime
from src.utils.cuda_optimizer import cuda_optimizer

class ObjectDetector:
    """Nesne tespit modeli (YOLO tabanlı)"""
    
    def __init__(self, model_path: str = "yolov8n.pt", device: str = "cuda:0", confidence_threshold: float = 0.5):
        self.model_path = model_path
        self.device = device
        self.confidence_threshold = confidence_threshold
        self.model = None
        self.class_names = []
        self.load_model()
    
    def load_model(self):
        """Modeli yükle"""
        try:
            self.model = YOLO(self.model_path)
            self.model.to(self.device)
            self.class_names = self.model.names
            
            # CUDA optimizasyonları uygula
            if cuda_optimizer.is_optimized and self.device != "cpu":
                self.model = cuda_optimizer.create_optimized_model(self.model)
            
            print(f"YOLO modeli yüklendi: {self.model_path}")
        except Exception as e:
            print(f"YOLO model yükleme hatası: {e}")
            self.model = None
    
    def detect(self, image: np.ndarray, roi: Dict[str, int] = None) -> List[Dict[str, Any]]:
        """Nesne tespiti yap"""
        if self.model is None:
            return []
        
        try:
            # ROI uygula
            if roi:
                x, y, w, h = roi['x'], roi['y'], roi['width'], roi['height']
                roi_image = image[y:y+h, x:x+w]
            else:
                roi_image = image
                x, y = 0, 0
            
            # Tespit yap
            results = self.model(roi_image, conf=self.confidence_threshold)
            
            detections = []
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Koordinatları orijinal görüntüye göre ayarla
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        x1, y1, x2, y2 = int(x1 + x), int(y1 + y), int(x2 + x), int(y2 + y)
                        
                        confidence = float(box.conf[0])
                        class_id = int(box.cls[0])
                        class_name = self.class_names.get(class_id, f"Class_{class_id}")
                        
                        detection = {
                            'bbox': [x1, y1, x2, y2],
                            'confidence': confidence,
                            'class_id': class_id,
                            'class_name': class_name,
                            'center': [(x1 + x2) // 2, (y1 + y2) // 2]
                        }
                        detections.append(detection)
            
            return detections
            
        except Exception as e:
            print(f"Nesne tespit hatası: {e}")
            return []
    
    def draw_detections(self, image: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        """Tespitleri görüntü üzerine çiz"""
        result_image = image.copy()
        
        for detection in detections:
            x1, y1, x2, y2 = detection['bbox']
            confidence = detection['confidence']
            class_name = detection['class_name']
            
            # Bounding box çiz
            cv2.rectangle(result_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Label çiz
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            cv2.rectangle(result_image, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), (0, 255, 0), -1)
            cv2.putText(result_image, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        return result_image

class ImageClassifier:
    """Görüntü sınıflandırma modeli"""
    
    def __init__(self, model_name: str = "resnet50", device: str = "cuda:0", num_classes: int = 1000):
        self.model_name = model_name
        self.device = device
        self.num_classes = num_classes
        self.model = None
        self.transform = None
        self.class_names = []
        self.load_model()
    
    def load_model(self):
        """Modeli yükle"""
        try:
            if self.model_name == "resnet50":
                from torchvision.models import resnet50, ResNet50_Weights
                self.model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V2)
                
                # Sınıf isimlerini yükle
                self.class_names = ResNet50_Weights.IMAGENET1K_V2.meta["categories"]
                
            elif self.model_name == "mobilenet":
                from torchvision.models import mobilenet_v3_large, MobileNet_V3_Large_Weights
                self.model = mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.IMAGENET1K_V2)
                self.class_names = MobileNet_V3_Large_Weights.IMAGENET1K_V2.meta["categories"]
            
            self.model.to(self.device)
            self.model.eval()
            
            # CUDA optimizasyonları uygula
            if cuda_optimizer.is_optimized and self.device != "cpu":
                self.model = cuda_optimizer.create_optimized_model(self.model, (224, 224))
            
            # Transform tanımla
            self.transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
            
            print(f"Sınıflandırma modeli yüklendi: {self.model_name}")
            
        except Exception as e:
            print(f"Sınıflandırma model yükleme hatası: {e}")
            self.model = None
    
    def classify(self, image: np.ndarray, roi: Dict[str, int] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """Görüntü sınıflandırması yap"""
        if self.model is None:
            return []
        
        try:
            # ROI uygula
            if roi:
                x, y, w, h = roi['x'], roi['y'], roi['width'], roi['height']
                roi_image = image[y:y+h, x:x+w]
            else:
                roi_image = image
            
            # Görüntüyü RGB'ye çevir
            if len(roi_image.shape) == 3 and roi_image.shape[2] == 3:
                roi_image = cv2.cvtColor(roi_image, cv2.COLOR_BGR2RGB)
            
            # Transform uygula
            input_tensor = self.transform(roi_image).unsqueeze(0).to(self.device)
            
            # Tahmin yap
            with torch.no_grad():
                outputs = self.model(input_tensor)
                probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
                
                # En yüksek olasılıklı sınıfları getir
                top_prob, top_classes = torch.topk(probabilities, top_k)
                
                results = []
                for i in range(top_k):
                    class_id = top_classes[i].item()
                    confidence = top_prob[i].item()
                    class_name = self.class_names[class_id] if class_id < len(self.class_names) else f"Class_{class_id}"
                    
                    results.append({
                        'class_id': class_id,
                        'class_name': class_name,
                        'confidence': confidence
                    })
                
                return results
                
        except Exception as e:
            print(f"Sınıflandırma hatası: {e}")
            return []

class AnomalyDetector:
    """Anomali tespit modeli"""
    
    def __init__(self, model_path: str = None, contamination: float = 0.1):
        self.model_path = model_path
        self.contamination = contamination
        self.model = None
        self.feature_extractor = None
        self.is_trained = False
        self.training_data = []
        self.setup_feature_extractor()
        
        if model_path and os.path.exists(model_path):
            self.load_model()
    
    def setup_feature_extractor(self):
        """Özellik çıkarıcı kurulum"""
        try:
            from torchvision.models import resnet18, ResNet18_Weights
            self.feature_extractor = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
            self.feature_extractor.fc = nn.Identity()  # Son katmanı kaldır
            self.feature_extractor.eval()
            
            self.transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
            
        except Exception as e:
            print(f"Özellik çıkarıcı kurulum hatası: {e}")
    
    def extract_features(self, image: np.ndarray, roi: Dict[str, int] = None) -> Optional[np.ndarray]:
        """Görüntüden özellik çıkar"""
        if self.feature_extractor is None:
            return None
        
        try:
            # ROI uygula
            if roi:
                x, y, w, h = roi['x'], roi['y'], roi['width'], roi['height']
                roi_image = image[y:y+h, x:x+w]
            else:
                roi_image = image
            
            # Görüntüyü RGB'ye çevir
            if len(roi_image.shape) == 3 and roi_image.shape[2] == 3:
                roi_image = cv2.cvtColor(roi_image, cv2.COLOR_BGR2RGB)
            
            # Transform uygula
            input_tensor = self.transform(roi_image).unsqueeze(0)
            
            # Özellik çıkar
            with torch.no_grad():
                features = self.feature_extractor(input_tensor)
                return features.numpy().flatten()
                
        except Exception as e:
            print(f"Özellik çıkarma hatası: {e}")
            return None
    
    def add_training_sample(self, image: np.ndarray, roi: Dict[str, int] = None):
        """Eğitim örneği ekle"""
        features = self.extract_features(image, roi)
        if features is not None:
            self.training_data.append(features)
    
    def train(self) -> bool:
        """Anomali tespit modelini eğit"""
        if len(self.training_data) < 10:
            print("Eğitim için en az 10 örnek gerekli")
            return False
        
        try:
            self.model = IsolationForest(
                contamination=self.contamination,
                random_state=42,
                n_estimators=100
            )
            
            training_array = np.array(self.training_data)
            self.model.fit(training_array)
            self.is_trained = True
            
            print(f"Anomali tespit modeli {len(self.training_data)} örnek ile eğitildi")
            return True
            
        except Exception as e:
            print(f"Model eğitim hatası: {e}")
            return False
    
    def detect_anomaly(self, image: np.ndarray, roi: Dict[str, int] = None) -> Dict[str, Any]:
        """Anomali tespiti yap"""
        if not self.is_trained or self.model is None:
            return {'is_anomaly': False, 'anomaly_score': 0.0, 'error': 'Model eğitilmemiş'}
        
        features = self.extract_features(image, roi)
        if features is None:
            return {'is_anomaly': False, 'anomaly_score': 0.0, 'error': 'Özellik çıkarılamadı'}
        
        try:
            # Anomali tespiti
            prediction = self.model.predict([features])[0]
            anomaly_score = self.model.decision_function([features])[0]
            
            is_anomaly = prediction == -1
            
            return {
                'is_anomaly': is_anomaly,
                'anomaly_score': float(anomaly_score),
                'confidence': abs(anomaly_score)
            }
            
        except Exception as e:
            print(f"Anomali tespit hatası: {e}")
            return {'is_anomaly': False, 'anomaly_score': 0.0, 'error': str(e)}
    
    def save_model(self, filepath: str) -> bool:
        """Modeli kaydet"""
        if not self.is_trained or self.model is None:
            return False
        
        try:
            model_data = {
                'model': self.model,
                'training_data': self.training_data,
                'contamination': self.contamination,
                'is_trained': self.is_trained
            }
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'wb') as f:
                pickle.dump(model_data, f)
            
            return True
            
        except Exception as e:
            print(f"Model kaydetme hatası: {e}")
            return False
    
    def load_model(self) -> bool:
        """Modeli yükle"""
        if not os.path.exists(self.model_path):
            return False
        
        try:
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.training_data = model_data['training_data']
            self.contamination = model_data['contamination']
            self.is_trained = model_data['is_trained']
            
            print(f"Anomali tespit modeli yüklendi: {self.model_path}")
            return True
            
        except Exception as e:
            print(f"Model yükleme hatası: {e}")
            return False

class AIProcessor:
    """AI işlemci - tüm AI modellerini yöneten ana sınıf"""
    
    def __init__(self, config):
        self.config = config
        self.object_detector = None
        self.classifier = None
        self.anomaly_detector = None
        self.initialize_models()
    
    def initialize_models(self):
        """Modelleri başlat"""
        try:
            # Nesne tespit modeli
            self.object_detector = ObjectDetector(
                model_path=self.config.ai_config.detection_model,
                device=self.config.ai_config.device,
                confidence_threshold=self.config.ai_config.confidence_threshold
            )
            
            # Sınıflandırma modeli
            self.classifier = ImageClassifier(
                model_name=self.config.ai_config.classification_model,
                device=self.config.ai_config.device
            )
            
            # Anomali tespit modeli
            anomaly_model_path = os.path.join(self.config.system_config.model_path, "anomaly_model.pkl")
            self.anomaly_detector = AnomalyDetector(
                model_path=anomaly_model_path,
                contamination=1 - self.config.ai_config.anomaly_threshold
            )
            
        except Exception as e:
            print(f"AI model başlatma hatası: {e}")
    
    def process_image(self, image: np.ndarray, roi: Dict[str, int] = None, 
                     task: str = "detection") -> Dict[str, Any]:
        """Görüntüyü işle"""
        results = {
            'timestamp': datetime.now().isoformat(),
            'task': task,
            'roi': roi,
            'results': {}
        }
        
        if task == "detection" and self.object_detector:
            detections = self.object_detector.detect(image, roi)
            results['results'] = {
                'detections': detections,
                'count': len(detections)
            }
            
        elif task == "classification" and self.classifier:
            classifications = self.classifier.classify(image, roi)
            results['results'] = {
                'classifications': classifications
            }
            
        elif task == "anomaly" and self.anomaly_detector:
            anomaly_result = self.anomaly_detector.detect_anomaly(image, roi)
            results['results'] = anomaly_result
            
        return results
    
    def draw_results(self, image: np.ndarray, results: Dict[str, Any]) -> np.ndarray:
        """Sonuçları görüntü üzerine çiz"""
        result_image = image.copy()
        
        if results['task'] == "detection" and 'detections' in results['results']:
            result_image = self.object_detector.draw_detections(
                result_image, results['results']['detections']
            )
            
        elif results['task'] == "anomaly" and results['results'].get('is_anomaly'):
            # Anomali durumunda kırmızı çerçeve çiz
            h, w = result_image.shape[:2]
            cv2.rectangle(result_image, (0, 0), (w, h), (0, 0, 255), 5)
            cv2.putText(result_image, "ANOMALY DETECTED", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        
        return result_image