"""
Bildirim Sistemi Modülü
Email, ses ve log bildirimleri
"""

import smtplib
import logging
import pygame
import threading
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from typing import Dict, List, Any
import os
from datetime import datetime

class NotificationSystem:
    def __init__(self, config: dict):
        """Bildirim sistemi başlatıcı"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.notification_config = config['notifications']
        
        # Ses sistemi başlat
        self.init_audio()
        
        # Bildirim geçmişi
        self.notification_history = []
        self.last_notification_time = {}
        
        # Throttling ayarları
        self.min_notification_interval = 30  # saniye
    
    def init_audio(self):
        """Ses sistemini başlat"""
        try:
            pygame.mixer.init()
            self.audio_available = True
            self.logger.info("Ses sistemi başlatıldı")
        except Exception as e:
            self.logger.warning(f"Ses sistemi başlatılamadı: {e}")
            self.audio_available = False
    
    def send_notification(self, camera_id: str, detection: Dict[str, Any]):
        """Bildirim gönder"""
        if not self.notification_config['enabled']:
            return
        
        # Throttling kontrolü
        if self._is_throttled(camera_id):
            return
        
        # Bildirim türlerini işle
        for notification_type in self.notification_config['types']:
            try:
                if notification_type == 'email':
                    self._send_email_notification(camera_id, detection)
                elif notification_type == 'sound':
                    self._play_sound_notification(detection)
                elif notification_type == 'log':
                    self._log_notification(camera_id, detection)
                    
            except Exception as e:
                self.logger.error(f"Bildirim hatası ({notification_type}): {e}")
        
        # Bildirim geçmişini güncelle
        self._update_notification_history(camera_id, detection)
    
    def _is_throttled(self, camera_id: str) -> bool:
        """Bildirim throttling kontrolü"""
        current_time = time.time()
        last_time = self.last_notification_time.get(camera_id, 0)
        
        if current_time - last_time < self.min_notification_interval:
            return True
        
        self.last_notification_time[camera_id] = current_time
        return False
    
    def _send_email_notification(self, camera_id: str, detection: Dict[str, Any]):
        """Email bildirimi gönder"""
        if 'email' not in self.notification_config:
            return
        
        email_config = self.notification_config['email']
        
        try:
            # Email içeriği oluştur
            msg = MIMEMultipart()
            msg['From'] = email_config['username']
            msg['To'] = ', '.join(email_config['recipients'])
            msg['Subject'] = f"AI Kamera Uyarısı - Kamera {camera_id}"
            
            # Email gövdesi
            body = self._create_email_body(camera_id, detection)
            msg.attach(MIMEText(body, 'html', 'utf-8'))
            
            # SMTP bağlantısı
            server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
            server.starttls()
            server.login(email_config['username'], email_config['password'])
            
            # Email gönder
            text = msg.as_string()
            server.sendmail(email_config['username'], email_config['recipients'], text)
            server.quit()
            
            self.logger.info(f"Email bildirimi gönderildi - Kamera {camera_id}")
            
        except Exception as e:
            self.logger.error(f"Email gönderme hatası: {e}")
    
    def _create_email_body(self, camera_id: str, detection: Dict[str, Any]) -> str:
        """Email gövdesi oluştur"""
        detection_type = detection.get('type', 'Unknown')
        timestamp = detection.get('timestamp', datetime.now().isoformat())
        
        html_body = f"""
        <html>
        <body>
            <h2>AI Kamera Sistemi Uyarısı</h2>
            <p><strong>Kamera ID:</strong> {camera_id}</p>
            <p><strong>Tespit Türü:</strong> {detection_type}</p>
            <p><strong>Zaman:</strong> {timestamp}</p>
        """
        
        if detection_type == 'object_detection':
            html_body += f"""
            <p><strong>Sınıf:</strong> {detection.get('class', 'Unknown')}</p>
            <p><strong>Güven Skoru:</strong> {detection.get('confidence', 0):.2f}</p>
            """
        elif detection_type == 'anomaly_detection':
            html_body += f"""
            <p><strong>Anomali Skoru:</strong> {detection.get('anomaly_score', 0):.2f}</p>
            <p><strong>Eşik Değeri:</strong> {detection.get('threshold', 0):.2f}</p>
            """
        elif detection_type == 'classification':
            html_body += f"""
            <p><strong>Sınıf:</strong> {detection.get('class', 'Unknown')}</p>
            <p><strong>Güven Skoru:</strong> {detection.get('confidence', 0):.2f}</p>
            """
        
        html_body += """
            <p>Bu otomatik bir bildirimdir.</p>
        </body>
        </html>
        """
        
        return html_body
    
    def _play_sound_notification(self, detection: Dict[str, Any]):
        """Ses bildirimi çal"""
        if not self.audio_available:
            return
        
        try:
            # Farklı tespit türleri için farklı sesler
            detection_type = detection.get('type', 'unknown')
            
            if detection_type == 'object_detection':
                sound_file = 'sounds/object_detected.wav'
            elif detection_type == 'anomaly_detection':
                sound_file = 'sounds/anomaly_detected.wav'
            elif detection_type == 'classification':
                sound_file = 'sounds/classification_alert.wav'
            else:
                sound_file = 'sounds/general_alert.wav'
            
            # Ses dosyası varsa çal
            if os.path.exists(sound_file):
                pygame.mixer.music.load(sound_file)
                pygame.mixer.music.play()
            else:
                # Varsayılan sistem sesi
                pygame.mixer.music.load('sounds/default_alert.wav')
                pygame.mixer.music.play()
                
        except Exception as e:
            self.logger.error(f"Ses çalma hatası: {e}")
    
    def _log_notification(self, camera_id: str, detection: Dict[str, Any]):
        """Log bildirimi"""
        detection_type = detection.get('type', 'Unknown')
        timestamp = detection.get('timestamp', datetime.now().isoformat())
        
        log_message = f"ALERT - Kamera {camera_id} - {detection_type} - {timestamp}"
        
        if detection_type == 'object_detection':
            log_message += f" - Sınıf: {detection.get('class', 'Unknown')} - Güven: {detection.get('confidence', 0):.2f}"
        elif detection_type == 'anomaly_detection':
            log_message += f" - Anomali Skoru: {detection.get('anomaly_score', 0):.2f}"
        elif detection_type == 'classification':
            log_message += f" - Sınıf: {detection.get('class', 'Unknown')} - Güven: {detection.get('confidence', 0):.2f}"
        
        self.logger.warning(log_message)
    
    def _update_notification_history(self, camera_id: str, detection: Dict[str, Any]):
        """Bildirim geçmişini güncelle"""
        notification = {
            'camera_id': camera_id,
            'detection': detection,
            'timestamp': datetime.now().isoformat()
        }
        
        self.notification_history.append(notification)
        
        # Geçmiş boyutunu sınırla (son 1000 bildirim)
        if len(self.notification_history) > 1000:
            self.notification_history = self.notification_history[-1000:]
    
    def get_notification_history(self, camera_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Bildirim geçmişini al"""
        if camera_id:
            filtered_history = [
                n for n in self.notification_history 
                if n['camera_id'] == camera_id
            ]
        else:
            filtered_history = self.notification_history
        
        return filtered_history[-limit:]
    
    def clear_notification_history(self):
        """Bildirim geçmişini temizle"""
        self.notification_history.clear()
        self.logger.info("Bildirim geçmişi temizlendi")
    
    def set_notification_throttling(self, interval_seconds: int):
        """Bildirim throttling süresini ayarla"""
        self.min_notification_interval = interval_seconds
        self.logger.info(f"Bildirim throttling süresi {interval_seconds} saniye olarak ayarlandı")
    
    def test_notification(self, camera_id: str = "test"):
        """Test bildirimi gönder"""
        test_detection = {
            'type': 'test',
            'camera_id': camera_id,
            'message': 'Test bildirimi',
            'timestamp': datetime.now().isoformat()
        }
        
        self.send_notification(camera_id, test_detection)
        self.logger.info("Test bildirimi gönderildi")
    
    def get_notification_stats(self) -> Dict[str, Any]:
        """Bildirim istatistiklerini al"""
        total_notifications = len(self.notification_history)
        
        # Kamera bazında istatistikler
        camera_stats = {}
        for notification in self.notification_history:
            camera_id = notification['camera_id']
            if camera_id not in camera_stats:
                camera_stats[camera_id] = 0
            camera_stats[camera_id] += 1
        
        # Tespit türü bazında istatistikler
        type_stats = {}
        for notification in self.notification_history:
            detection_type = notification['detection'].get('type', 'unknown')
            if detection_type not in type_stats:
                type_stats[detection_type] = 0
            type_stats[detection_type] += 1
        
        return {
            'total_notifications': total_notifications,
            'camera_stats': camera_stats,
            'type_stats': type_stats,
            'last_notification': self.notification_history[-1] if self.notification_history else None
        }