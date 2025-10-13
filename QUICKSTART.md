# 🚀 Hızlı Başlangıç

## 5 Dakikada Başlat

### 1️⃣ Kurulum (2 dakika)

```bash
# Depoyu klonlayın
cd /workspace

# Sanal ortam oluşturun
python3 -m venv venv
source venv/bin/activate

# CUDA ile PyTorch yükleyin (NVIDIA GPU için)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Diğer bağımlılıkları yükleyin
pip install -r requirements.txt
```

### 2️⃣ Sistem Testi (1 dakika)

```bash
python test_system.py
```

✅ Tüm testler başarılı olmalı!

### 3️⃣ Başlatma (1 dakika)

```bash
# Linux/Mac
./run.sh

# veya

# Her platform
python -m backend.main
```

### 4️⃣ Web Arayüzü (1 dakika)

Tarayıcınızı açın:
```
http://localhost:8000
```

## İlk Kameranızı Ekleyin

1. **"Kamera Ekle"** butonuna tıklayın

2. **Bilgileri girin:**
   ```
   Kamera ID: 0
   Kamera Adı: Test Kamerası
   RTSP URL: rtsp://admin:password@192.168.1.64:554/stream
   AI Görevi: Nesne Tespiti
   Cycle Time: 5
   ```

3. **Kaydet** ve izleyin!

## Test İçin Demo Kamera

RTSP kameranız yoksa, test videosu kullanabilirsiniz:

```python
# backend/config.py dosyasında test modu ekleyin
TEST_MODE = True
TEST_VIDEO = "path/to/video.mp4"
```

## Sorun mu var?

```bash
# GPU kontrolü
nvidia-smi

# Python kontrolü
python --version

# Port kontrolü
lsof -i :8000

# Logları kontrol edin
tail -f data/logs/system.log
```

## Sonraki Adımlar

📖 **Detaylı Kullanım:** `KULLANIM_KILAVUZU.md`

🐳 **Docker ile Kurulum:** `DOCKER_KULLANIMI.md`

📁 **Proje Yapısı:** `PROJECT_STRUCTURE.md`

---

**İyi çalışmalar!** 🎉
