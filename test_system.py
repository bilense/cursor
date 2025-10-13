#!/usr/bin/env python3
"""
Endüstriyel AI Kamera Sistemi Test Dosyası
Sistem bileşenlerini test eder
"""

import sys
import os
import unittest
import logging
import numpy as np
import cv2
from unittest.mock import Mock, patch

# Test için gerekli modülleri import et
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.camera_manager import CameraManager
from src.ai_processor import AIProcessor
from src.notification_system import NotificationSystem
from src.config_manager import ConfigManager
from src.performance_monitor import PerformanceMonitor

class TestCameraManager(unittest.TestCase):
    """Kamera yöneticisi testleri"""
    
    def setUp(self):
        """Test öncesi hazırlık"""
        self.config = {
            'cameras': {
                'camera_1': {
                    'rtsp_url': 'rtsp://test:test@192.168.1.100:554/stream1',
                    'enabled': True,
                    'roi': [100, 100, 400, 300]
                }
            }
        }
        self.camera_manager = CameraManager(self.config)
    
    def test_camera_initialization(self):
        """Kamera başlatma testi"""
        # Mock RTSP bağlantısı
        with patch('cv2.VideoCapture') as mock_cap:
            mock_cap.return_value.read.return_value = (True, np.zeros((480, 640, 3), dtype=np.uint8))
            mock_cap.return_value.isOpened.return_value = True
            
            result = self.camera_manager.initialize_cameras()
            self.assertTrue(result)
    
    def test_roi_application(self):
        """ROI uygulama testi"""
        # Test frame oluştur
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # ROI uygula
        roi_frame = self.camera_manager.apply_roi('camera_1', test_frame)
        
        # ROI boyutlarını kontrol et
        expected_height = 300
        expected_width = 400
        self.assertEqual(roi_frame.shape[0], expected_height)
        self.assertEqual(roi_frame.shape[1], expected_width)

class TestAIProcessor(unittest.TestCase):
    """AI işlemci testleri"""
    
    def setUp(self):
        """Test öncesi hazırlık"""
        self.config = {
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
                'gpu_device': 0
            }
        }
        self.ai_processor = AIProcessor(self.config)
    
    def test_gpu_setup(self):
        """GPU kurulum testi"""
        device = self.ai_processor.setup_gpu()
        self.assertIsInstance(device, str)
        self.assertIn(device, ['cpu', 'cuda:0'])
    
    def test_feature_extraction(self):
        """Özellik çıkarma testi"""
        # Test frame oluştur
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Özellik çıkar
        features = self.ai_processor.extract_frame_features(test_frame)
        
        # Özellik vektörünü kontrol et
        self.assertIsNotNone(features)
        self.assertIsInstance(features, np.ndarray)
        self.assertGreater(len(features), 0)

class TestNotificationSystem(unittest.TestCase):
    """Bildirim sistemi testleri"""
    
    def setUp(self):
        """Test öncesi hazırlık"""
        self.config = {
            'notifications': {
                'enabled': True,
                'types': ['log'],
                'email': {
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'username': 'test@gmail.com',
                    'password': 'test_password',
                    'recipients': ['admin@test.com']
                }
            }
        }
        self.notification_system = NotificationSystem(self.config)
    
    def test_notification_creation(self):
        """Bildirim oluşturma testi"""
        test_detection = {
            'type': 'test',
            'camera_id': 'camera_1',
            'message': 'Test bildirimi',
            'timestamp': '2024-01-01T12:00:00'
        }
        
        # Throttling'i devre dışı bırak
        self.notification_system.min_notification_interval = 0
        
        # Bildirim gönder (hata olmamalı)
        try:
            self.notification_system.send_notification('camera_1', test_detection)
            success = True
        except Exception as e:
            success = False
        
        self.assertTrue(success)
    
    def test_email_body_creation(self):
        """Email gövdesi oluşturma testi"""
        test_detection = {
            'type': 'object_detection',
            'camera_id': 'camera_1',
            'class': 'person',
            'confidence': 0.85,
            'timestamp': '2024-01-01T12:00:00'
        }
        
        email_body = self.notification_system._create_email_body('camera_1', test_detection)
        
        self.assertIn('camera_1', email_body)
        self.assertIn('object_detection', email_body)
        self.assertIn('person', email_body)
        self.assertIn('0.85', email_body)

