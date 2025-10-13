# 📖 Kullanım Kılavuzu - Endüstriyel AI Kamera Sistemi

## 🚀 Hızlı Başlangıç

### 1. Sistem Hazırlığı

#### Donanım Gereksinimleri
- ✅ NVIDIA GTX 1650 Ti veya üzeri GPU
- ✅ 8GB+ RAM
- ✅ 50GB+ boş disk alanı
- ✅ Ethernet bağlantısı (kameralar için)

#### Yazılım Gereksinimleri
- ✅ Ubuntu 20.04+ veya Windows 10+
- ✅ Python 3.8+
- ✅ CUDA 11.8+ (NVIDIA Driver)
- ✅ Git

### 2. Kurulum

#### Adım 1: Depoyu İndirin
```bash
git clone <repository-url>
cd industrial-ai-camera
```

#### Adım 2: Sistem Testini Çalıştırın
```bash
# Sanal ortam oluşturun
python -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows

# Temel paketleri yükleyin
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt

# Sistem testini çalıştırın
python test_system.py
```

Tüm testler başarılıysa devam edin.

#### Adım 3: Sunucuyu Başlatın
```bash
# Linux/Mac
./run.sh

# Windows
python -m backend.main
```

#### Adım 4: Web Arayüzünü Açın
Tarayıcınızda: `http://localhost:8000`

## 📹 Kamera Ekleme ve Yapılandırma

### RTSP Kamera Bilgilerini Bulma

1. **Kamera IP Adresini Bulun**
   - Kamera web arayüzüne girin
   - Network ayarlarından IP adresini alın
   - Örnek: `192.168.1.64`

2. **RTSP Port ve Stream Yolunu Bulun**
   - Genellikle port: `554`
   - Stream yolu kamera markasına göre değişir (aşağıdaki tabloya bakın)

3. **Kullanıcı Adı ve Şifre**
   - Kamera yönetici bilgileri
   - Örnek: `admin` / `Admin123`

### Kamera Markalarına Göre RTSP URL Örnekleri

| Marka | RTSP URL Formatı |
|-------|-----------------|
| **Hikvision** | `rtsp://admin:password@192.168.1.64:554/Streaming/Channels/101` |
| **Dahua** | `rtsp://admin:password@192.168.1.64:554/cam/realmonitor?channel=1&subtype=0` |
| **Axis** | `rtsp://root:password@192.168.1.64:554/axis-media/media.amp` |
| **Foscam** | `rtsp://admin:password@192.168.1.64:554/videoMain` |
| **TP-Link** | `rtsp://admin:password@192.168.1.64:554/stream1` |
| **Generic** | `rtsp://username:password@ip:port/stream` |

### Kamera Ekleme Adımları

1. **Web arayüzünde "Kamera Ekle" butonuna tıklayın**

2. **Kamera Bilgilerini Girin:**

   - **Kamera ID**: 0, 1, 2 veya 3 (benzersiz olmalı)
   - **Kamera Adı**: "Giriş Kapısı", "Üretim Hattı 1", vb.
   - **RTSP URL**: Yukarıdaki örneklere göre girin
   
3. **AI Görevini Seçin:**

   | Görev | Ne Zaman Kullanılır |
   |-------|-------------------|
   | **Nesne Tespiti** | İnsan, araç, nesne saymak için |
   | **Anomali Tespiti** | Normal durumdan sapmaları bulmak için |
   | **Sınıflandırma** | Görüntüleri kategorize etmek için |

4. **Cycle Time Ayarlayın:**
   - **1-5 saniye**: Yüksek öncelikli alanlar
   - **5-15 saniye**: Orta öncelik
   - **15-60 saniye**: Düşük öncelik, genel izleme

