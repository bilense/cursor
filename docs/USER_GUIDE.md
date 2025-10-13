# Kullanıcı Kılavuzu

Bu kılavuz, Endüstriyel AI Kamera Sistemi'nin kullanımını detaylı olarak açıklar.

## 📱 Kullanıcı Arayüzü Genel Bakış

### Ana Pencere Bölümleri

#### 1. Kamera Görüntü Paneli (Sol)
- 2x2 grid layout ile 4 kameraya kadar görüntü
- Her kamera için ayrı kontrol paneli
- Gerçek zamanlı görüntü akışı
- ROI (İlgi Alanı) görselleştirmesi

#### 2. Kontrol Paneli (Sağ)
- Cycle kontrolü
- Bildirimler
- AI ayarları
- Sistem durumu

#### 3. Durum Çubuğu (Alt)
- Sistem mesajları
- Bağlantı durumu
- Performans bilgileri

## 🎥 Kamera Yönetimi

### Kamera Ekleme

1. **Konfigürasyon Dosyası ile**:
```yaml
cameras:
  - id: 1
    name: "Giriş Kapısı"
    rtsp_url: "rtsp://admin:12345@192.168.1.100:554/stream1"
    enabled: true
```

2. **Arayüz Üzerinden**:
- Kamera kontrol panelindeki "Ayarlar" butonuna tıklayın
- RTSP URL'ini girin
- Kamera adını belirleyin
- "Kaydet" butonuna tıklayın

### Kamera Bağlantısı

#### Bağlanma
1. Kamera kontrol panelinde "Bağlan" butonuna tıklayın
2. Durum göstergesi mavi olacaktır (Bağlı)
3. Bağlantı başarısızsa kırmızı kalır

#### Canlı Yayın Başlatma
1. Bağlantı kurulduktan sonra "Canlı" butonuna tıklayın
2. Durum göstergesi yeşil olacaktır (Canlı Yayın)
3. Kamera görüntüsü gerçek zamanlı olarak görünür

#### Bağlantıyı Kesme
1. "Durdur" butonu ile canlı yayını durdurun
2. "Kes" butonu ile bağlantıyı tamamen kesin

### Kamera Durumları

| Durum | Renk | Açıklama |
|-------|------|----------|
| Bağlı Değil | Kırmızı | Kamera bağlantısı yok |
| Bağlı | Mavi | Bağlantı var, yayın yok |
| Canlı Yayın | Yeşil | Aktif görüntü akışı |

## 🎯 ROI (İlgi Alanı) Yönetimi

### ROI Seçimi

1. **Manuel Seçim**:
   - Kamera kontrol panelinde "ROI Seç" butonuna tıklayın
   - Kamera görüntüsü üzerinde fare ile alan seçin
   - Sol tık + sürükle ile dikdörtgen çizin
   - Seçim otomatik olarak kaydedilir

2. **Preset Kullanımı**:
   - "ROI Presets" menüsünden hazır alanları seçin
   - Tam Ekran, Merkez, Köşeler gibi seçenekler

3. **Manuel Koordinat Girişi**:
```yaml
roi:
  x: 100      # Sol üst köşe X
  y: 50       # Sol üst köşe Y  
  width: 400  # Genişlik
  height: 300 # Yükseklik
```

### ROI Görselleştirmesi
- Aktif ROI yeşil çerçeve ile gösterilir
- ROI etiketi sol üst köşede görünür
- Seçim sırasında mavi çerçeve gösterilir

## 🤖 AI Analiz Modları

### 1. Nesne Tespiti (Detection)

**Özellikler**:
- 80+ nesne sınıfı (COCO dataset)
- Güven skoru ile filtreleme
- Bounding box görselleştirmesi
- Nesne sayısı raporlama

**Kullanım**:
1. AI ayarlarından "detection" seçin
2. Güven eşiğini ayarlayın (0.1-0.9)
3. Cycle başlatın veya manuel analiz yapın

