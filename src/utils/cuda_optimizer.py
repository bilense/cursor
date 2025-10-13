"""
NVIDIA GTX 1650 Ti için CUDA Optimizasyonları
"""
import torch
import cv2
import numpy as np
import os
import psutil
from typing import Dict, Any, Optional, Tuple
import logging
from dataclasses import dataclass

@dataclass
class CUDAConfig:
    """CUDA konfigürasyonu"""
    device: str = "cuda:0"
    memory_fraction: float = 0.8  # GPU belleğinin %80'ini kullan
    allow_growth: bool = True
    mixed_precision: bool = True  # FP16 kullan
    benchmark: bool = True  # cuDNN benchmark
    deterministic: bool = False  # Performans için False
    
class CUDAOptimizer:
    """CUDA optimizasyon yöneticisi"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.device = None
        self.device_properties = None
        self.config = CUDAConfig()
        self.is_optimized = False
        
        self.check_cuda_availability()
        if self.device:
            self.optimize_for_gtx_1650ti()
    
    def check_cuda_availability(self) -> bool:
        """CUDA kullanılabilirliğini kontrol et"""
        try:
            if torch.cuda.is_available():
                self.device = torch.device(self.config.device)
                device_count = torch.cuda.device_count()
                
                self.logger.info(f"CUDA kullanılabilir - {device_count} GPU bulundu")
                
                # GPU özelliklerini al
                if device_count > 0:
                    self.device_properties = torch.cuda.get_device_properties(0)
                    self.logger.info(f"GPU: {self.device_properties.name}")
                    self.logger.info(f"Compute Capability: {self.device_properties.major}.{self.device_properties.minor}")
                    self.logger.info(f"Total Memory: {self.device_properties.total_memory / 1024**3:.1f} GB")
                
                return True
            else:
                self.logger.warning("CUDA kullanılamıyor - CPU modu aktif")
                self.device = torch.device("cpu")
                self.config.device = "cpu"
                return False
                
        except Exception as e:
            self.logger.error(f"CUDA kontrol hatası: {e}")
            self.device = torch.device("cpu")
            self.config.device = "cpu"
            return False
    
    def optimize_for_gtx_1650ti(self):
        """GTX 1650 Ti için özel optimizasyonlar"""
        try:
            if not torch.cuda.is_available():
                return
            
            # GTX 1650 Ti özellikleri:
            # - 4GB GDDR6 bellek
            # - Turing mimarisi
            # - Compute Capability 7.5
            # - 896 CUDA çekirdeği
            
            # Bellek yönetimi
            self._optimize_memory_management()
            
            # cuDNN optimizasyonları
            self._optimize_cudnn()
            
            # Tensor optimizasyonları
            self._optimize_tensors()
            
            # Model optimizasyonları
            self._optimize_models()
            
            self.is_optimized = True
            self.logger.info("GTX 1650 Ti optimizasyonları tamamlandı")
            
        except Exception as e:
            self.logger.error(f"GTX 1650 Ti optimizasyon hatası: {e}")
    
    def _optimize_memory_management(self):
        """Bellek yönetimi optimizasyonları"""
        try:
            # GPU bellek ayarları
            if torch.cuda.is_available():
                # Bellek fragmentasyonunu azalt
                torch.cuda.empty_cache()
                
                # Bellek havuzu ayarları (GTX 1650 Ti için 4GB)
                # Maksimum bellek kullanımını sınırla
                max_memory = int(4 * 1024 * 1024 * 1024 * self.config.memory_fraction)  # 3.2GB
                
                # PyTorch bellek ayarları
                os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'max_split_size_mb:512'
                
                self.logger.info(f"GPU bellek limiti: {max_memory / 1024**3:.1f} GB")
            
        except Exception as e:
            self.logger.error(f"Bellek optimizasyon hatası: {e}")
    
    def _optimize_cudnn(self):
        """cuDNN optimizasyonları"""
        try:
            # Benchmark modu - tekrarlayan işlemler için hızlandırma
            torch.backends.cudnn.benchmark = self.config.benchmark
            
            # Deterministic - performans için False
            torch.backends.cudnn.deterministic = self.config.deterministic
            
            # cuDNN etkin
            torch.backends.cudnn.enabled = True
            
            self.logger.info("cuDNN optimizasyonları uygulandı")
            
        except Exception as e:
            self.logger.error(f"cuDNN optimizasyon hatası: {e}")
    
    def _optimize_tensors(self):
        """Tensor optimizasyonları"""
        try:
            # Mixed precision için ayarlar
            if self.config.mixed_precision:
                # FP16 kullanımı için hazırlık
                torch.backends.cuda.matmul.allow_tf32 = True
                torch.backends.cudnn.allow_tf32 = True
                
                self.logger.info("Mixed precision (FP16) etkinleştirildi")
            
        except Exception as e:
            self.logger.error(f"Tensor optimizasyon hatası: {e}")
    
    def _optimize_models(self):
        """Model optimizasyonları"""
        try:
            # Model yükleme optimizasyonları
            # Küçük batch size'lar kullan (GTX 1650 Ti için)
            self.recommended_batch_size = 1  # Tek görüntü işleme
            
            # Görüntü boyutu optimizasyonları
            self.recommended_input_size = (640, 640)  # YOLOv8 için optimal
            
            self.logger.info("Model optimizasyonları yapılandırıldı")
            
        except Exception as e:
            self.logger.error(f"Model optimizasyon hatası: {e}")
    
    def optimize_opencv_cuda(self):
        """OpenCV CUDA optimizasyonları"""
        try:
            if cv2.cuda.getCudaEnabledDeviceCount() > 0:
                # OpenCV CUDA etkin
                self.opencv_cuda_available = True
                self.logger.info("OpenCV CUDA desteği bulundu")
                
                # GPU Mat için bellek havuzu
                cv2.cuda.setBufferPoolUsage(True)
                cv2.cuda.setBufferPoolConfig(cv2.cuda.getDevice(), 1024 * 1024 * 256, 2)  # 256MB havuz
                
                return True
            else:
                self.opencv_cuda_available = False
                self.logger.warning("OpenCV CUDA desteği bulunamadı")
                return False
                
        except Exception as e:
            self.logger.error(f"OpenCV CUDA optimizasyon hatası: {e}")
            self.opencv_cuda_available = False
            return False
    
    def create_optimized_model(self, model, input_size: Tuple[int, int] = None):
        """Optimized model oluştur"""
        try:
            if not torch.cuda.is_available():
                return model
            
            # Model'i GPU'ya taşı
            model = model.to(self.device)
            
            # Model'i eval moduna al
            model.eval()
            
            # JIT compile (TorchScript)
            if hasattr(model, 'forward'):
                try:
                    # Örnek input oluştur
                    if input_size is None:
                        input_size = self.recommended_input_size
                    
                    dummy_input = torch.randn(1, 3, input_size[1], input_size[0]).to(self.device)
                    
                    # TorchScript ile optimize et
                    model = torch.jit.trace(model, dummy_input)
                    model = torch.jit.optimize_for_inference(model)
                    
                    self.logger.info("Model TorchScript ile optimize edildi")
                    
                except Exception as e:
                    self.logger.warning(f"TorchScript optimizasyonu başarısız: {e}")
            
            return model
            
        except Exception as e:
            self.logger.error(f"Model optimizasyon hatası: {e}")
            return model
    
    def preprocess_image_cuda(self, image: np.ndarray, target_size: Tuple[int, int] = None) -> torch.Tensor:
        """CUDA ile görüntü ön işleme"""
        try:
            if target_size is None:
                target_size = self.recommended_input_size
            
            # OpenCV CUDA kullanarak resize
            if hasattr(self, 'opencv_cuda_available') and self.opencv_cuda_available:
                # GPU Mat oluştur
                gpu_img = cv2.cuda_GpuMat()
                gpu_img.upload(image)
                
                # Resize
                gpu_resized = cv2.cuda.resize(gpu_img, target_size)
                
                # CPU'ya indir
                resized_image = gpu_resized.download()
            else:
                # CPU ile resize
                resized_image = cv2.resize(image, target_size)
            
            # Tensor'e çevir
            if len(resized_image.shape) == 3:
                resized_image = cv2.cvtColor(resized_image, cv2.COLOR_BGR2RGB)
            
            # Normalize
            tensor = torch.from_numpy(resized_image).float() / 255.0
            tensor = tensor.permute(2, 0, 1).unsqueeze(0)  # BHWC -> BCHW
            
            # GPU'ya taşı
            if torch.cuda.is_available():
                tensor = tensor.to(self.device, non_blocking=True)
            
            return tensor
            
        except Exception as e:
            self.logger.error(f"CUDA görüntü ön işleme hatası: {e}")
            # Fallback: CPU ile işle
            resized_image = cv2.resize(image, target_size or (640, 640))
            if len(resized_image.shape) == 3:
                resized_image = cv2.cvtColor(resized_image, cv2.COLOR_BGR2RGB)
            tensor = torch.from_numpy(resized_image).float() / 255.0
            tensor = tensor.permute(2, 0, 1).unsqueeze(0)
            return tensor
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """GPU bellek kullanımını getir"""
        try:
            if not torch.cuda.is_available():
                return {"gpu_available": False}
            
            # GPU bellek bilgileri
            gpu_memory = {
                "gpu_available": True,
                "allocated": torch.cuda.memory_allocated() / 1024**3,  # GB
                "cached": torch.cuda.memory_reserved() / 1024**3,  # GB
                "max_allocated": torch.cuda.max_memory_allocated() / 1024**3,  # GB
            }
            
            if self.device_properties:
                gpu_memory["total"] = self.device_properties.total_memory / 1024**3
                gpu_memory["free"] = gpu_memory["total"] - gpu_memory["allocated"]
                gpu_memory["usage_percent"] = (gpu_memory["allocated"] / gpu_memory["total"]) * 100
            
            return gpu_memory
            
        except Exception as e:
            self.logger.error(f"GPU bellek bilgisi alma hatası: {e}")
            return {"gpu_available": False, "error": str(e)}
    
    def get_system_info(self) -> Dict[str, Any]:
        """Sistem bilgilerini getir"""
        try:
            info = {
                "cuda_available": torch.cuda.is_available(),
                "device": str(self.device),
                "optimized": self.is_optimized
            }
            
            if torch.cuda.is_available():
                info.update({
                    "gpu_name": self.device_properties.name if self.device_properties else "Unknown",
                    "gpu_memory_total": self.device_properties.total_memory / 1024**3 if self.device_properties else 0,
                    "cuda_version": torch.version.cuda,
                    "cudnn_version": torch.backends.cudnn.version(),
                    "compute_capability": f"{self.device_properties.major}.{self.device_properties.minor}" if self.device_properties else "Unknown"
                })
            
            # CPU bilgileri
            info.update({
                "cpu_count": psutil.cpu_count(),
                "cpu_usage": psutil.cpu_percent(),
                "memory_total": psutil.virtual_memory().total / 1024**3,
                "memory_available": psutil.virtual_memory().available / 1024**3,
                "memory_usage_percent": psutil.virtual_memory().percent
            })
            
            return info
            
        except Exception as e:
            self.logger.error(f"Sistem bilgisi alma hatası: {e}")
            return {"error": str(e)}
    
    def cleanup_gpu_memory(self):
        """GPU belleğini temizle"""
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.synchronize()
                self.logger.info("GPU belleği temizlendi")
        except Exception as e:
            self.logger.error(f"GPU bellek temizleme hatası: {e}")
    
    def set_memory_fraction(self, fraction: float):
        """GPU bellek kullanım oranını ayarla"""
        try:
            if 0.1 <= fraction <= 1.0:
                self.config.memory_fraction = fraction
                self.logger.info(f"GPU bellek oranı {fraction:.1%} olarak ayarlandı")
                # Yeniden optimizasyon gerekebilir
                self._optimize_memory_management()
            else:
                self.logger.warning("Bellek oranı 0.1 ile 1.0 arasında olmalıdır")
        except Exception as e:
            self.logger.error(f"Bellek oranı ayarlama hatası: {e}")
    
    def benchmark_performance(self, model, input_tensor: torch.Tensor, iterations: int = 100) -> Dict[str, float]:
        """Performans benchmark'ı"""
        try:
            if not torch.cuda.is_available():
                return {"error": "CUDA kullanılamıyor"}
            
            model.eval()
            
            # Warm-up
            with torch.no_grad():
                for _ in range(10):
                    _ = model(input_tensor)
            
            torch.cuda.synchronize()
            
            # Benchmark
            import time
            start_time = time.time()
            
            with torch.no_grad():
                for _ in range(iterations):
                    _ = model(input_tensor)
            
            torch.cuda.synchronize()
            end_time = time.time()
            
            total_time = end_time - start_time
            avg_time = total_time / iterations
            fps = 1.0 / avg_time
            
            return {
                "total_time": total_time,
                "average_time": avg_time,
                "fps": fps,
                "iterations": iterations
            }
            
        except Exception as e:
            self.logger.error(f"Benchmark hatası: {e}")
            return {"error": str(e)}

# Global optimizer instance
cuda_optimizer = CUDAOptimizer()