5. **ROI (İlgi Bölgesi) - Opsiyonel:**
   
   ROI, sadece görüntünün belirli bir bölgesini analiz etmenizi sağlar.
   
   **Koordinatları Bulma:**
   - Kameradan bir snapshot alın
   - Paint/GIMP gibi bir programda açın
   - İstediğiniz bölgenin koordinatlarını bulun
   
   **Örnek:**
   ```
   X: 100        (Sol üst köşe X)
   Y: 200        (Sol üst köşe Y)
   Genişlik: 640 (Bölge genişliği)
   Yükseklik: 480 (Bölge yüksekliği)
   ```

6. **Hedef Sınıflar - Opsiyonel:**
   
   Sadece belirli nesneleri tespit etmek için:
   ```
   person, car, truck
   ```
   
   **Yaygın YOLO Sınıfları:**
   - İnsan: `person`
   - Araçlar: `car`, `truck`, `bus`, `motorcycle`, `bicycle`
   - Hayvanlar: `cat`, `dog`, `bird`
   - Nesneler: `bottle`, `chair`, `laptop`, `cell phone`
   - [Tam liste için COCO dataset](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco.yaml)

## 🎯 Kullanım Senaryoları

### Senaryo 1: Giriş Kapısı İnsan Tespiti

**Hedef:** Giriş kapısından geçen kişileri say

**Yapılandırma:**
- **AI Görevi**: Nesne Tespiti
- **Cycle Time**: 2 saniye
- **Hedef Sınıflar**: `person`
- **Alert**: Aktif

**Sonuç:** Her insan geçişinde bildirim alırsınız

### Senaryo 2: Üretim Hattı Anomali Kontrolü

**Hedef:** Üretim hattındaki anormallikleri tespit et

**Yapılandırma:**
- **AI Görevi**: Anomali Tespiti
- **Cycle Time**: 5 saniye
- **ROI**: Sadece üretim bandı bölgesi
- **Alert**: Aktif

**Kullanım:**
1. Sistem kurulumundan sonra
2. Üretim hattı normal çalışırken
3. **"Baseline"** butonuna basın
4. Artık sistem bu baseline'dan sapmaları bildirecek

### Senaryo 3: Park Alanı Araç Takibi

**Hedef:** Park alanındaki araçları takip et

**Yapılandırma:**
- **AI Görevi**: Nesne Tespiti
- **Cycle Time**: 10 saniye
- **Hedef Sınıflar**: `car, truck, motorcycle`
- **Alert**: Aktif

**Sonuç:** Yeni araç geldiğinde veya çıktığında bildirim

### Senaryo 4: Kalite Kontrol Sınıflandırma

**Hedef:** Ürünleri kategorilere ayır

**Yapılandırma:**
- **AI Görevi**: Sınıflandırma
- **Cycle Time**: 3 saniye
- **ROI**: Ürün görüntüleme alanı

## 🔧 İleri Seviye Ayarlar

### GPU Bellek Optimizasyonu

`backend/config.py` dosyasında:

```python
# Daha hafif model kullan
YOLO_MODEL_PATH = AI_MODELS_DIR / "yolov8n.pt"  # Nano (en hızlı)
# YOLO_MODEL_PATH = AI_MODELS_DIR / "yolov8s.pt"  # Small
# YOLO_MODEL_PATH = AI_MODELS_DIR / "yolov8m.pt"  # Medium
```

### Hassasiyet Ayarları

```python
CONFIDENCE_THRESHOLD = 0.5  # Tespit güven eşiği (0.1-0.9)
IOU_THRESHOLD = 0.45        # Çakışma eşiği
```

**Düşük CONFIDENCE_THRESHOLD (0.3-0.4):**
- ✅ Daha fazla tespit
- ❌ Yanlış pozitif artabilir

**Yüksek CONFIDENCE_THRESHOLD (0.6-0.8):**
- ✅ Sadece kesin tespitler
- ❌ Bazı tespitler kaçabilir

### Performans İyileştirme

1. **ROI Kullanın**: Gereksiz bölgeleri analiz etmeyin
2. **Cycle Time'ı Artırın**: Her saniye analiz gerekmiyorsa
3. **Hedef Sınıf Sınırlayın**: Tüm nesneler yerine sadece ihtiyaç olanları
4. **Daha Küçük Model**: `yolov8n.pt` yerine custom trained model

