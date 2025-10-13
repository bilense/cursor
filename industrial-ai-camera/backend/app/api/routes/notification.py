"""
Bildirim yönetimi API endpoint'leri
"""
from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel

from app.services.notification_service import (
    NotificationService, NotificationRule, NotificationType,
    NotificationPriority, NotificationChannel
)

router = APIRouter()

class RuleCreate(BaseModel):
    name: str
    enabled: bool = True
    detection_type: str  # object, anomaly, classification
    conditions: Dict
    channels: List[str]
    priority: str = "medium"
    cooldown_seconds: int = 60

class RuleUpdate(BaseModel):
    name: Optional[str] = None
    enabled: Optional[bool] = None
    conditions: Optional[Dict] = None
    channels: Optional[List[str]] = None
    priority: Optional[str] = None
    cooldown_seconds: Optional[int] = None

# Global notification service instance'ı al
def get_notification_service() -> NotificationService:
    from main import notification_service
    if notification_service is None:
        raise HTTPException(status_code=503, detail="Notification service not initialized")
    return notification_service

@router.get("/rules")
async def list_rules(
    service: NotificationService = Depends(get_notification_service)
):
    """Tüm bildirim kurallarını listele"""
    rules = []
    for rule in service.rules.values():
        rules.append({
            "id": rule.id,
            "name": rule.name,
            "enabled": rule.enabled,
            "detection_type": rule.detection_type,
            "conditions": rule.conditions,
            "channels": [c.value for c in rule.channels],
            "priority": rule.priority.value,
            "cooldown_seconds": rule.cooldown_seconds,
            "last_triggered": rule.last_triggered.isoformat() if rule.last_triggered else None
        })
    
    return {"rules": rules}

@router.post("/rules")
async def create_rule(
    rule_data: RuleCreate,
    service: NotificationService = Depends(get_notification_service)
):
    """Yeni bildirim kuralı oluştur"""
    # ID oluştur
    rule_id = f"rule_{datetime.now().timestamp()}"
    
    # Channels ve priority parse et
    try:
        channels = [NotificationChannel(c) for c in rule_data.channels]
        priority = NotificationPriority(rule_data.priority)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    rule = NotificationRule(
        id=rule_id,
        name=rule_data.name,
        enabled=rule_data.enabled,
        detection_type=rule_data.detection_type,
        conditions=rule_data.conditions,
        channels=channels,
        priority=priority,
        cooldown_seconds=rule_data.cooldown_seconds
    )
    
    service.add_rule(rule)
    
    return {
        "status": "success",
        "rule_id": rule_id,
        "message": f"Rule '{rule_data.name}' created"
    }

@router.patch("/rules/{rule_id}")
async def update_rule(
    rule_id: str,
    updates: RuleUpdate,
    service: NotificationService = Depends(get_notification_service)
):
    """Bildirim kuralını güncelle"""
    if rule_id not in service.rules:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    rule = service.rules[rule_id]
    
    if updates.name is not None:
        rule.name = updates.name
    if updates.enabled is not None:
        rule.enabled = updates.enabled
    if updates.conditions is not None:
        rule.conditions = updates.conditions
    if updates.channels is not None:
        try:
            rule.channels = [NotificationChannel(c) for c in updates.channels]
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    if updates.priority is not None:
        try:
            rule.priority = NotificationPriority(updates.priority)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    if updates.cooldown_seconds is not None:
        rule.cooldown_seconds = updates.cooldown_seconds
    
    return {"status": "success", "message": f"Rule {rule_id} updated"}

@router.delete("/rules/{rule_id}")
async def delete_rule(
    rule_id: str,
    service: NotificationService = Depends(get_notification_service)
):
    """Bildirim kuralını sil"""
    service.remove_rule(rule_id)
    return {"status": "success", "message": f"Rule {rule_id} deleted"}

@router.get("/history")
async def get_notification_history(
    camera_id: Optional[str] = None,
    limit: int = 100,
    service: NotificationService = Depends(get_notification_service)
):
    """Bildirim geçmişini getir"""
    history = await service.get_notifications_history(camera_id, limit)
    return {"notifications": history, "total": len(history)}

@router.post("/test")
async def test_notification(
    type: str = "object_detected",
    priority: str = "medium",
    camera_id: str = "test",
    title: str = "Test Notification",
    message: str = "This is a test notification",
    channels: List[str] = ["websocket"],
    service: NotificationService = Depends(get_notification_service)
):
    """Test bildirimi gönder"""
    from app.services.notification_service import Notification
    
    try:
        notif_type = NotificationType(type)
        notif_priority = NotificationPriority(priority)
        notif_channels = [NotificationChannel(c) for c in channels]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    notification = Notification(
        id=f"test_{datetime.now().timestamp()}",
        type=notif_type,
        priority=notif_priority,
        timestamp=datetime.now(),
        camera_id=camera_id,
        title=title,
        message=message,
        data={"test": True},
        channels=notif_channels
    )
    
    await service.queue_notification(notification)
    
    return {
        "status": "success",
        "message": "Test notification queued",
        "notification_id": notification.id
    }

@router.websocket("/ws")
async def notification_websocket(
    websocket: WebSocket,
    service: NotificationService = Depends(get_notification_service)
):
    """Bildirim WebSocket bağlantısı"""
    await websocket.accept()
    
    # Bağlantıyı kaydet
    service.add_websocket_connection(websocket)
    
    try:
        # Bağlantı açık kaldığı sürece bekle
        while True:
            # Client'tan mesaj bekle (ping/pong için)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    
    except WebSocketDisconnect:
        # Bağlantıyı kaldır
        service.remove_websocket_connection(websocket)
    except Exception as e:
        service.remove_websocket_connection(websocket)
        await websocket.close(code=4000, reason=str(e))

@router.get("/channels")
async def get_available_channels():
    """Kullanılabilir bildirim kanallarını listele"""
    return {
        "channels": [
            {
                "id": "websocket",
                "name": "WebSocket",
                "description": "Real-time notifications via WebSocket",
                "enabled": True
            },
            {
                "id": "email",
                "name": "Email",
                "description": "Email notifications",
                "enabled": True
            },
            {
                "id": "database",
                "name": "Database",
                "description": "Save to database",
                "enabled": True
            },
            {
                "id": "webhook",
                "name": "Webhook",
                "description": "HTTP webhook notifications",
                "enabled": True
            },
            {
                "id": "sms",
                "name": "SMS",
                "description": "SMS notifications (not implemented)",
                "enabled": False
            }
        ]
    }

@router.get("/priorities")
async def get_priority_levels():
    """Bildirim öncelik seviyelerini listele"""
    return {
        "priorities": [
            {"id": "low", "name": "Low", "color": "#90CAF9"},
            {"id": "medium", "name": "Medium", "color": "#FFA726"},
            {"id": "high", "name": "High", "color": "#EF5350"},
            {"id": "critical", "name": "Critical", "color": "#B71C1C"}
        ]
    }