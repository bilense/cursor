# Endüstriyel AI Kamera Sistemi

Bu proje, endüstriyel ortamlarda kullanılmak üzere tasarlanmış yapay zekalı kamera sistemidir. RTSP protokolü ile kameralara bağlanarak nesne tespiti, anomali tespiti ve sınıflandırma işlemleri gerçekleştirir.

## 🚀 Özellikler

- **4 Kameraya Kadar Destek**: Eşzamanlı olarak 4 kameraya kadar bağlantı
- **RTSP Protokolü**: Endüstriyel IP kameralar ile uyumlu
- **AI Yetenekleri**: 
  - Nesne tespiti (YOLOv8)
  - Görüntü sınıflandırma (ResNet50, MobileNet)
  - Anomali tespiti (Isolation Forest)
- **ROI Desteği**: Her kamera için özelleştirilebilir ilgi alanları
- **Otomatik Cycle**: Kullanıcı tanımlı aralıklarla otomatik görüntü analizi
- **Bildirim Sistemi**: Gerçek zamanlı uyarılar ve raporlama
- **NVIDIA GPU Desteği**: GTX 1650 Ti optimizasyonları
- **Offline Çalışma**: İnternet bağlantısı gerektirmez

## 🛠️ Sistem Gereksinimleri

### Minimum Gereksinimler
- **İşletim Sistemi**: Windows 10/11, Linux Ubuntu 18.04+
- **Python**: 3.8 veya üzeri
- **RAM**: 8 GB (16 GB önerilen)
- **GPU**: NVIDIA GTX 1650 Ti (4GB VRAM)
- **Depolama**: 10 GB boş alan

### Önerilen Gereksinimler
- **RAM**: 16 GB veya üzeri
- **GPU**: NVIDIA RTX serisi
- **Depolama**: SSD ile 20 GB boş alan

## 📦 Kurulum

### 1. Projeyi İndirin
```bash
git clone <repository-url>
cd industrial-ai-camera-system
```

### 2. Python Sanal Ortamı Oluşturun
```bash
python -m venv venv

# Windows
venv\\Scripts\\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Gerekli Paketleri Yükleyin
```bash
pip install -r requirements.txt
```

### 4. CUDA Kurulumu (NVIDIA GPU için)
NVIDIA GPU kullanıyorsanız, CUDA Toolkit'i yükleyin:
- [CUDA Toolkit 11.8](https://developer.nvidia.com/cuda-11-8-0-download-archive)
- [cuDNN 8.7](https://developer.nvidia.com/cudnn)

### 5. Konfigürasyon
İlk çalıştırmada otomatik olarak `config.yaml` dosyası oluşturulacaktır.

## 🎯 Kullanım

### Uygulamayı Başlatma
```bash
python src/main.py
```

### Kamera Konfigürasyonu
1. Uygulamayı başlattıktan sonra kamera ayarlarına gidin
2. RTSP URL'lerini girin (örnek: `rtsp://192.168.1.100:554/stream1`)
3. Kamera isimlerini belirleyin
4. "Bağlan" butonuna tıklayın

### ROI (İlgi Alanı) Ayarlama
1. Kameraya bağlandıktan sonra "ROI Seç" butonuna tıklayın
2. Kamera görüntüsü üzerinde fare ile alan seçin
3. Seçim tamamlandığında ROI otomatik olarak kaydedilir

### Cycle Ayarları
1. Sağ panelden cycle süresini ayarlayın (saniye)
2. "Başlat" butonuna tıklayarak otomatik analizi başlatın
3. "Manuel Cycle" ile tek seferlik analiz yapabilirsiniz

### AI Görev Türleri
- **Detection**: Nesneleri tespit eder ve sınırlar
- **Classification**: Görüntüyü kategorilere ayırır  
- **Anomaly**: Normal olmayan durumları tespit eder

## 📁 Proje Yapısı

```
industrial-ai-camera-system/
├── src/
│   ├── ai/                 # AI modelleri
│   ├── camera/            # Kamera yönetimi
│   ├── config/            # Konfigürasyon
│   ├── gui/               # Kullanıcı arayüzü
│   ├── utils/             # Yardımcı araçlar
│   └── main.py           # Ana uygulama
├── models/               # AI model dosyaları
├── data/
│   ├── screenshots/      # Ekran görüntüleri
│   └── logs/            # Log dosyaları
├── requirements.txt      # Python bağımlılıkları
└── config.yaml          # Ana konfigürasyon
```

## ⚙️ Konfigürasyon Dosyası

`config.yaml` dosyası sistem ayarlarını içerir:

