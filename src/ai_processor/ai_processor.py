"""
AI İşlem Modülü
NVIDIA GPU desteği ile YOLO, anomali tespiti ve sınıflandırma
"""

import cv2
import numpy as np
import torch
import logging
import pickle
import os
from typing import Dict, List, Optional, Tuple, Any
from ultralytics import YOLO
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib

class AIProcessor:
    def __init__(self, config: dict):
        """AI işlemci başlatıcı"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # GPU ayarları
        self.device = self.setup_gpu()
        
        # Modeller
        self.yolo_model = None
        self.anomaly_model = None
        self.classification_model = None
        self.scaler = None
        
        # Model ayarları
        self.object_detection_config = config['ai_models']['object_detection']
        self.anomaly_config = config['ai_models']['anomaly_detection']
        self.classification_config = config['ai_models']['classification']
        
        # Tespit geçmişi
        self.detection_history = {}
    
    def setup_gpu(self) -> str:
        """GPU ayarlarını yapılandır"""
        if torch.cuda.is_available():
            gpu_id = self.config['system']['gpu_device']
            device = f'cuda:{gpu_id}'
            self.logger.info(f"NVIDIA GPU kullanılıyor: {torch.cuda.get_device_name(gpu_id)}")
            self.logger.info(f"GPU Memory: {torch.cuda.get_device_properties(gpu_id).total_memory / 1024**3:.1f} GB")
        else:
            device = 'cpu'
            self.logger.warning("CUDA bulunamadı, CPU kullanılıyor")
        
        return device
    
    def load_models(self) -> bool:
        """Tüm AI modellerini yükle"""
        success = True
        
        # YOLO model yükle
        if self.object_detection_config['enabled']:
            if not self.load_yolo_model():
                success = False
        
        # Anomali tespiti modeli yükle
        if self.anomaly_config['enabled']:
            if not self.load_anomaly_model():
                success = False
        
        # Sınıflandırma modeli yükle
        if self.classification_config['enabled']:
            if not self.load_classification_model():
                success = False
        
        return success
    
    def load_yolo_model(self) -> bool:
        """YOLO modelini yükle"""
        try:
            model_path = self.object_detection_config['model_path']
            
            # Model dosyası yoksa indir
            if not os.path.exists(model_path):
                self.logger.info(f"YOLO modeli indiriliyor: {model_path}")
                # Ultralytics otomatik olarak modeli indirecek
            
            self.yolo_model = YOLO(model_path)
            self.yolo_model.to(self.device)
            
            self.logger.info("YOLO modeli başarıyla yüklendi")
            return True
            
        except Exception as e:
            self.logger.error(f"YOLO model yükleme hatası: {e}")
            return False
    
    def load_anomaly_model(self) -> bool:
        """Anomali tespiti modelini yükle"""
        try:
            model_path = self.anomaly_config['model_path']
            
            if os.path.exists(model_path):
                self.anomaly_model = joblib.load(model_path)
                self.logger.info("Anomali tespiti modeli yüklendi")
            else:
                # Yeni model oluştur
                self.anomaly_model = IsolationForest(
                    contamination=0.1,
                    random_state=42
                )
                self.scaler = StandardScaler()
                self.logger.info("Yeni anomali tespiti modeli oluşturuldu")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Anomali model yükleme hatası: {e}")
            return False
    
    def load_classification_model(self) -> bool:
        """Sınıflandırma modelini yükle"""
        try:
            model_path = self.classification_config['model_path']
            
            if os.path.exists(model_path):
                self.classification_model = joblib.load(model_path)
                self.logger.info("Sınıflandırma modeli yüklendi")
            else:
                # Basit bir sınıflandırıcı oluştur (örnek)
                from sklearn.ensemble import RandomForestClassifier
                self.classification_model = RandomForestClassifier(
                    n_estimators=100,
                    random_state=42
                )
                self.logger.info("Yeni sınıflandırma modeli oluşturuldu")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Sınıflandırma model yükleme hatası: {e}")
            return False
    
    def process_frame(self, frame: np.ndarray, camera_id: str) -> List[Dict[str, Any]]:
        """Frame üzerinde AI işlemleri yap"""
        if frame is None:
            return []
        
        detections = []
        
        # Nesne tespiti
        if self.object_detection_config['enabled'] and self.yolo_model:
            object_detections = self.detect_objects(frame, camera_id)
            detections.extend(object_detections)
        
        # Anomali tespiti
        if self.anomaly_config['enabled'] and self.anomaly_model:
            anomaly_detections = self.detect_anomalies(frame, camera_id)
            detections.extend(anomaly_detections)
        
        # Sınıflandırma
        if self.classification_config['enabled'] and self.classification_model:
            classification_detections = self.classify_frame(frame, camera_id)
            detections.extend(classification_detections)
        
        return detections
    
    def detect_objects(self, frame: np.ndarray, camera_id: str) -> List[Dict[str, Any]]:
        """YOLO ile nesne tespiti"""
        try:
            results = self.yolo_model(frame, verbose=False)
            detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        confidence = float(box.conf[0])
                        
                        if confidence >= self.object_detection_config['confidence_threshold']:
                            # Bounding box koordinatları
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            
                            # Sınıf adı
                            class_id = int(box.cls[0])
                            class_name = self.yolo_model.names[class_id]
                            
                            detection = {
                                'type': 'object_detection',
                                'camera_id': camera_id,
                                'class': class_name,
                                'confidence': confidence,
                                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                                'timestamp': self.get_timestamp()
                            }
                            
                            detections.append(detection)
            
            return detections
            
        except Exception as e:
            self.logger.error(f"Nesne tespiti hatası: {e}")
            return []
    
    def detect_anomalies(self, frame: np.ndarray, camera_id: str) -> List[Dict[str, Any]]:
        """Anomali tespiti"""
        try:
            # Frame'i özellik vektörüne çevir
            features = self.extract_frame_features(frame)
            
            if features is None:
                return []
            
            # Anomali skoru hesapla
            anomaly_score = self.anomaly_model.decision_function([features])[0]
            is_anomaly = self.anomaly_model.predict([features])[0] == -1
            
            if is_anomaly:
                detection = {
                    'type': 'anomaly_detection',
                    'camera_id': camera_id,
                    'anomaly_score': float(anomaly_score),
                    'threshold': self.anomaly_config['threshold'],
                    'timestamp': self.get_timestamp()
                }
                return [detection]
            
            return []
            
        except Exception as e:
            self.logger.error(f"Anomali tespiti hatası: {e}")
            return []
    
    def classify_frame(self, frame: np.ndarray, camera_id: str) -> List[Dict[str, Any]]:
        """Frame sınıflandırması"""
        try:
            # Frame'i özellik vektörüne çevir
            features = self.extract_frame_features(frame)
            
            if features is None:
                return []
            
            # Sınıflandırma yap
            prediction = self.classification_model.predict([features])[0]
            probability = self.classification_model.predict_proba([features])[0]
            
            class_name = self.classification_config['classes'][prediction]
            confidence = float(max(probability))
            
            detection = {
                'type': 'classification',
                'camera_id': camera_id,
                'class': class_name,
                'confidence': confidence,
                'timestamp': self.get_timestamp()
            }
            
            return [detection]
            
        except Exception as e:
            self.logger.error(f"Sınıflandırma hatası: {e}")
            return []
    
    def extract_frame_features(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Frame'den özellik vektörü çıkar"""
        try:
            # Frame'i yeniden boyutlandır
            resized = cv2.resize(frame, (64, 64))
            
            # Gri tonlamaya çevir
            gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
            
            # Histogram özellikleri
            hist = cv2.calcHist([gray], [0], None, [32], [0, 256])
            hist = hist.flatten()
            
            # Texture özellikleri (basit)
            mean = np.mean(gray)
            std = np.std(gray)
            
            # Özellik vektörü
            features = np.concatenate([hist, [mean, std]])
            
            return features
            
        except Exception as e:
            self.logger.error(f"Özellik çıkarma hatası: {e}")
            return None
    
    def train_anomaly_model(self, normal_frames: List[np.ndarray]):
        """Anomali modelini eğit"""
        try:
            features_list = []
            
            for frame in normal_frames:
                features = self.extract_frame_features(frame)
                if features is not None:
                    features_list.append(features)
            
            if not features_list:
                return False
            
            # Özellikleri normalize et
            features_array = np.array(features_list)
            features_scaled = self.scaler.fit_transform(features_array)
            
            # Modeli eğit
            self.anomaly_model.fit(features_scaled)
            
            # Modeli kaydet
            model_path = self.anomaly_config['model_path']
            os.makedirs(os.path.dirname(model_path), exist_ok=True)
            joblib.dump(self.anomaly_model, model_path)
            joblib.dump(self.scaler, model_path.replace('.pkl', '_scaler.pkl'))
            
            self.logger.info("Anomali modeli eğitildi ve kaydedildi")
            return True
            
        except Exception as e:
            self.logger.error(f"Anomali model eğitimi hatası: {e}")
            return False
    
    def get_timestamp(self) -> str:
        """Mevcut zaman damgasını al"""
        import datetime
        return datetime.datetime.now().isoformat()
    
    def save_detection_image(self, frame: np.ndarray, detection: Dict[str, Any], output_dir: str):
        """Tespit edilen görüntüyü kaydet"""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            timestamp = detection['timestamp'].replace(':', '-')
            camera_id = detection['camera_id']
            detection_type = detection['type']
            
            filename = f"{camera_id}_{detection_type}_{timestamp}.jpg"
            filepath = os.path.join(output_dir, filename)
            
            # Bounding box çiz (eğer varsa)
            if 'bbox' in detection:
                x1, y1, x2, y2 = detection['bbox']
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # Etiket ekle
                label = f"{detection.get('class', 'Unknown')}: {detection.get('confidence', 0):.2f}"
                cv2.putText(frame, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            cv2.imwrite(filepath, frame)
            self.logger.info(f"Tespit görüntüsü kaydedildi: {filepath}")
            
        except Exception as e:
            self.logger.error(f"Görüntü kaydetme hatası: {e}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Model bilgilerini al"""
        info = {
            'device': self.device,
            'gpu_available': torch.cuda.is_available(),
            'models_loaded': {
                'yolo': self.yolo_model is not None,
                'anomaly': self.anomaly_model is not None,
                'classification': self.classification_model is not None
            }
        }
        
        if torch.cuda.is_available():
            info['gpu_memory'] = {
                'allocated': torch.cuda.memory_allocated() / 1024**3,
                'cached': torch.cuda.memory_reserved() / 1024**3
            }
        
        return info