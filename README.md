# Endüstriyel AI Kamera Sistemi

NVIDIA 1650Ti GPU desteği ile çalışan, 4 kameraya kadar RTSP bağlantısı yapabilen, nesne tespiti, anomali tespiti ve sınıflandırma yapabilen endüstriyel yapay zeka kamera sistemi.

## Özellikler

### 🎥 Kamera Yönetimi
- **4 kameraya kadar RTSP desteği**
- **Canlı görüntü görüntüleme** (açma/kapama)
- **ROI (Region of Interest) seçimi** ve yönetimi
- **Gerçek zamanlı kamera durumu** izleme

### 🤖 AI Modelleri
- **Nesne Tespiti**: YOLO v8 ile gerçek zamanlı nesne tespiti
- **Anomali Tespiti**: Isolation Forest ile anomali tespiti
- **Sınıflandırma**: Özelleştirilebilir sınıflandırma modelleri
- **NVIDIA GPU desteği** (CUDA)

### 🔔 Bildirim Sistemi
- **Email bildirimleri** (SMTP)
- **Ses uyarıları**
- **Log kayıtları**
- **Özelleştirilebilir bildirim türleri**

### ⚙️ Sistem Özellikleri
- **Cycle time ayarlanabilir** (1-60 saniye)
- **Performans izleme** (CPU, GPU, bellek)
- **Konfigürasyon yönetimi** (YAML)
- **Grafik kullanıcı arayüzü** (PyQt5)
- **Bulut bağlantısı yok** (offline çalışma)

## Sistem Gereksinimleri

### Donanım
- **NVIDIA GeForce GTX 1650Ti** (önerilen)
- **8GB RAM** (minimum)
- **4 CPU çekirdeği** (minimum)
- **RTSP destekli kameralar**

### Yazılım
- **Python 3.8+**
- **CUDA 11.0+** (GPU için)
- **Ubuntu 20.04+** (önerilen)
- **OpenCV 4.8+**

## Kurulum

### 1. Depoyu klonlayın
```bash
git clone <repository-url>
cd industrial-ai-camera-system
```

### 2. Sanal ortam oluşturun
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows
```

### 3. Bağımlılıkları yükleyin
```bash
pip install -r requirements.txt
```

### 4. CUDA kurulumu (GPU için)
```bash
# CUDA 11.8 kurulumu (Ubuntu)
wget https://developer.download.nvidia.com/compute/cuda/11.8.0/local_installers/cuda_11.8.0_520.61.05_linux.run
sudo sh cuda_11.8.0_520.61.05_linux.run

# PyTorch CUDA sürümü
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 5. Konfigürasyonu ayarlayın
```bash
cp config.yaml config_local.yaml
# config_local.yaml dosyasını düzenleyin
```

## Kullanım

### Sistem Başlatma
```bash
python main.py
```

### Test Çalıştırma
```bash
python test_system.py
```

### Konfigürasyon Yönetimi
```python
from src.config_manager import ConfigManager

config_manager = ConfigManager("config.yaml")

# Kamera ayarlarını güncelle
camera_settings = {
    'rtsp_url': 'rtsp://admin:password@192.168.1.100:554/stream1',
    'enabled': True,
    'roi': [100, 100, 400, 300]
}
config_manager.update_camera_config('camera_1', camera_settings)
config_manager.save_config()
```

## Konfigürasyon

### Kamera Ayarları
```yaml
cameras:
  camera_1:
    rtsp_url: "rtsp://admin:password@192.168.1.100:554/stream1"
    enabled: true
    roi: [100, 100, 400, 300]  # [x, y, width, height]
```

### AI Model Ayarları
```yaml
ai_models:
  object_detection:
    model_path: "yolov8n.pt"
    confidence_threshold: 0.5
    enabled: true
  anomaly_detection:
    model_path: "anomaly_model.pkl"
    threshold: 0.8
    enabled: true
```

### Sistem Ayarları
```yaml
system:
  cycle_time: 5.0  # saniye
  max_cameras: 4
  gpu_device: 0
  log_level: "INFO"
```

## API Kullanımı

### Kamera Yönetimi
```python
from src.camera_manager import CameraManager

camera_manager = CameraManager(config)

# Kameraları başlat
camera_manager.initialize_cameras()

# Frame yakala
frames = camera_manager.capture_frames()

# ROI uygula
roi_frame = camera_manager.apply_roi('camera_1', frame)
```

### AI İşlemleri
```python
from src.ai_processor import AIProcessor

ai_processor = AIProcessor(config)

# Modelleri yükle
ai_processor.load_models()

# Frame işle
detections = ai_processor.process_frame(frame, 'camera_1')
```

### Bildirim Sistemi
```python
from src.notification_system import NotificationSystem

notification_system = NotificationSystem(config)

# Bildirim gönder
detection = {
    'type': 'object_detection',
    'class': 'person',
    'confidence': 0.85
}
notification_system.send_notification('camera_1', detection)
```

## Performans Optimizasyonu

### NVIDIA 1650Ti için Öneriler
- **Frame çözünürlüğü**: 640x480
- **Batch size**: 1
- **Model precision**: FP16
- **Cycle time**: 3-5 saniye
- **Maksimum kamera**: 4

### CPU Optimizasyonu
- **Frame çözünürlüğü**: 320x240
- **Maksimum kamera**: 2
- **Cycle time**: 5-10 saniye

## Sorun Giderme

### Kamera Bağlantı Sorunları
1. RTSP URL'ini kontrol edin
2. Ağ bağlantısını test edin
3. Kamera kimlik bilgilerini doğrulayın

### GPU Sorunları
1. CUDA kurulumunu kontrol edin
2. GPU sürücülerini güncelleyin
3. PyTorch CUDA sürümünü doğrulayın

### Performans Sorunları
1. Cycle time'ı artırın
2. Frame çözünürlüğünü azaltın
3. Kamera sayısını azaltın

## Log Dosyaları

- **Sistem logları**: `ai_camera_system.log`
- **Tespit görüntüleri**: `./detections/`
- **Konfigürasyon backup'ları**: `./config_backups/`

## Katkıda Bulunma

1. Fork yapın
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit yapın (`git commit -m 'Add amazing feature'`)
4. Push yapın (`git push origin feature/amazing-feature`)
5. Pull Request oluşturun

## Lisans

Bu proje MIT lisansı altında lisanslanmıştır. Detaylar için `LICENSE` dosyasına bakın.

## Destek

Sorunlar için GitHub Issues kullanın veya iletişime geçin.

## Sürüm Geçmişi

### v1.0.0
- İlk sürüm
- 4 kamera desteği
- YOLO nesne tespiti
- Anomali tespiti
- Sınıflandırma
- RTSP desteği
- GUI arayüzü
- Bildirim sistemi