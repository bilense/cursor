# 📁 Proje Yapısı

```
industrial-ai-camera/
│
├── 📁 backend/                      # Backend uygulaması
│   ├── 📁 api/                      # API endpoint'leri
│   │   ├── __init__.py
│   │   └── routes.py                # FastAPI route tanımları
│   │
│   ├── 📁 core/                     # Çekirdek modüller
│   │   ├── __init__.py
│   │   ├── camera_manager.py       # Kamera yönetimi ve RTSP bağlantısı
│   │   ├── ai_processor.py         # AI model yönetimi ve inference
│   │   └── processor.py            # Ana işleme ve cycle time yönetimi
│   │
│   ├── 📁 models/                   # Veri modelleri
│   │   ├── __init__.py
│   │   └── camera.py               # Pydantic modelleri
│   │
│   ├── __init__.py
│   ├── config.py                   # Sistem konfigürasyonu
│   └── main.py                     # FastAPI ana uygulama
│
├── 📁 frontend/                     # Web arayüzü
│   ├── 📁 static/                   # Statik dosyalar
│   │   ├── 📁 css/
│   │   │   └── style.css           # Stil dosyası
│   │   └── 📁 js/
│   │       └── app.js              # Frontend JavaScript
│   │
│   └── 📁 templates/                # HTML şablonları
│       └── index.html              # Ana sayfa
│
├── 📁 data/                         # Veri dizini
│   ├── 📁 screenshots/              # Kaydedilen görüntüler
│   │   ├── camera_0_*.jpg
│   │   └── camera_0_*_annotated.jpg
│   └── 📁 logs/                     # Log dosyaları
│       └── system.log
│
├── 📁 ai_models/                    # AI model dosyaları
│   └── yolov8n.pt                  # YOLO model (otomatik indirilir)
│
├── 📄 requirements.txt              # Python bağımlılıkları
├── 📄 setup.py                      # Setup script
├── 📄 README.md                     # Ana dokümantasyon
├── 📄 KULLANIM_KILAVUZU.md         # Detaylı kullanım kılavuzu
├── 📄 PROJECT_STRUCTURE.md          # Bu dosya
├── 📄 DOCKER_KULLANIMI.md          # Docker kullanım kılavuzu
│
├── 📄 .gitignore                    # Git ignore dosyası
├── 📄 config.example.env            # Örnek konfigürasyon
│
├── 🔧 test_system.py                # Sistem test script
├── 🚀 run.sh                        # Başlatma script (Linux/Mac)
│
├── 🐳 Dockerfile                    # Docker image tanımı
└── 🐳 docker-compose.yml            # Docker Compose konfigürasyonu
```

## Modül Açıklamaları

### Backend Modülleri

#### `backend/api/routes.py`
- **Amaç**: FastAPI REST API endpoint'leri
- **İçerik**:
  - Kamera CRUD işlemleri
  - Canlı görüntü streaming
  - ROI yönetimi
  - Alert sorgulama
  - Sistem durumu

#### `backend/core/camera_manager.py`
- **Amaç**: RTSP kamera yönetimi
- **Sınıflar**:
  - `CameraStream`: Tek kamera stream yönetimi
  - `CameraManager`: Çoklu kamera yönetimi
- **Özellikler**:
  - RTSP bağlantı yönetimi
  - Frame okuma (threading ile)
  - Canlı görüntü kontrolü

#### `backend/core/ai_processor.py`
- **Amaç**: AI model yönetimi ve inference
- **Sınıf**: `AIProcessor`
- **Yetenekler**:
  - YOLO model yükleme
  - Nesne tespiti
  - Anomali tespiti
  - Sınıflandırma
  - ROI uygulama
  - Tespit çizimi

#### `backend/core/processor.py`
- **Amaç**: Ana işleme mantığı
- **Sınıf**: `CameraProcessor`
- **İşlevler**:
  - Cycle time yönetimi
  - Screenshot kaydetme
  - Alert yönetimi
  - İşleme thread'leri

#### `backend/models/camera.py`
- **Amaç**: Veri modelleri
- **Modeller**:
  - `CameraConfig`: Kamera yapılandırması
  - `ROI`: İlgi bölgesi
  - `DetectionResult`: Tespit sonucu
  - `CameraStatus`: Kamera durumu
  - `AITaskType`: AI görev tipleri

