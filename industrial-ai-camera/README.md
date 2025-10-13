# Endüstriyel Yapay Zekalı Kamera Sistemi

## Özellikler

- **Yerel İşleme**: Bulut bağlantısı gerektirmez, tüm işlemler yerel olarak gerçekleşir
- **RTSP Desteği**: 4 kameraya kadar RTSP protokolü ile bağlantı
- **AI Yetenekleri**: 
  - Nesne tespiti (Object Detection)
  - Anomali tespiti (Anomaly Detection)
  - Sınıflandırma (Classification)
- **ROI (Region of Interest)**: Kullanıcı tanımlı bölgeler üzerinde analiz
- **Cycle Time**: Belirli aralıklarla otomatik görüntü analizi
- **GPU Hızlandırma**: NVIDIA GTX 1650 Ti ile optimize edilmiş inference
- **Gerçek Zamanlı İzleme**: Canlı görüntü akışı kontrolü
- **Bildirim Sistemi**: Tespit edilen olaylar için özelleştirilebilir bildirimler

## Sistem Gereksinimleri

- **GPU**: NVIDIA GTX 1650 Ti veya üstü
- **İşletim Sistemi**: Linux (Ubuntu 20.04+)
- **Python**: 3.9+
- **CUDA**: 11.8+
- **Docker**: 20.10+

## Kurulum

### 1. Bağımlılıkları Yükle

```bash
# Backend bağımlılıkları
cd backend
pip install -r requirements.txt

# Frontend bağımlılıkları
cd ../frontend
npm install
```

### 2. Model Dosyalarını İndir

```bash
cd scripts
python download_models.py
```

### 3. Konfigürasyon

`configs/config.yaml` dosyasını düzenleyerek kamera ayarlarınızı yapın.

### 4. Uygulamayı Başlat

```bash
# Backend
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Frontend (yeni terminal)
cd frontend
npm start
```

## Docker ile Kurulum

```bash
docker-compose up -d
```

## Kullanım

1. Web arayüzüne `http://localhost:3000` adresinden erişin
2. Kamera RTSP URL'lerini ekleyin
3. Her kamera için ROI bölgelerini belirleyin
4. Cycle time ve tespit parametrelerini ayarlayın
5. İzlemeyi başlatın

## Mimari

- **Backend**: FastAPI (Python)
- **Frontend**: React + Material-UI
- **AI Framework**: PyTorch + YOLOv8
- **Video Processing**: OpenCV
- **Database**: SQLite (yerel depolama)
- **Message Queue**: Redis (bildirimler için)