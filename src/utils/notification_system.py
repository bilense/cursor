"""
Bildirim ve Uyarı Sistemi
"""
import os
import json
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Callable, Optional
from enum import Enum
import logging
from dataclasses import dataclass, asdict
import sqlite3

class NotificationType(Enum):
    """Bildirim türleri"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    DETECTION = "detection"
    ANOMALY = "anomaly"
    SYSTEM = "system"

class NotificationPriority(Enum):
    """Bildirim öncelik seviyeleri"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Notification:
    """Bildirim sınıfı"""
    id: str
    timestamp: datetime
    camera_id: int
    notification_type: NotificationType
    priority: NotificationPriority
    title: str
    message: str
    data: Dict[str, Any] = None
    acknowledged: bool = False
    auto_dismiss: bool = True
    dismiss_after: int = 30  # saniye
    
    def to_dict(self) -> Dict[str, Any]:
        """Dictionary'ye çevir"""
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'camera_id': self.camera_id,
            'notification_type': self.notification_type.value,
            'priority': self.priority.value,
            'title': self.title,
            'message': self.message,
            'data': self.data or {},
            'acknowledged': self.acknowledged,
            'auto_dismiss': self.auto_dismiss,
            'dismiss_after': self.dismiss_after
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Notification':
        """Dictionary'den oluştur"""
        return cls(
            id=data['id'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            camera_id=data['camera_id'],
            notification_type=NotificationType(data['notification_type']),
            priority=NotificationPriority(data['priority']),
            title=data['title'],
            message=data['message'],
            data=data.get('data', {}),
            acknowledged=data.get('acknowledged', False),
            auto_dismiss=data.get('auto_dismiss', True),
            dismiss_after=data.get('dismiss_after', 30)
        )

class NotificationRule:
    """Bildirim kuralı"""
    
    def __init__(self, name: str, condition: Callable, action: Callable, 
                 enabled: bool = True, cooldown: int = 60):
        self.name = name
        self.condition = condition  # Koşul fonksiyonu
        self.action = action  # Eylem fonksiyonu
        self.enabled = enabled
        self.cooldown = cooldown  # Saniye cinsinden bekleme süresi
        self.last_triggered = None
    
    def can_trigger(self) -> bool:
        """Kural tetiklenebilir mi?"""
        if not self.enabled:
            return False
        
        if self.last_triggered is None:
            return True
        
        return (datetime.now() - self.last_triggered).total_seconds() >= self.cooldown
    
    def trigger(self, data: Any) -> bool:
        """Kuralı tetikle"""
        if not self.can_trigger():
            return False
        
        if self.condition(data):
            self.action(data)
            self.last_triggered = datetime.now()
            return True
        
        return False

class NotificationDatabase:
    """Bildirim veritabanı yöneticisi"""
    
    def __init__(self, db_path: str = "data/notifications.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Veritabanını başlat"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS notifications (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    camera_id INTEGER NOT NULL,
                    notification_type TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    data TEXT,
                    acknowledged BOOLEAN DEFAULT FALSE,
                    auto_dismiss BOOLEAN DEFAULT TRUE,
                    dismiss_after INTEGER DEFAULT 30
                )
            ''')
            
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_timestamp ON notifications(timestamp)
            ''')
            
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_camera_id ON notifications(camera_id)
            ''')
            
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_type ON notifications(notification_type)
            ''')
    
    def save_notification(self, notification: Notification):
        """Bildirimi kaydet"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO notifications 
                (id, timestamp, camera_id, notification_type, priority, title, message, 
                 data, acknowledged, auto_dismiss, dismiss_after)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                notification.id,
                notification.timestamp.isoformat(),
                notification.camera_id,
                notification.notification_type.value,
                notification.priority.value,
                notification.title,
                notification.message,
                json.dumps(notification.data or {}),
                notification.acknowledged,
                notification.auto_dismiss,
                notification.dismiss_after
            ))
    
    def get_notifications(self, limit: int = 100, camera_id: int = None, 
                         notification_type: NotificationType = None,
                         acknowledged: bool = None) -> List[Notification]:
        """Bildirimleri getir"""
        query = "SELECT * FROM notifications WHERE 1=1"
        params = []
        
        if camera_id is not None:
            query += " AND camera_id = ?"
            params.append(camera_id)
        
        if notification_type is not None:
            query += " AND notification_type = ?"
            params.append(notification_type.value)
        
        if acknowledged is not None:
            query += " AND acknowledged = ?"
            params.append(acknowledged)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            
            notifications = []
            for row in cursor.fetchall():
                notification_data = dict(row)
                notification_data['data'] = json.loads(notification_data['data'])
                notifications.append(Notification.from_dict(notification_data))
            
            return notifications
    
    def acknowledge_notification(self, notification_id: str):
        """Bildirimi onayla"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE notifications SET acknowledged = TRUE WHERE id = ?",
                (notification_id,)
            )
    
    def delete_old_notifications(self, days: int = 30):
        """Eski bildirimleri sil"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM notifications WHERE timestamp < ?",
                (cutoff_date.isoformat(),)
            )

class NotificationManager:
    """Ana bildirim yöneticisi"""
    
    def __init__(self, db_path: str = "data/notifications.db"):
        self.db = NotificationDatabase(db_path)
        self.active_notifications: Dict[str, Notification] = {}
        self.notification_callbacks: Dict[str, Callable] = {}
        self.rules: Dict[str, NotificationRule] = {}
        self.cleanup_thread: Optional[threading.Thread] = None
        self.is_running = False
        
        # Logger kurulumu
        self.logger = logging.getLogger(__name__)
        self.setup_logging()
        
        self.start_cleanup_thread()
    
    def setup_logging(self):
        """Logging kurulumu"""
        os.makedirs("data/logs", exist_ok=True)
        
        handler = logging.FileHandler("data/logs/notifications.log")
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    def start_cleanup_thread(self):
        """Temizlik thread'ini başlat"""
        self.is_running = True
        self.cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self.cleanup_thread.start()
    
    def stop_cleanup_thread(self):
        """Temizlik thread'ini durdur"""
        self.is_running = False
        if self.cleanup_thread and self.cleanup_thread.is_alive():
            self.cleanup_thread.join(timeout=2.0)
    
    def _cleanup_loop(self):
        """Otomatik temizlik döngüsü"""
        while self.is_running:
            try:
                current_time = datetime.now()
                expired_notifications = []
                
                # Süresi dolan bildirimleri bul
                for notification_id, notification in self.active_notifications.items():
                    if (notification.auto_dismiss and 
                        (current_time - notification.timestamp).total_seconds() > notification.dismiss_after):
                        expired_notifications.append(notification_id)
                
                # Süresi dolan bildirimleri kaldır
                for notification_id in expired_notifications:
                    self.dismiss_notification(notification_id)
                
                # Eski bildirimleri veritabanından sil (30 günden eski)
                self.db.delete_old_notifications(30)
                
                time.sleep(60)  # Her dakika kontrol et
                
            except Exception as e:
                self.logger.error(f"Cleanup loop hatası: {e}")
                time.sleep(60)
    
    def create_notification(self, camera_id: int, notification_type: NotificationType,
                          priority: NotificationPriority, title: str, message: str,
                          data: Dict[str, Any] = None, auto_dismiss: bool = True,
                          dismiss_after: int = 30) -> str:
        """Yeni bildirim oluştur"""
        notification_id = f"{camera_id}_{notification_type.value}_{int(datetime.now().timestamp())}"
        
        notification = Notification(
            id=notification_id,
            timestamp=datetime.now(),
            camera_id=camera_id,
            notification_type=notification_type,
            priority=priority,
            title=title,
            message=message,
            data=data or {},
            auto_dismiss=auto_dismiss,
            dismiss_after=dismiss_after
        )
        
        # Aktif bildirimlere ekle
        self.active_notifications[notification_id] = notification
        
        # Veritabanına kaydet
        self.db.save_notification(notification)
        
        # Log'la
        self.logger.info(f"Bildirim oluşturuldu: {title} (Kamera: {camera_id})")
        
        # Callback'leri çağır
        for callback_name, callback in self.notification_callbacks.items():
            try:
                callback(notification)
            except Exception as e:
                self.logger.error(f"Notification callback {callback_name} hatası: {e}")
        
        return notification_id
    
    def dismiss_notification(self, notification_id: str) -> bool:
        """Bildirimi kapat"""
        if notification_id in self.active_notifications:
            del self.active_notifications[notification_id]
            self.logger.info(f"Bildirim kapatıldı: {notification_id}")
            return True
        return False
    
    def acknowledge_notification(self, notification_id: str) -> bool:
        """Bildirimi onayla"""
        if notification_id in self.active_notifications:
            self.active_notifications[notification_id].acknowledged = True
            self.db.acknowledge_notification(notification_id)
            self.logger.info(f"Bildirim onaylandı: {notification_id}")
            return True
        return False
    
    def get_active_notifications(self) -> List[Notification]:
        """Aktif bildirimleri getir"""
        return list(self.active_notifications.values())
    
    def get_notification_history(self, limit: int = 100, camera_id: int = None,
                               notification_type: NotificationType = None) -> List[Notification]:
        """Bildirim geçmişini getir"""
        return self.db.get_notifications(limit, camera_id, notification_type)
    
    def add_notification_callback(self, name: str, callback: Callable):
        """Bildirim callback'i ekle"""
        self.notification_callbacks[name] = callback
    
    def remove_notification_callback(self, name: str):
        """Bildirim callback'ini kaldır"""
        if name in self.notification_callbacks:
            del self.notification_callbacks[name]
    
    def add_rule(self, name: str, rule: NotificationRule):
        """Bildirim kuralı ekle"""
        self.rules[name] = rule
    
    def remove_rule(self, name: str):
        """Bildirim kuralını kaldır"""
        if name in self.rules:
            del self.rules[name]
    
    def process_ai_result(self, camera_id: int, ai_result: Dict[str, Any]):
        """AI sonucunu işle ve gerekli bildirimleri oluştur"""
        try:
            # Kuralları kontrol et
            for rule_name, rule in self.rules.items():
                try:
                    rule.trigger({'camera_id': camera_id, 'ai_result': ai_result})
                except Exception as e:
                    self.logger.error(f"Kural {rule_name} işleme hatası: {e}")
            
            # Varsayılan bildirimler
            if ai_result.get('task') == 'detection':
                detections = ai_result.get('results', {}).get('detections', [])
                if detections:
                    self.create_notification(
                        camera_id=camera_id,
                        notification_type=NotificationType.DETECTION,
                        priority=NotificationPriority.MEDIUM,
                        title=f"Nesne Tespit Edildi",
                        message=f"{len(detections)} nesne tespit edildi",
                        data={'detections': detections, 'ai_result': ai_result}
                    )
            
            elif ai_result.get('task') == 'anomaly':
                if ai_result.get('results', {}).get('is_anomaly'):
                    anomaly_score = ai_result.get('results', {}).get('anomaly_score', 0)
                    self.create_notification(
                        camera_id=camera_id,
                        notification_type=NotificationType.ANOMALY,
                        priority=NotificationPriority.HIGH,
                        title="Anomali Tespit Edildi",
                        message=f"Anomali skoru: {anomaly_score:.3f}",
                        data={'ai_result': ai_result},
                        dismiss_after=60
                    )
        
        except Exception as e:
            self.logger.error(f"AI sonuç işleme hatası: {e}")
    
    def create_system_notification(self, title: str, message: str, 
                                 priority: NotificationPriority = NotificationPriority.INFO):
        """Sistem bildirimi oluştur"""
        return self.create_notification(
            camera_id=0,  # Sistem bildirimleri için 0 kullan
            notification_type=NotificationType.SYSTEM,
            priority=priority,
            title=title,
            message=message
        )
    
    def get_notification_stats(self) -> Dict[str, Any]:
        """Bildirim istatistiklerini getir"""
        active_count = len(self.active_notifications)
        
        # Türe göre aktif bildirimler
        type_counts = {}
        priority_counts = {}
        
        for notification in self.active_notifications.values():
            type_name = notification.notification_type.value
            priority_name = notification.priority.name
            
            type_counts[type_name] = type_counts.get(type_name, 0) + 1
            priority_counts[priority_name] = priority_counts.get(priority_name, 0) + 1
        
        return {
            'active_count': active_count,
            'type_counts': type_counts,
            'priority_counts': priority_counts,
            'total_rules': len(self.rules)
        }

