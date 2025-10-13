"""
Bildirim Servisi - Tespit olayları için bildirim yönetimi
"""
import asyncio
import json
from typing import List, Dict, Optional, Callable, Any
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict
import logging
from collections import deque
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aioredis

logger = logging.getLogger(__name__)

class NotificationType(Enum):
    """Bildirim türleri"""
    OBJECT_DETECTED = "object_detected"
    ANOMALY_DETECTED = "anomaly_detected"
    CLASSIFICATION_RESULT = "classification_result"
    CAMERA_DISCONNECTED = "camera_disconnected"
    SYSTEM_ERROR = "system_error"
    THRESHOLD_EXCEEDED = "threshold_exceeded"

class NotificationPriority(Enum):
    """Bildirim önceliği"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class NotificationChannel(Enum):
    """Bildirim kanalları"""
    WEBSOCKET = "websocket"
    EMAIL = "email"
    SMS = "sms"
    DATABASE = "database"
    WEBHOOK = "webhook"

@dataclass
class Notification:
    """Bildirim nesnesi"""
    id: str
    type: NotificationType
    priority: NotificationPriority
    timestamp: datetime
    camera_id: str
    title: str
    message: str
    data: Dict[str, Any]
    channels: List[NotificationChannel]
    is_sent: bool = False
    sent_at: Optional[datetime] = None
    error: Optional[str] = None

@dataclass
class NotificationRule:
    """Bildirim kuralı"""
    id: str
    name: str
    enabled: bool
    detection_type: str  # object, anomaly, classification
    conditions: Dict[str, Any]  # {'class_name': 'person', 'confidence': 0.8}
    channels: List[NotificationChannel]
    priority: NotificationPriority
    cooldown_seconds: int = 60  # Aynı kural için minimum bekleme süresi
    last_triggered: Optional[datetime] = None

class NotificationService:
    """Ana bildirim servisi"""
    
    def __init__(self):
        self.is_running = False
        self.notification_queue: deque = deque(maxlen=1000)
        self.rules: Dict[str, NotificationRule] = {}
        self.handlers: Dict[NotificationChannel, Callable] = {}
        self.redis_client: Optional[aioredis.Redis] = None
        self.websocket_connections: List[Any] = []
        self._processing_task: Optional[asyncio.Task] = None
        
        # Handler'ları kaydet
        self._register_handlers()
    
    def _register_handlers(self):
        """Bildirim handler'larını kaydet"""
        self.handlers[NotificationChannel.WEBSOCKET] = self._send_websocket
        self.handlers[NotificationChannel.EMAIL] = self._send_email
        self.handlers[NotificationChannel.DATABASE] = self._save_to_database
        self.handlers[NotificationChannel.WEBHOOK] = self._send_webhook
    
    async def start(self):
        """Servisi başlat"""
        self.is_running = True
        
        # Redis bağlantısı
        try:
            self.redis_client = await aioredis.create_redis_pool(
                'redis://localhost:6379',
                encoding='utf-8'
            )
            logger.info("Redis bağlantısı kuruldu")
        except Exception as e:
            logger.warning(f"Redis bağlantısı kurulamadı, memory queue kullanılacak: {e}")
        
        # Processing task'ı başlat
        self._processing_task = asyncio.create_task(self._process_notifications())
        
        logger.info("Bildirim servisi başlatıldı")
    
    async def stop(self):
        """Servisi durdur"""
        self.is_running = False
        
        # Task'ı iptal et
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
        
        # Redis bağlantısını kapat
        if self.redis_client:
            self.redis_client.close()
            await self.redis_client.wait_closed()
        
        logger.info("Bildirim servisi durduruldu")
    
    def add_rule(self, rule: NotificationRule):
        """Bildirim kuralı ekle"""
        self.rules[rule.id] = rule
        logger.info(f"Bildirim kuralı eklendi: {rule.name}")
    
    def remove_rule(self, rule_id: str):
        """Bildirim kuralı kaldır"""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Bildirim kuralı kaldırıldı: {rule_id}")
    
    async def check_detection(self, detection_result: Dict, camera_id: str):
        """Tespit sonucunu kontrol et ve gerekirse bildirim oluştur"""
        for rule in self.rules.values():
            if not rule.enabled:
                continue
            
            # Cooldown kontrolü
            if rule.last_triggered:
                elapsed = (datetime.now() - rule.last_triggered).total_seconds()
                if elapsed < rule.cooldown_seconds:
                    continue
            
            # Kural eşleşmesi kontrolü
            if self._check_rule_match(detection_result, rule):
                # Bildirim oluştur
                notification = self._create_notification(
                    detection_result, camera_id, rule
                )
                
                # Kuyruğa ekle
                await self.queue_notification(notification)
                
                # Last triggered güncelle
                rule.last_triggered = datetime.now()
    
    def _check_rule_match(self, detection: Dict, rule: NotificationRule) -> bool:
        """Kural eşleşmesi kontrolü"""
        # Detection type kontrolü
        if detection.get('type') != rule.detection_type:
            return False
        
        # Conditions kontrolü
        for key, expected_value in rule.conditions.items():
            actual_value = detection.get(key)
            
            if actual_value is None:
                return False
            
            # Confidence threshold kontrolü
            if key == 'confidence' and actual_value < expected_value:
                return False
            
            # Class name kontrolü
            if key == 'class_name' and actual_value != expected_value:
                return False
            
            # Anomaly score kontrolü
            if key == 'anomaly_score' and actual_value < expected_value:
                return False
        
        return True
    
    def _create_notification(self, detection: Dict, camera_id: str, 
                           rule: NotificationRule) -> Notification:
        """Bildirim oluştur"""
        # Bildirim türünü belirle
        if detection['type'] == 'object':
            notif_type = NotificationType.OBJECT_DETECTED
            title = f"Nesne Tespiti: {detection.get('class_name', 'Unknown')}"
            message = f"Kamera {camera_id} üzerinde {detection.get('class_name', 'nesne')} tespit edildi."
        elif detection['type'] == 'anomaly':
            notif_type = NotificationType.ANOMALY_DETECTED
            title = "Anomali Tespiti"
            message = f"Kamera {camera_id} üzerinde anomali tespit edildi."
        else:
            notif_type = NotificationType.CLASSIFICATION_RESULT
            title = f"Sınıflandırma: {detection.get('class_name', 'Unknown')}"
            message = f"Kamera {camera_id} görüntüsü sınıflandırıldı."
        
        return Notification(
            id=f"{camera_id}_{datetime.now().timestamp()}",
            type=notif_type,
            priority=rule.priority,
            timestamp=datetime.now(),
            camera_id=camera_id,
            title=title,
            message=message,
            data=detection,
            channels=rule.channels
        )
    
    async def queue_notification(self, notification: Notification):
        """Bildirimi kuyruğa ekle"""
        # Redis varsa kullan
        if self.redis_client:
            try:
                await self.redis_client.lpush(
                    'notifications',
                    json.dumps(asdict(notification), default=str)
                )
            except Exception as e:
                logger.error(f"Redis queue hatası: {e}")
                self.notification_queue.append(notification)
        else:
            self.notification_queue.append(notification)
        
        logger.debug(f"Bildirim kuyruğa eklendi: {notification.title}")
    
    async def _process_notifications(self):
        """Bildirim kuyruğunu işle"""
        while self.is_running:
            try:
                notification = None
                
                # Redis'ten al
                if self.redis_client:
                    try:
                        data = await self.redis_client.rpop('notifications')
                        if data:
                            notification_dict = json.loads(data)
                            notification = self._dict_to_notification(notification_dict)
                    except Exception as e:
                        logger.error(f"Redis pop hatası: {e}")
                
                # Memory queue'dan al
                if not notification and self.notification_queue:
                    notification = self.notification_queue.popleft()
                
                # Bildirimi işle
                if notification:
                    await self._send_notification(notification)
                else:
                    # Kuyruk boşsa bekle
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Bildirim işleme hatası: {e}")
                await asyncio.sleep(1)
    
    def _dict_to_notification(self, data: Dict) -> Notification:
        """Dictionary'den Notification nesnesine dönüştür"""
        data['type'] = NotificationType(data['type'])
        data['priority'] = NotificationPriority(data['priority'])
        data['channels'] = [NotificationChannel(c) for c in data['channels']]
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        if data.get('sent_at'):
            data['sent_at'] = datetime.fromisoformat(data['sent_at'])
        return Notification(**data)
    
    async def _send_notification(self, notification: Notification):
        """Bildirimi gönder"""
        success = True
        
        for channel in notification.channels:
            if channel in self.handlers:
                try:
                    await self.handlers[channel](notification)
                    logger.debug(f"Bildirim gönderildi [{channel.value}]: {notification.title}")
                except Exception as e:
                    logger.error(f"Bildirim gönderme hatası [{channel.value}]: {e}")
                    notification.error = str(e)
                    success = False
        
        notification.is_sent = success
        notification.sent_at = datetime.now()
        
        # Veritabanına kaydet
        await self._save_to_database(notification)
    
    async def _send_websocket(self, notification: Notification):
        """WebSocket üzerinden bildirim gönder"""
        message = {
            'type': 'notification',
            'data': {
                'id': notification.id,
                'type': notification.type.value,
                'priority': notification.priority.value,
                'timestamp': notification.timestamp.isoformat(),
                'camera_id': notification.camera_id,
                'title': notification.title,
                'message': notification.message,
                'details': notification.data
            }
        }
        
        # Tüm bağlı client'lara gönder
        for ws in self.websocket_connections:
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.error(f"WebSocket gönderme hatası: {e}")
                # Bozuk bağlantıyı kaldır
                self.websocket_connections.remove(ws)
    
    async def _send_email(self, notification: Notification):
        """E-posta bildirimi gönder"""
        # Email konfigürasyonu (örnek)
        smtp_server = "smtp.gmail.com"
        smtp_port = 587
        sender_email = "system@example.com"
        receiver_email = "admin@example.com"
        password = "your-password"
        
        # Email içeriği
        message = MIMEMultipart("alternative")
        message["Subject"] = notification.title
        message["From"] = sender_email
        message["To"] = receiver_email
        
        # HTML içerik
        html = f"""
        <html>
          <body>
            <h2>{notification.title}</h2>
            <p>{notification.message}</p>
            <hr>
            <p><strong>Kamera:</strong> {notification.camera_id}</p>
            <p><strong>Zaman:</strong> {notification.timestamp}</p>
            <p><strong>Öncelik:</strong> {notification.priority.value}</p>
            <hr>
            <h3>Detaylar:</h3>
            <pre>{json.dumps(notification.data, indent=2)}</pre>
          </body>
        </html>
        """
        
        part = MIMEText(html, "html")
        message.attach(part)
        
        # Email gönder (async olmayan kodu thread'de çalıştır)
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            self._send_email_sync,
            smtp_server, smtp_port, sender_email, password,
            receiver_email, message.as_string()
        )
    
    def _send_email_sync(self, server, port, sender, password, receiver, message):
        """Senkron email gönderimi"""
        try:
            server = smtplib.SMTP(server, port)
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, receiver, message)
            server.quit()
        except Exception as e:
            logger.error(f"Email gönderme hatası: {e}")
            raise
    
    async def _save_to_database(self, notification: Notification):
        """Bildirimi veritabanına kaydet"""
        # TODO: SQLAlchemy ile veritabanı kaydı
        pass
    
    async def _send_webhook(self, notification: Notification):
        """Webhook bildirimi gönder"""
        import aiohttp
        
        webhook_url = "https://your-webhook-url.com/notifications"
        
        payload = {
            'id': notification.id,
            'type': notification.type.value,
            'priority': notification.priority.value,
            'timestamp': notification.timestamp.isoformat(),
            'camera_id': notification.camera_id,
            'title': notification.title,
            'message': notification.message,
            'data': notification.data
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                if response.status != 200:
                    raise Exception(f"Webhook failed with status {response.status}")
    
    def add_websocket_connection(self, ws):
        """WebSocket bağlantısı ekle"""
        self.websocket_connections.append(ws)
        logger.info("WebSocket bağlantısı eklendi")
    
    def remove_websocket_connection(self, ws):
        """WebSocket bağlantısını kaldır"""
        if ws in self.websocket_connections:
            self.websocket_connections.remove(ws)
            logger.info("WebSocket bağlantısı kaldırıldı")
    
    async def get_notifications_history(self, camera_id: Optional[str] = None,
                                       limit: int = 100) -> List[Dict]:
        """Bildirim geçmişini getir"""
        # TODO: Veritabanından bildirim geçmişini çek
        return []