**Çıktı**:
```json
{
  "detections": [
    {
      "class_name": "person",
      "confidence": 0.85,
      "bbox": [100, 150, 200, 400],
      "center": [150, 275]
    }
  ],
  "count": 1
}
```

### 2. Görüntü Sınıflandırma (Classification)

**Özellikler**:
- 1000+ sınıf (ImageNet)
- Top-5 tahmin
- Olasılık skorları

**Kullanım**:
1. AI ayarlarından "classification" seçin
2. Model seçin (ResNet50, MobileNet)
3. Analiz başlatın

**Çıktı**:
```json
{
  "classifications": [
    {
      "class_name": "industrial_equipment",
      "confidence": 0.92
    },
    {
      "class_name": "machinery",
      "confidence": 0.78
    }
  ]
}
```

### 3. Anomali Tespiti (Anomaly Detection)

**Özellikler**:
- Öğrenme tabanlı normal davranış modeli
- Sapma tespiti
- Anomali skoru

**Kullanım**:
1. İlk olarak normal görüntülerle model eğitin
2. AI ayarlarından "anomaly" seçin
3. Eşik değerini ayarlayın
4. Analiz başlatın

**Model Eğitimi**:
1. En az 50-100 normal görüntü toplayın
2. "Model Eğit" butonuna tıklayın
3. Eğitim tamamlandığında model kaydedilir

## ⏰ Cycle Yönetimi

### Otomatik Cycle

**Başlatma**:
1. Cycle süresini saniye cinsinden ayarlayın (1-3600)
2. "Başlat" butonuna tıklayın
3. Sistem belirlenen aralıklarla analiz yapar

**Durdurma**:
1. "Durdur" butonuna tıklayın
2. Mevcut cycle tamamlanır ve sistem durur

**Duraklatma/Devam Ettirme**:
1. "Duraklat" ile geçici olarak durdurun
2. "Devam Et" ile kaldığı yerden devam edin

### Manuel Cycle

**Tek Seferlik Analiz**:
1. "Manuel Cycle" butonuna tıklayın
2. Tüm aktif kameralar için analiz yapılır
3. Sonuçlar bildirimler panelinde görünür

### Cycle İstatistikleri

Cycle kontrol panelinde görülen bilgiler:
- **Toplam Cycle**: Şimdiye kadar yapılan toplam analiz sayısı
- **Başarı Oranı**: Başarılı analiz yüzdesi
- **Ortalama Süre**: Cycle başına ortalama işlem süresi
- **Son Hata**: Varsa son hata mesajı

## 📢 Bildirim Sistemi

### Bildirim Türleri

| Tür | Açıklama | Öncelik |
|-----|----------|---------|
| INFO | Genel bilgi | Düşük |
| WARNING | Uyarı | Orta |
| ERROR | Hata | Yüksek |
| DETECTION | Nesne tespit | Orta |
| ANOMALY | Anomali tespit | Yüksek |
| SYSTEM | Sistem durumu | Değişken |

### Bildirim Paneli

**Özellikler**:
- Gerçek zamanlı bildirimler
- Renk kodlaması (öncelik bazlı)
- Zaman damgası
- Otomatik scroll

**Kontroller**:
- "Temizle" butonu ile geçmişi sil
- Bildirime tıklayarak detayları gör
- Filtre seçenekleri

### Otomatik Kurallar

Sistem otomatik olarak şu durumlarda bildirim oluşturur:

1. **Çok Nesne Tespiti**: 5+ nesne tespit edildiğinde
2. **Yüksek Güven Tespiti**: %90+ güvenle tespit
3. **Anomali Tespiti**: Anormal durum tespit edildiğinde
4. **Sistem Olayları**: Bağlantı, hata, başlatma/durdurma

### Özel Kurallar

Kendi bildirim kurallarınızı oluşturmak için:

