"""
Cycle Time Yönetimi ve Otomatik Görüntü Alma Sistemi
"""
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Callable, Optional
from dataclasses import dataclass
import os
import cv2
import numpy as np
from enum import Enum

class CycleStatus(Enum):
    """Cycle durumları"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"

@dataclass
class CycleStats:
    """Cycle istatistikleri"""
    total_cycles: int = 0
    successful_cycles: int = 0
    failed_cycles: int = 0
    last_cycle_time: Optional[datetime] = None
    average_cycle_duration: float = 0.0
    last_error: Optional[str] = None

class CycleTask:
    """Cycle görevi"""
    
    def __init__(self, name: str, camera_id: int, task_type: str, 
                 roi: Dict[str, int] = None, enabled: bool = True):
        self.name = name
        self.camera_id = camera_id
        self.task_type = task_type  # "detection", "classification", "anomaly"
        self.roi = roi
        self.enabled = enabled
        self.last_execution: Optional[datetime] = None
        self.execution_count = 0
        self.success_count = 0
        self.failure_count = 0
        self.last_result: Optional[Dict[str, Any]] = None
        self.last_error: Optional[str] = None
    
    def execute(self, image: np.ndarray, ai_processor, notification_manager) -> bool:
        """Görevi çalıştır"""
        if not self.enabled:
            return True
        
        try:
            self.execution_count += 1
            self.last_execution = datetime.now()
            
            # AI işlemi yap
            result = ai_processor.process_image(image, self.roi, self.task_type)
            self.last_result = result
            
            # Bildirimleri işle
            if notification_manager:
                notification_manager.process_ai_result(self.camera_id, result)
            
            self.success_count += 1
            self.last_error = None
            return True
            
        except Exception as e:
            self.failure_count += 1
            self.last_error = str(e)
            print(f"Cycle task {self.name} hatası: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Görev istatistiklerini getir"""
        success_rate = (self.success_count / self.execution_count * 100) if self.execution_count > 0 else 0
        
        return {
            'name': self.name,
            'camera_id': self.camera_id,
            'task_type': self.task_type,
            'enabled': self.enabled,
            'execution_count': self.execution_count,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'success_rate': success_rate,
            'last_execution': self.last_execution.isoformat() if self.last_execution else None,
            'last_error': self.last_error
        }

