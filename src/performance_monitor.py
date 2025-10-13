"""
Performans İzleme Modülü
GPU, CPU ve bellek kullanımını izler
"""

import psutil
import torch
import logging
import time
from typing import Dict, Any
import threading

class PerformanceMonitor:
    def __init__(self):
        """Performans izleyici başlatıcı"""
        self.logger = logging.getLogger(__name__)
        self.monitoring = False
        self.monitor_thread = None
        self.performance_data = {
            'cpu_percent': 0,
            'memory_percent': 0,
            'memory_used_mb': 0,
            'gpu_memory_allocated': 0,
            'gpu_memory_cached': 0,
            'gpu_utilization': 0,
            'fps': 0,
            'frame_count': 0,
            'last_update': time.time()
        }
    
    def start_monitoring(self):
        """Performans izlemeyi başlat"""
        if not self.monitoring:
            self.monitoring = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
            self.logger.info("Performans izleme başlatıldı")
    
    def stop_monitoring(self):
        """Performans izlemeyi durdur"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join()
        self.logger.info("Performans izleme durduruldu")
    
    def _monitor_loop(self):
        """Performans izleme döngüsü"""
        while self.monitoring:
            try:
                # CPU ve bellek kullanımı
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                
                self.performance_data['cpu_percent'] = cpu_percent
                self.performance_data['memory_percent'] = memory.percent
                self.performance_data['memory_used_mb'] = memory.used / 1024 / 1024
                
                # GPU kullanımı
                if torch.cuda.is_available():
                    self.performance_data['gpu_memory_allocated'] = torch.cuda.memory_allocated() / 1024 / 1024
                    self.performance_data['gpu_memory_cached'] = torch.cuda.memory_reserved() / 1024 / 1024
                    
                    # GPU utilization (basit hesaplama)
                    try:
                        import nvidia_ml_py3 as nvml
                        nvml.nvmlInit()
                        handle = nvml.nvmlDeviceGetHandleByIndex(0)
                        util = nvml.nvmlDeviceGetUtilizationRates(handle)
                        self.performance_data['gpu_utilization'] = util.gpu
                    except:
                        self.performance_data['gpu_utilization'] = 0
                
                # FPS hesaplama
                current_time = time.time()
                time_diff = current_time - self.performance_data['last_update']
                if time_diff > 0:
                    fps = self.performance_data['frame_count'] / time_diff
                    self.performance_data['fps'] = fps
                    self.performance_data['frame_count'] = 0
                    self.performance_data['last_update'] = current_time
                
                time.sleep(1)  # 1 saniye bekle
                
            except Exception as e:
                self.logger.error(f"Performans izleme hatası: {e}")
                time.sleep(5)
    
    def increment_frame_count(self):
        """Frame sayacını artır"""
        self.performance_data['frame_count'] += 1
    
    def get_performance_data(self) -> Dict[str, Any]:
        """Performans verilerini al"""
        return self.performance_data.copy()
    
    def get_gpu_info(self) -> Dict[str, Any]:
        """GPU bilgilerini al"""
        if not torch.cuda.is_available():
            return {'available': False}
        
        gpu_count = torch.cuda.device_count()
        current_device = torch.cuda.current_device()
        device_name = torch.cuda.get_device_name(current_device)
        
        return {
            'available': True,
            'count': gpu_count,
            'current_device': current_device,
            'device_name': device_name,
            'memory_allocated': torch.cuda.memory_allocated() / 1024 / 1024,
            'memory_cached': torch.cuda.memory_reserved() / 1024 / 1024,
            'max_memory': torch.cuda.get_device_properties(current_device).total_memory / 1024 / 1024
        }
    
    def optimize_for_nvidia_1650ti(self):
        """NVIDIA 1650Ti için optimizasyon ayarları"""
        if not torch.cuda.is_available():
            self.logger.warning("CUDA bulunamadı, GPU optimizasyonu yapılamadı")
            return False
        
        try:
            # GPU bellek ayarları
            torch.cuda.empty_cache()
            
            # Mixed precision için ayarlar
            torch.backends.cudnn.benchmark = True
            torch.backends.cudnn.deterministic = False
            
            # Bellek büyüme ayarları
            torch.cuda.set_per_process_memory_fraction(0.8)  # %80 bellek kullan
            
            self.logger.info("NVIDIA 1650Ti için optimizasyon ayarları uygulandı")
            return True
            
        except Exception as e:
            self.logger.error(f"GPU optimizasyon hatası: {e}")
            return False
    
    def get_recommended_settings(self) -> Dict[str, Any]:
        """Önerilen sistem ayarları"""
        gpu_info = self.get_gpu_info()
        
        if gpu_info['available']:
            # GPU varsa öneriler
            return {
                'max_cameras': 4,
                'frame_resolution': (640, 480),
                'batch_size': 1,
                'model_precision': 'fp16',
                'cycle_time': 3.0,
                'buffer_size': 2
            }
        else:
            # CPU için öneriler
            return {
                'max_cameras': 2,
                'frame_resolution': (320, 240),
                'batch_size': 1,
                'model_precision': 'fp32',
                'cycle_time': 5.0,
                'buffer_size': 1
            }
    
    def check_system_requirements(self) -> Dict[str, bool]:
        """Sistem gereksinimlerini kontrol et"""
        requirements = {
            'python_version': sys.version_info >= (3, 8),
            'cuda_available': torch.cuda.is_available(),
            'opencv_available': True,  # zaten import edildi
            'sufficient_memory': psutil.virtual_memory().total > 4 * 1024**3,  # 4GB+
            'sufficient_cpu_cores': psutil.cpu_count() >= 4
        }
        
        return requirements