```python
# src/utils/notification_system.py
def custom_rule_condition(data):
    # Özel koşulunuz
    return data.get('detection_count', 0) > 10

def custom_rule_action(data):
    # Özel eylem
    notification_manager.create_notification(
        camera_id=data['camera_id'],
        notification_type=NotificationType.WARNING,
        priority=NotificationPriority.HIGH,
        title="Yoğun Aktivite",
        message="Çok fazla nesne tespit edildi"
    )

# Kuralı ekle
rule = NotificationRule("heavy_activity", custom_rule_condition, custom_rule_action)
notification_manager.add_rule("heavy_activity", rule)
```

## 📊 Performans İzleme

### Sistem Durumu

**GPU Kullanımı**:
- Bellek kullanımı (GB)
- Kullanım yüzdesi
- Sıcaklık (varsa)

**CPU Kullanımı**:
- İşlemci yükü
- Bellek kullanımı
- Disk I/O

**Ağ Durumu**:
- Kamera bağlantı durumları
- Veri transfer hızı
- Paket kaybı

### Performans Optimizasyonu

**GPU Ayarları**:
```python
# Bellek oranını ayarla
cuda_optimizer.set_memory_fraction(0.8)

# Performans testi yap
benchmark_results = cuda_optimizer.benchmark_performance(model, input_tensor)
```

**Görüntü Ayarları**:
- Çözünürlüğü düşürün (640x480 → 320x240)
- FPS'i sınırlayın (30 → 15)
- Sıkıştırma kullanın

## 💾 Veri Yönetimi

### Ekran Görüntüleri

**Otomatik Kaydetme**:
- Her cycle'da otomatik screenshot
- Dosya adı: `camera_{id}_{timestamp}.jpg`
- Konum: `data/screenshots/`

**Manuel Kaydetme**:
1. Kamera kontrol panelinde "SS Al" butonuna tıklayın
2. Görüntü otomatik olarak kaydedilir
3. Bildirim panelinde onay mesajı görünür

**Temizlik**:
- 7 günden eski görüntüler otomatik silinir
- Manuel temizlik için "Eski Dosyaları Sil" butonu

### Log Dosyaları

**Uygulama Logları** (`data/logs/application.log`):
- Sistem başlatma/kapatma
- Kamera bağlantıları
- Hata mesajları
- Performans bilgileri

**Bildirim Logları** (`data/logs/notifications.log`):
- Tüm bildirimler
- Kural tetiklemeleri
- Kullanıcı eylemleri

### Veritabanı

**Bildirim Veritabanı** (`data/notifications.db`):
- SQLite formatında
- 30 günlük geçmiş
- Web arayüzü ile görüntülenebilir

**Yedekleme**:
```bash
# Manuel yedekleme
cp data/notifications.db backup/notifications_$(date +%Y%m%d).db

# Otomatik yedekleme (crontab)
0 2 * * * /path/to/backup_script.sh
```

## 🔧 Ayarlar ve Konfigürasyon

### Ana Ayarlar

**Sistem Ayarları**:
```yaml
system:
  max_cameras: 4          # Maksimum kamera sayısı
  cycle_time: 5           # Varsayılan cycle süresi (saniye)
  screenshot_path: "data/screenshots"
  log_path: "data/logs"
  auto_cleanup: true      # Otomatik temizlik
  cleanup_days: 7         # Temizlik süresi (gün)
```

**AI Ayarları**:
```yaml
ai:
  detection_model: "yolov8n.pt"    # Tespit modeli
  classification_model: "resnet50"  # Sınıflandırma modeli
  confidence_threshold: 0.5         # Güven eşiği
  anomaly_threshold: 0.7           # Anomali eşiği
  use_cuda: true                   # GPU kullanımı
  device: "cuda:0"                 # GPU cihazı
  mixed_precision: true            # FP16 kullanımı
```

### Gelişmiş Ayarlar

