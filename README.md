# 🎥 Endüstriyel Yapay Zekâlı Kamera Sistemi

Edge AI tabanlı, bulut bağlantısı gerektirmeyen endüstriyel kamera izleme ve analiz sistemi. NVIDIA GPU desteği ile gerçek zamanlı nesne tespiti, anomali tespiti ve sınıflandırma yapabilir.

## ✨ Özellikler

### 🎯 AI Yetenekleri
- **Nesne Tespiti**: YOLO v8 ile gerçek zamanlı nesne tanıma
- **Anomali Tespiti**: Baseline görüntü ile karşılaştırma yaparak anormallikleri tespit etme
- **Sınıflandırma**: Görüntü sınıflandırma ve kategorileme

### 📹 Kamera Yönetimi
- **4 Kameraya Kadar Destek**: Aynı anda 4 RTSP kamerayı yönetebilme
- **RTSP Protokolü**: Standart IP kameralarla uyumlu
- **Canlı Görüntü**: Kamera görüntülerini açma/kapatma kontrolü
- **ROI (Region of Interest)**: Analiz yapılacak bölgeyi belirleme

### ⚙️ Yapılandırma
- **Cycle Time**: Kullanıcı tanımlı analiz sıklığı (1-3600 saniye)
- **Hedef Sınıflar**: Sadece belirli nesneleri tespit etme
- **Alert Yönetimi**: Tespit sonuçlarına göre otomatik bildirim

### 💻 Donanım
- **NVIDIA GTX 1650 Ti Desteği**: CUDA hızlandırması
- **Edge Computing**: Bulut bağlantısı gerektirmez
- **Screenshot**: Otomatik görüntü kaydetme

## 🚀 Kurulum

### Gereksinimler
- Python 3.8+
- NVIDIA GTX 1650 Ti veya üzeri GPU
- CUDA 11.8+
- 8GB+ RAM

### Adım 1: Depoyu Klonlayın
```bash
git clone <repository-url>
cd <project-directory>
```

### Adım 2: Python Sanal Ortamı Oluşturun
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows
```

### Adım 3: Bağımlılıkları Yükleyin

**CUDA desteği ile (Önerilen - NVIDIA GPU için):**
```bash
# PyTorch CUDA 11.8 versiyonu
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Diğer bağımlılıklar
pip install -r requirements.txt
```

**CPU modu (GPU yoksa):**
```bash
pip install -r requirements.txt
```

### Adım 4: YOLO Modelini İndirin
İlk çalıştırmada model otomatik indirilecektir. Manuel indirmek için:
```bash
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

## 🎮 Kullanım

### Sunucuyu Başlatın
```bash
python -m backend.main
```

veya

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Web Arayüzü
Tarayıcınızda açın:
```
http://localhost:8000
```

## 📖 Kullanım Kılavuzu

### 1. Kamera Ekleme
1. **"Kamera Ekle"** butonuna tıklayın
2. Kamera bilgilerini girin:
   - **Kamera ID**: 0-3 arası (benzersiz)
   - **Kamera Adı**: Tanımlayıcı isim
   - **RTSP URL**: `rtsp://username:password@ip:port/stream`
   - **AI Görevi**: Nesne tespiti, Anomali tespiti veya Sınıflandırma
   - **Cycle Time**: Analiz sıklığı (saniye)
   - **Hedef Sınıflar**: (Opsiyonel) person, car, truck vb.
   - **ROI**: (Opsiyonel) Analiz bölgesi koordinatları

3. **"Kaydet"** butonuna tıklayın

### 2. Canlı Görüntü
- **▶️ Başlat**: Canlı görüntüyü açar
- **⏸️ Durdur**: Canlı görüntüyü kapatır (analiz devam eder)
- **📷 Snapshot**: Anlık görüntü indirir

### 3. Anomali Tespiti
Anomali tespiti kullanıyorsanız:
1. Normal durumda kamerayı konumlandırın
2. **🎯 Baseline** butonuna tıklayarak referans görüntüyü kaydedin
3. Sistem artık bu baseline'dan sapmaları tespit edecektir

### 4. ROI (İlgi Bölgesi)
Sadece belirli bir bölgeyi analiz etmek için:
- Kamera düzenlerken ROI koordinatlarını girin
- X, Y: Sol üst köşe koordinatları
- Genişlik, Yükseklik: Bölge boyutu