```yaml
cameras:
  - id: 1
    name: "Kamera 1"
    rtsp_url: "rtsp://192.168.1.100:554/stream1"
    enabled: true
    roi:
      x: 0
      y: 0
      width: 640
      height: 480

ai:
  detection_model: "yolov8n.pt"
  classification_model: "resnet50"
  anomaly_threshold: 0.7
  confidence_threshold: 0.5
  use_cuda: true
  device: "cuda:0"

system:
  max_cameras: 4
  cycle_time: 5
  screenshot_path: "data/screenshots"
  log_path: "data/logs"
  model_path: "models"
```

## 🔧 Gelişmiş Ayarlar

### GPU Bellek Optimizasyonu
GTX 1650 Ti için bellek kullanımını optimize etmek için:

```python
from src.utils.cuda_optimizer import cuda_optimizer

# Bellek oranını ayarla (%80)
cuda_optimizer.set_memory_fraction(0.8)

# Bellek kullanımını kontrol et
memory_info = cuda_optimizer.get_memory_usage()
print(memory_info)
```

### Özel AI Modelleri
Kendi modellerinizi eklemek için `src/ai/models.py` dosyasını düzenleyin.

### Bildirim Kuralları
Özel bildirim kuralları eklemek için `src/utils/notification_system.py` dosyasını inceleyin.

## 📊 Performans İpuçları

### GTX 1650 Ti için Optimizasyonlar
- Batch size'ı 1 tutun
- Görüntü boyutunu 640x640 ile sınırlayın
- FP16 precision kullanın
- Bellek kullanımını %80 ile sınırlayın

### Genel Optimizasyonlar
- SSD kullanın
- Yeterli RAM bulundurun (16GB+)
- Ağ bağlantısını stabil tutun
- Düzenli olarak log dosyalarını temizleyin

## 🐛 Sorun Giderme

### Yaygın Sorunlar

**1. CUDA Bulunamadı Hatası**
```bash
# CUDA yolu kontrol edin
echo $CUDA_HOME
export CUDA_HOME=/usr/local/cuda

# PyTorch CUDA versiyonunu kontrol edin
python -c "import torch; print(torch.cuda.is_available())"
```

**2. Kamera Bağlantı Hatası**
- RTSP URL'nin doğru olduğunu kontrol edin
- Kamera ile ağ bağlantısını test edin
- Firewall ayarlarını kontrol edin

**3. Bellek Hatası**
- Batch size'ı azaltın
- Görüntü çözünürlüğünü düşürün
- GPU bellek oranını azaltın

**4. Yavaş Performans**
- CUDA sürücülerini güncelleyin
- Model optimizasyonlarını etkinleştirin
- Gereksiz uygulamaları kapatın

### Log Dosyaları
Hata ayıklama için log dosyalarını kontrol edin:
- `data/logs/application.log` - Genel uygulama logları
- `data/logs/notifications.log` - Bildirim logları

## 📈 Monitoring ve Raporlama

### Sistem Durumu
Sistem durumunu kontrol etmek için:
```python
# Kamera durumları
camera_info = app_controller.get_camera_info()

# Cycle istatistikleri  
cycle_status = app_controller.get_cycle_status()

# GPU kullanımı
gpu_info = cuda_optimizer.get_memory_usage()
```

### Bildirim Geçmişi
Bildirim geçmişi SQLite veritabanında saklanır:
- Dosya: `data/notifications.db`
- 30 günlük geçmiş tutulur
- Web arayüzü ile görüntülenebilir

## 🔒 Güvenlik

### Ağ Güvenliği
- RTSP bağlantıları için güvenli ağ kullanın
- Kamera şifrelerini güçlü tutun
- VPN kullanımını düşünün

### Veri Güvenliği
- Ekran görüntüleri yerel olarak saklanır
- Kişisel veriler işlenmez
- GDPR uyumlu tasarım

## 🤝 Katkıda Bulunma

1. Projeyi fork edin
2. Feature branch oluşturun (`git checkout -b feature/yeni-ozellik`)
3. Değişikliklerinizi commit edin (`git commit -am 'Yeni özellik eklendi'`)
4. Branch'inizi push edin (`git push origin feature/yeni-ozellik`)
5. Pull Request oluşturun

## 📄 Lisans

Bu proje MIT lisansı altında lisanslanmıştır. Detaylar için `LICENSE` dosyasına bakın.

## 📞 Destek

Sorularınız için:
- GitHub Issues kullanın
- Dokümantasyonu inceleyin
- Log dosyalarını kontrol edin

## 🔄 Güncellemeler

### v1.0.0 (2024-10-13)
- İlk sürüm
- 4 kamera desteği
- RTSP protokolü
- AI modelleri entegrasyonu
- GTX 1650 Ti optimizasyonları
- PyQt5 GUI
- Bildirim sistemi
- ROI desteği
- Cycle yönetimi

---

**Not**: Bu sistem endüstriyel kullanım için tasarlanmıştır. Üretim ortamında kullanmadan önce kapsamlı testler yapın.