**Performans Ayarları**:
```yaml
performance:
  batch_size: 1              # İşlem batch boyutu
  num_workers: 2             # Thread sayısı
  pin_memory: true           # Bellek sabitleme
  non_blocking: true         # Asenkron transfer
  benchmark_mode: true       # cuDNN benchmark
```

**Ağ Ayarları**:
```yaml
network:
  connection_timeout: 10     # Bağlantı zaman aşımı (saniye)
  read_timeout: 5           # Okuma zaman aşımı (saniye)
  retry_count: 3            # Yeniden deneme sayısı
  buffer_size: 1            # Video buffer boyutu
```

## 🚨 Sorun Giderme

### Yaygın Sorunlar

#### 1. Kamera Bağlantı Sorunları

**Belirtiler**:
- "Bağlı Değil" durumu
- Siyah ekran
- Bağlantı hata mesajları

**Çözümler**:
1. RTSP URL'ini kontrol edin
2. Ağ bağlantısını test edin: `ping kamera_ip`
3. Kamera kullanıcı adı/şifresini doğrulayın
4. Firewall ayarlarını kontrol edin
5. Kamera web arayüzüne erişmeyi deneyin

#### 2. Yavaş Performans

**Belirtiler**:
- Düşük FPS
- Gecikmeli görüntü
- Yüksek CPU/GPU kullanımı

**Çözümler**:
1. Görüntü çözünürlüğünü düşürün
2. Cycle süresini artırın
3. GPU bellek oranını ayarlayın
4. Gereksiz uygulamaları kapatın
5. SSD kullanın

#### 3. AI Analiz Hataları

**Belirtiler**:
- "Model yüklenemedi" hataları
- Boş tespit sonuçları
- CUDA hataları

**Çözümler**:
1. Model dosyalarının varlığını kontrol edin
2. CUDA kurulumunu doğrulayın
3. GPU belleğini temizleyin
4. Model dosyalarını yeniden indirin

#### 4. Bildirim Sorunları

**Belirtiler**:
- Bildirim gelmiyor
- Yanlış bildirimler
- Veritabanı hataları

**Çözümler**:
1. Bildirim kurallarını kontrol edin
2. Veritabanı dosya izinlerini kontrol edin
3. Log dosyalarını inceleyin
4. Ayarları varsayılana sıfırlayın

### Hata Kodları

| Kod | Açıklama | Çözüm |
|-----|----------|-------|
| CAM001 | RTSP bağlantı hatası | URL ve ağ kontrolü |
| CAM002 | Kimlik doğrulama hatası | Kullanıcı adı/şifre kontrolü |
| AI001 | Model yükleme hatası | Model dosyası kontrolü |
| AI002 | CUDA bellek hatası | Bellek ayarları |
| SYS001 | Konfigürasyon hatası | Config dosyası kontrolü |

### Debug Modu

Debug modunu etkinleştirmek için:

```bash
# Ortam değişkeni ile
export DEBUG=1
python src/main.py

# Veya konfigürasyonda
debug:
  enabled: true
  log_level: "DEBUG"
  verbose_output: true
```

## 📞 Destek ve Yardım

### Dokümantasyon
- [Kurulum Kılavuzu](INSTALLATION.md)
- [API Dokümantasyonu](API.md)
- [Geliştirici Kılavuzu](DEVELOPER.md)

### Topluluk Desteği
- GitHub Issues: Hata raporları ve özellik istekleri
- GitHub Discussions: Genel sorular ve tartışmalar
- Wiki: Detaylı kılavuzlar ve örnekler

### Profesyonel Destek
Ticari kullanım için profesyonel destek alabilirsiniz:
- Kurulum ve konfigürasyon desteği
- Özel özellik geliştirme
- Performans optimizasyonu
- 7/24 teknik destek

Bu kullanıcı kılavuzu ile sistemi etkin bir şekilde kullanabilirsiniz. Daha fazla bilgi için diğer dokümantasyon dosyalarını inceleyin.