class CycleManager:
    """Cycle yöneticisi"""
    
    def __init__(self, camera_manager, ai_processor, notification_manager, 
                 screenshot_path: str = "data/screenshots"):
        self.camera_manager = camera_manager
        self.ai_processor = ai_processor
        self.notification_manager = notification_manager
        self.screenshot_path = screenshot_path
        
        # Cycle ayarları
        self.cycle_time = 5  # saniye
        self.status = CycleStatus.STOPPED
        self.stats = CycleStats()
        
        # Görevler
        self.tasks: Dict[str, CycleTask] = {}
        
        # Threading
        self.cycle_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        
        # Callback'ler
        self.cycle_callbacks: Dict[str, Callable] = {}
        
        # Zamanlama
        self.last_cycle_start: Optional[datetime] = None
        self.cycle_durations: List[float] = []
        
        os.makedirs(self.screenshot_path, exist_ok=True)
    
    def set_cycle_time(self, cycle_time: int):
        """Cycle süresini ayarla"""
        if cycle_time > 0:
            self.cycle_time = cycle_time
            print(f"Cycle süresi {cycle_time} saniye olarak ayarlandı")
    
    def add_task(self, task: CycleTask) -> bool:
        """Görev ekle"""
        if task.name in self.tasks:
            return False
        
        self.tasks[task.name] = task
        print(f"Cycle görevi eklendi: {task.name}")
        return True
    
    def remove_task(self, task_name: str) -> bool:
        """Görev kaldır"""
        if task_name in self.tasks:
            del self.tasks[task_name]
            print(f"Cycle görevi kaldırıldı: {task_name}")
            return True
        return False
    
    def enable_task(self, task_name: str, enabled: bool = True) -> bool:
        """Görevi etkinleştir/devre dışı bırak"""
        if task_name in self.tasks:
            self.tasks[task_name].enabled = enabled
            status = "etkinleştirildi" if enabled else "devre dışı bırakıldı"
            print(f"Görev {task_name} {status}")
            return True
        return False
    
    def get_task(self, task_name: str) -> Optional[CycleTask]:
        """Görev getir"""
        return self.tasks.get(task_name)
    
    def get_all_tasks(self) -> Dict[str, CycleTask]:
        """Tüm görevleri getir"""
        return self.tasks.copy()
    
    def start_cycle(self) -> bool:
        """Cycle'ı başlat"""
        if self.status == CycleStatus.RUNNING:
            return False
        
        if not self.tasks:
            print("Başlatılacak görev bulunamadı")
            return False
        
        self.status = CycleStatus.RUNNING
        self.stop_event.clear()
        
        self.cycle_thread = threading.Thread(target=self._cycle_loop, daemon=True)
        self.cycle_thread.start()
        
        print(f"Cycle başlatıldı (süre: {self.cycle_time}s)")
        
        # Sistem bildirimi
        if self.notification_manager:
            self.notification_manager.create_system_notification(
                "Cycle Başlatıldı",
                f"Otomatik görüntü alma {self.cycle_time} saniye aralıklarla başlatıldı"
            )
        
        return True
    
    def stop_cycle(self) -> bool:
        """Cycle'ı durdur"""
        if self.status != CycleStatus.RUNNING:
            return False
        
        self.status = CycleStatus.STOPPED
        self.stop_event.set()
        
        if self.cycle_thread and self.cycle_thread.is_alive():
            self.cycle_thread.join(timeout=5.0)
        
        print("Cycle durduruldu")
        
        # Sistem bildirimi
        if self.notification_manager:
            self.notification_manager.create_system_notification(
                "Cycle Durduruldu",
                "Otomatik görüntü alma durduruldu"
            )
        
        return True
    
    def pause_cycle(self) -> bool:
        """Cycle'ı duraklat"""
        if self.status == CycleStatus.RUNNING:
            self.status = CycleStatus.PAUSED
            print("Cycle duraklatıldı")
            return True
        return False
    
    def resume_cycle(self) -> bool:
        """Cycle'ı devam ettir"""
        if self.status == CycleStatus.PAUSED:
            self.status = CycleStatus.RUNNING
            print("Cycle devam ettirildi")
            return True
        return False
    
    def _cycle_loop(self):
        """Ana cycle döngüsü"""
        while not self.stop_event.is_set():
            try:
                if self.status == CycleStatus.RUNNING:
                    cycle_start_time = datetime.now()
                    self.last_cycle_start = cycle_start_time
                    
                    # Cycle'ı çalıştır
                    success = self._execute_cycle()
                    
                    # İstatistikleri güncelle
                    self.stats.total_cycles += 1
                    if success:
                        self.stats.successful_cycles += 1
                    else:
                        self.stats.failed_cycles += 1
                    
                    self.stats.last_cycle_time = cycle_start_time
                    
                    # Süre hesapla
                    cycle_duration = (datetime.now() - cycle_start_time).total_seconds()
                    self.cycle_durations.append(cycle_duration)
                    
                    # Son 100 cycle'ın ortalamasını tut
                    if len(self.cycle_durations) > 100:
                        self.cycle_durations.pop(0)
                    
                    self.stats.average_cycle_duration = sum(self.cycle_durations) / len(self.cycle_durations)
                    
                    # Callback'leri çağır
                    for callback_name, callback in self.cycle_callbacks.items():
                        try:
                            callback(self.stats)
                        except Exception as e:
                            print(f"Cycle callback {callback_name} hatası: {e}")
                
                # Bekleme süresi
                time.sleep(self.cycle_time)
                
            except Exception as e:
                print(f"Cycle loop hatası: {e}")
                self.stats.last_error = str(e)
                self.status = CycleStatus.ERROR
                time.sleep(self.cycle_time)
    
    def _execute_cycle(self) -> bool:
        """Tek cycle çalıştır"""
        try:
            # Aktif kameraları getir
            camera_info = self.camera_manager.get_all_camera_info()
            active_cameras = [
                cam_id for cam_id, info in camera_info.items() 
                if info.get('is_connected', False)
            ]
            
            if not active_cameras:
                return False
            
            cycle_success = True
            
            # Her aktif kamera için görevleri çalıştır
            for camera_id in active_cameras:
                try:
                    # Kameradan görüntü al
                    frame = self.camera_manager.get_camera_frame(camera_id)
                    if frame is None:
                        continue
                    
                    # Ekran görüntüsü kaydet
                    self._save_screenshot(camera_id, frame)
                    
                    # Bu kamera için görevleri çalıştır
                    camera_tasks = [
                        task for task in self.tasks.values() 
                        if task.camera_id == camera_id and task.enabled
                    ]
                    
                    for task in camera_tasks:
                        task_success = task.execute(frame, self.ai_processor, self.notification_manager)
                        if not task_success:
                            cycle_success = False
                
                except Exception as e:
                    print(f"Kamera {camera_id} cycle hatası: {e}")
                    cycle_success = False
            
            return cycle_success
            
        except Exception as e:
            print(f"Cycle execution hatası: {e}")
            self.stats.last_error = str(e)
            return False
    
    def _save_screenshot(self, camera_id: int, frame: np.ndarray):
        """Ekran görüntüsü kaydet"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"camera_{camera_id}_{timestamp}.jpg"
            filepath = os.path.join(self.screenshot_path, filename)
            
            cv2.imwrite(filepath, frame)
            
        except Exception as e:
            print(f"Screenshot kaydetme hatası: {e}")
    
    def execute_manual_cycle(self) -> Dict[str, Any]:
        """Manuel cycle çalıştır"""
        try:
            start_time = datetime.now()
            success = self._execute_cycle()
            duration = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': success,
                'duration': duration,
                'timestamp': start_time.isoformat(),
                'tasks_executed': len([task for task in self.tasks.values() if task.enabled])
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def add_cycle_callback(self, name: str, callback: Callable):
        """Cycle callback ekle"""
        self.cycle_callbacks[name] = callback
    
    def remove_cycle_callback(self, name: str):
        """Cycle callback kaldır"""
        if name in self.cycle_callbacks:
            del self.cycle_callbacks[name]
    
    def get_cycle_status(self) -> Dict[str, Any]:
        """Cycle durumunu getir"""
        return {
            'status': self.status.value,
            'cycle_time': self.cycle_time,
            'stats': {
                'total_cycles': self.stats.total_cycles,
                'successful_cycles': self.stats.successful_cycles,
                'failed_cycles': self.stats.failed_cycles,
                'success_rate': (self.stats.successful_cycles / self.stats.total_cycles * 100) 
                               if self.stats.total_cycles > 0 else 0,
                'last_cycle_time': self.stats.last_cycle_time.isoformat() 
                                  if self.stats.last_cycle_time else None,
                'average_cycle_duration': self.stats.average_cycle_duration,
                'last_error': self.stats.last_error
            },
            'tasks': {
                name: task.get_stats() for name, task in self.tasks.items()
            },
            'next_cycle_in': self._get_next_cycle_countdown()
        }
    
    def _get_next_cycle_countdown(self) -> Optional[float]:
        """Sonraki cycle'a kalan süreyi getir"""
        if (self.status != CycleStatus.RUNNING or 
            self.last_cycle_start is None):
            return None
        
        elapsed = (datetime.now() - self.last_cycle_start).total_seconds()
        remaining = max(0, self.cycle_time - elapsed)
        return remaining
    
    def get_task_stats(self) -> Dict[str, Dict[str, Any]]:
        """Tüm görev istatistiklerini getir"""
        return {name: task.get_stats() for name, task in self.tasks.items()}
    
    def reset_stats(self):
        """İstatistikleri sıfırla"""
        self.stats = CycleStats()
        self.cycle_durations.clear()
        
        for task in self.tasks.values():
            task.execution_count = 0
            task.success_count = 0
            task.failure_count = 0
            task.last_execution = None
            task.last_result = None
            task.last_error = None
        
        print("Cycle istatistikleri sıfırlandı")
    
    def cleanup_old_screenshots(self, days: int = 7):
        """Eski ekran görüntülerini temizle"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            deleted_count = 0
            
            for filename in os.listdir(self.screenshot_path):
                if filename.endswith('.jpg'):
                    filepath = os.path.join(self.screenshot_path, filename)
                    file_time = datetime.fromtimestamp(os.path.getctime(filepath))
                    
                    if file_time < cutoff_date:
                        os.remove(filepath)
                        deleted_count += 1
            
            print(f"{deleted_count} eski ekran görüntüsü silindi")
            return deleted_count
            
        except Exception as e:
            print(f"Screenshot temizleme hatası: {e}")
            return 0

def create_default_tasks(cycle_manager: CycleManager, camera_configs: List) -> List[str]:
    """Varsayılan görevleri oluştur"""
    created_tasks = []
    
    for camera_config in camera_configs:
        if not camera_config.enabled:
            continue
        
        camera_id = camera_config.id
        
        # Nesne tespit görevi
        detection_task = CycleTask(
            name=f"detection_camera_{camera_id}",
            camera_id=camera_id,
            task_type="detection",
            roi=camera_config.roi,
            enabled=True
        )
        
        if cycle_manager.add_task(detection_task):
            created_tasks.append(detection_task.name)
        
        # Anomali tespit görevi (isteğe bağlı)
        anomaly_task = CycleTask(
            name=f"anomaly_camera_{camera_id}",
            camera_id=camera_id,
            task_type="anomaly",
            roi=camera_config.roi,
            enabled=False  # Varsayılan olarak kapalı
        )
        
        if cycle_manager.add_task(anomaly_task):
            created_tasks.append(anomaly_task.name)
    
    return created_tasks