### 5. Alert Geçmişi
Sağ panelde:
- Son tespitler görüntülenir
- Alert geçmişi takip edilir
- Tespit detayları gösterilir

## 🏗️ Proje Yapısı

```
.
├── backend/
│   ├── api/
│   │   └── routes.py          # FastAPI endpoint'leri
│   ├── core/
│   │   ├── camera_manager.py  # RTSP kamera yönetimi
│   │   ├── ai_processor.py    # AI model ve inference
│   │   └── processor.py       # Ana işleme mantığı
│   ├── models/
│   │   └── camera.py          # Pydantic veri modelleri
│   ├── config.py              # Sistem konfigürasyonu
│   └── main.py                # Ana uygulama
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css      # Stil dosyası
│   │   └── js/
│   │       └── app.js         # Frontend mantığı
│   └── templates/
│       └── index.html         # Ana sayfa
├── data/
│   ├── screenshots/           # Kaydedilen görüntüler
│   └── logs/                  # Log dosyaları
├── ai_models/                 # AI model dosyaları
├── requirements.txt           # Python bağımlılıkları
└── README.md
```

## 🔧 Konfigürasyon

`backend/config.py` dosyasında:

```python
# Kamera ayarları
MAX_CAMERAS = 4
DEFAULT_CYCLE_TIME = 5

# AI Model ayarları
DEVICE = "cuda"  # veya "cpu"
CONFIDENCE_THRESHOLD = 0.5
IOU_THRESHOLD = 0.45

# API ayarları
HOST = "0.0.0.0"
PORT = 8000
```

## 🎯 RTSP URL Örnekleri

### Hikvision
```
rtsp://admin:password@192.168.1.64:554/Streaming/Channels/101
```

### Dahua
```
rtsp://admin:password@192.168.1.108:554/cam/realmonitor?channel=1&subtype=0
```

### Axis
```
rtsp://root:password@192.168.1.100/axis-media/media.amp
```

### Generic IP Camera
```
rtsp://username:password@ip:port/stream
```

## 📊 API Endpoints

### Kamera Yönetimi
- `GET /api/cameras` - Tüm kameraları listele
- `POST /api/cameras` - Yeni kamera ekle
- `PUT /api/cameras/{id}` - Kamera güncelle
- `DELETE /api/cameras/{id}` - Kamera sil
- `GET /api/cameras/{id}/status` - Kamera durumu

### Görüntü
- `GET /api/cameras/{id}/stream` - Canlı MJPEG stream
- `GET /api/cameras/{id}/snapshot` - Anlık görüntü
- `POST /api/cameras/{id}/live_view/{action}` - Canlı görüntü aç/kapat

### Analiz
- `GET /api/cameras/{id}/latest_result` - Son analiz sonucu
- `GET /api/cameras/{id}/alerts` - Alert geçmişi
- `POST /api/cameras/{id}/baseline` - Anomali baseline ayarla

### Sistem
- `GET /api/system/status` - Sistem durumu

## 🐛 Sorun Giderme

### CUDA Hatası
```bash
# CUDA versiyonunu kontrol edin
nvidia-smi

# Doğru PyTorch versiyonunu yükleyin
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### RTSP Bağlantı Hatası
- Kamera IP adresini ping atarak kontrol edin
- Kullanıcı adı/şifre doğruluğunu kontrol edin
- Firewall ayarlarını kontrol edin
- VLC ile RTSP URL'sini test edin

### Düşük FPS
- Cycle time'ı artırın
- Daha küçük bir YOLO modeli kullanın (yolov8n.pt)
- ROI kullanarak analiz alanını küçültün
- GPU kullanımını kontrol edin

## 🔒 Güvenlik

- Sistem local network'te çalışacak şekilde tasarlanmıştır
- Production kullanımı için:
  - API authentication ekleyin
  - HTTPS kullanın
  - Firewall kuralları ayarlayın
  - Güçlü şifreler kullanın

## 📝 Lisans

Bu proje özel kullanım içindir.

## 🤝 Katkıda Bulunma

Katkılar memnuniyetle karşılanır! Lütfen pull request gönderin.

## 📧 İletişim

Sorularınız için issue açabilirsiniz.

## 🙏 Teşekkürler

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- [FastAPI](https://fastapi.tiangolo.com/)
- [OpenCV](https://opencv.org/)
- [PyTorch](https://pytorch.org/)