# Önceden tanımlı bildirim kuralları
def create_default_rules(notification_manager: NotificationManager):
    """Varsayılan bildirim kurallarını oluştur"""
    
    # Çok fazla nesne tespit edildiğinde uyarı
    def many_objects_condition(data):
        ai_result = data.get('ai_result', {})
        if ai_result.get('task') == 'detection':
            detections = ai_result.get('results', {}).get('detections', [])
            return len(detections) > 5
        return False
    
    def many_objects_action(data):
        camera_id = data.get('camera_id', 0)
        ai_result = data.get('ai_result', {})
        detection_count = len(ai_result.get('results', {}).get('detections', []))
        
        notification_manager.create_notification(
            camera_id=camera_id,
            notification_type=NotificationType.WARNING,
            priority=NotificationPriority.HIGH,
            title="Yoğun Nesne Aktivitesi",
            message=f"Kamera {camera_id}'de {detection_count} nesne tespit edildi",
            data=data,
            dismiss_after=120
        )
    
    many_objects_rule = NotificationRule(
        name="many_objects",
        condition=many_objects_condition,
        action=many_objects_action,
        cooldown=300  # 5 dakika
    )
    
    notification_manager.add_rule("many_objects", many_objects_rule)
    
    # Yüksek güvenilirlik tespit uyarısı
    def high_confidence_condition(data):
        ai_result = data.get('ai_result', {})
        if ai_result.get('task') == 'detection':
            detections = ai_result.get('results', {}).get('detections', [])
            return any(det.get('confidence', 0) > 0.9 for det in detections)
        return False
    
    def high_confidence_action(data):
        camera_id = data.get('camera_id', 0)
        ai_result = data.get('ai_result', {})
        detections = ai_result.get('results', {}).get('detections', [])
        high_conf_objects = [det for det in detections if det.get('confidence', 0) > 0.9]
        
        notification_manager.create_notification(
            camera_id=camera_id,
            notification_type=NotificationType.DETECTION,
            priority=NotificationPriority.HIGH,
            title="Yüksek Güvenilirlik Tespiti",
            message=f"{len(high_conf_objects)} nesne yüksek güvenilirlikle tespit edildi",
            data=data,
            dismiss_after=60
        )
    
    high_confidence_rule = NotificationRule(
        name="high_confidence",
        condition=high_confidence_condition,
        action=high_confidence_action,
        cooldown=180  # 3 dakika
    )
    
    notification_manager.add_rule("high_confidence", high_confidence_rule)