#### `backend/config.py`
- **Amaç**: Sistem konfigürasyonu
- **İçerik**:
  - Dizin yolları
  - AI model ayarları
  - Kamera ayarları
  - API ayarları

#### `backend/main.py`
- **Amaç**: FastAPI ana uygulama
- **İçerik**:
  - Uygulama başlatma
  - Route registration
  - Static file serving
  - Startup/shutdown event'leri

### Frontend Modülleri

#### `frontend/templates/index.html`
- **Amaç**: Ana web arayüzü
- **Bileşenler**:
  - Kamera listesi sidebar
  - Kamera görüntü grid'i
  - Alert paneli
  - Kamera ekleme modal'ı

#### `frontend/static/css/style.css`
- **Amaç**: Modern ve profesyonel stil
- **Özellikler**:
  - Responsive tasarım
  - CSS Grid layout
  - Modern renkler
  - Smooth animasyonlar

#### `frontend/static/js/app.js`
- **Amaç**: Frontend mantığı
- **İşlevler**:
  - API iletişimi
  - Kamera yönetimi
  - Canlı görüntü streaming
  - Real-time güncelleme
  - Modal yönetimi

### Yardımcı Dosyalar

#### `test_system.py`
- **Amaç**: Sistem kontrolü
- **Testler**:
  - Python versiyonu
  - Bağımlılıklar
  - GPU/CUDA
  - YOLO model
  - Backend modüller

#### `run.sh`
- **Amaç**: Kolay başlatma
- **İşlevler**:
  - Sanal ortam kontrolü
  - Bağımlılık kontrolü
  - Sunucu başlatma

## Veri Akışı

```
1. RTSP Kamera
   ↓
2. CameraManager (frame okuma)
   ↓
3. CameraProcessor (cycle time)
   ↓
4. AIProcessor (analiz)
   ↓
5. DetectionResult (sonuç)
   ↓
6. API Routes (endpoint)
   ↓
7. Frontend (görselleştirme)
```

## Thread Mimarisi

```
Main Thread
├── FastAPI Server
│   └── API Endpoints
│
├── CameraStream Threads (her kamera için)
│   └── Sürekli frame okuma
│
└── CameraProcessor Threads (her kamera için)
    └── Cycle time ile analiz
```

## Dosya Akışı

### Screenshot Kaydı
```
Frame → AI Analiz → Screenshot
                   ├── camera_X_timestamp.jpg (orijinal)
                   └── camera_X_timestamp_annotated.jpg (işaretli)
```

### Log Kaydı
```
Tüm Modüller → Python Logging → data/logs/system.log
```

### Model Kaydı
```
İlk Çalıştırma → YOLO İndir → ai_models/yolov8n.pt
```

## Genişletme Noktaları

### Yeni AI Görevi Ekleme

1. `backend/models/camera.py` - `AITaskType` enum'a ekle
2. `backend/core/ai_processor.py` - Yeni metod ekle
3. `backend/core/processor.py` - `process_frame` güncelle
4. `frontend/static/js/app.js` - UI güncelle

### Yeni Kamera Markası Desteği

1. `backend/core/camera_manager.py` - Özel parser ekle
2. `KULLANIM_KILAVUZU.md` - RTSP örneği ekle

### Yeni API Endpoint

1. `backend/api/routes.py` - Route ekle
2. `frontend/static/js/app.js` - API çağrısı ekle
3. `frontend/templates/index.html` - UI bileşeni ekle

## Güvenlik Katmanları

```
Internet
   ↓
Firewall
   ↓
Host Network
   ↓
FastAPI (localhost:8000)
   ↓
Camera Network (RTSP)
```

## Performans Optimizasyonu

### Seviye 1 (Kod)
- Thread pooling
- Frame buffer yönetimi
- GPU memory optimization

### Seviye 2 (Yapılandırma)
- ROI kullanımı
- Cycle time ayarı
- Model seçimi

### Seviye 3 (Altyapı)
- GPU upgrade
- Network optimization
- SSD kullanımı