## 📊 İzleme ve Raporlama

### Screenshot'ları Görüntüleme

Tüm screenshot'lar `data/screenshots/` klasöründe:

```bash
ls -lh data/screenshots/

# Çıktı:
# camera_0_20231213_143022.jpg
# camera_0_20231213_143022_annotated.jpg  (tespit işaretli)
```

### Log Dosyaları

`data/logs/` klasöründe:

```bash
tail -f data/logs/system.log
```

### Alert Geçmişi

Web arayüzünde sağ panelden:
- Son 50 alert görüntülenir
- Kamera bazlı filtreleme
- Zaman damgası ile

## 🐛 Sık Karşılaşılan Sorunlar

### RTSP Bağlantı Hatası

**Sorun:** "Kamera bağlanamadı"

**Çözümler:**
1. RTSP URL'sini VLC ile test edin:
   ```bash
   vlc rtsp://admin:password@192.168.1.64:554/stream
   ```

2. Ping atın:
   ```bash
   ping 192.168.1.64
   ```

3. Firewall kontrolü:
   ```bash
   # Linux
   sudo ufw allow 554/tcp
   
   # Windows
   # Firewall ayarlarından 554 portunu açın
   ```

### GPU Kullanılmıyor

**Sorun:** Sistem CPU kullanıyor, GPU kullanmıyor

**Çözümler:**
1. CUDA kontrolü:
   ```bash
   nvidia-smi
   ```

2. PyTorch CUDA versiyonu:
   ```bash
   pip uninstall torch torchvision
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
   ```

3. Sistem testini çalıştırın:
   ```bash
   python test_system.py
   ```

### Düşük FPS / Yavaş İşleme

**Çözümler:**
1. Cycle time'ı artırın (5-10 saniye)
2. ROI kullanarak analiz alanını küçültün
3. Daha küçük model kullanın (`yolov8n.pt`)
4. Aynı anda daha az kamera kullanın

### Model İndirme Hatası

**Sorun:** YOLO modeli indirilemiyor

**Çözüm:**
```bash
# Manuel indirme
pip install ultralytics
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

## 📞 Destek

### Log Kayıtları

Hata bildirirken log'ları ekleyin:

```bash
# Son 100 satır
tail -n 100 data/logs/system.log

# Hata logları
grep ERROR data/logs/system.log
```

### Sistem Bilgileri

```bash
# Python versiyonu
python --version

# GPU bilgileri
nvidia-smi

# Sistem testi
python test_system.py
```

## 🔒 Güvenlik Önerileri

1. **Güçlü Şifreler**: Kamera şifrelerini güçlü tutun
2. **Network Segmentasyonu**: Kamera network'ünü izole edin
3. **HTTPS**: Production'da HTTPS kullanın
4. **Firewall**: Sadece gerekli portları açın
5. **Yedekleme**: Önemli screenshot'ları yedekleyin

## ✨ İpuçları ve Püf Noktaları

### 1. Optimal ROI Belirleme
- İlk olarak tüm görüntüyü analiz edin
- Gereksiz alanları tespit edin
- ROI ile sadece önemli bölgeyi seçin
- %50-70 performans artışı sağlar

### 2. Baseline Güncelleme
- Anomali tespitinde baseline'ı periyodik güncelleyin
- Aydınlatma değiştiğinde yeniden ayarlayın
- Farklı vardiyalar için farklı baseline'lar kullanın

### 3. Çoklu Kamera Yönetimi
- En kritik kameraya en düşük cycle time verin
-덜 kritik kameralarda cycle time'ı artırın
- Tüm kameralar aynı öncelikte değilse kaynak tasarrufu yapın

### 4. Alert Yorumlama
- İlk günler yüksek alert sayısı normaldir
- Confidence threshold'u ayarlayın
- Yanlış pozitifleri azaltmak için hedef sınıfları daraltın

---

**Başarılar!** 🎉

Daha fazla bilgi için `README.md` dosyasına bakın.