class TestConfigManager(unittest.TestCase):
    """Konfigürasyon yöneticisi testleri"""
    
    def setUp(self):
        """Test öncesi hazırlık"""
        self.config_manager = ConfigManager()
    
    def test_default_config(self):
        """Varsayılan konfigürasyon testi"""
        default_config = self.config_manager.get_default_config()
        
        # Gerekli anahtarları kontrol et
        required_keys = ['cameras', 'ai_models', 'system', 'notifications']
        for key in required_keys:
            self.assertIn(key, default_config)
    
    def test_config_validation(self):
        """Konfigürasyon doğrulama testi"""
        # Geçerli konfigürasyon
        valid_config = self.config_manager.get_default_config()
        self.config_manager.config = valid_config
        validation_results = self.config_manager.validate_config()
        
        # Tüm validasyonlar başarılı olmalı
        for result in validation_results.values():
            self.assertTrue(result)
    
    def test_camera_config_update(self):
        """Kamera konfigürasyon güncelleme testi"""
        camera_settings = {
            'rtsp_url': 'rtsp://new:password@192.168.1.200:554/stream1',
            'enabled': True,
            'roi': [50, 50, 200, 150]
        }
        
        result = self.config_manager.update_camera_config('camera_1', camera_settings)
        self.assertTrue(result)
        
        # Güncellenmiş konfigürasyonu kontrol et
        updated_config = self.config_manager.get_camera_config('camera_1')
        self.assertEqual(updated_config['rtsp_url'], camera_settings['rtsp_url'])

class TestPerformanceMonitor(unittest.TestCase):
    """Performans izleyici testleri"""
    
    def setUp(self):
        """Test öncesi hazırlık"""
        self.performance_monitor = PerformanceMonitor()
    
    def test_gpu_info(self):
        """GPU bilgi testi"""
        gpu_info = self.performance_monitor.get_gpu_info()
        
        self.assertIsInstance(gpu_info, dict)
        self.assertIn('available', gpu_info)
        self.assertIsInstance(gpu_info['available'], bool)
    
    def test_recommended_settings(self):
        """Önerilen ayarlar testi"""
        settings = self.performance_monitor.get_recommended_settings()
        
        required_keys = ['max_cameras', 'frame_resolution', 'batch_size', 'cycle_time']
        for key in required_keys:
            self.assertIn(key, settings)
    
    def test_system_requirements(self):
        """Sistem gereksinimleri testi"""
        requirements = self.performance_monitor.check_system_requirements()
        
        self.assertIsInstance(requirements, dict)
        self.assertIn('python_version', requirements)
        self.assertIn('cuda_available', requirements)

class TestSystemIntegration(unittest.TestCase):
    """Sistem entegrasyon testleri"""
    
    def test_import_modules(self):
        """Modül import testleri"""
        try:
            from src.camera_manager import CameraManager
            from src.ai_processor import AIProcessor
            from src.notification_system import NotificationSystem
            from src.config_manager import ConfigManager
            from src.performance_monitor import PerformanceMonitor
            success = True
        except ImportError as e:
            success = False
            print(f"Import hatası: {e}")
        
        self.assertTrue(success)
    
    def test_config_loading(self):
        """Konfigürasyon yükleme testi"""
        config_manager = ConfigManager()
        config = config_manager.config
        
        self.assertIsInstance(config, dict)
        self.assertGreater(len(config), 0)

def run_tests():
    """Testleri çalıştır"""
    # Test suite oluştur
    test_suite = unittest.TestSuite()
    
    # Test sınıflarını ekle
    test_classes = [
        TestCameraManager,
        TestAIProcessor,
        TestNotificationSystem,
        TestConfigManager,
        TestPerformanceMonitor,
        TestSystemIntegration
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Test runner oluştur
    runner = unittest.TextTestRunner(verbosity=2)
    
    # Testleri çalıştır
    result = runner.run(test_suite)
    
    # Sonuçları yazdır
    print(f"\nToplam test: {result.testsRun}")
    print(f"Başarılı: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Başarısız: {len(result.failures)}")
    print(f"Hatalı: {len(result.errors)}")
    
    if result.failures:
        print("\nBaşarısız testler:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\nHatalı testler:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()

if __name__ == "__main__":
    print("Endüstriyel AI Kamera Sistemi Testleri Başlatılıyor...")
    print("=" * 50)
    
    success = run_tests()
    
    if success:
        print("\n✅ Tüm testler başarılı!")
        sys.exit(0)
    else:
        print("\n❌ Bazı testler başarısız!")
        sys.exit(1)