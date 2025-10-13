# Kurulum Kılavuzu

Bu dokümant, Endüstriyel AI Kamera Sistemi'nin detaylı kurulum adımlarını içerir.

## 📋 Ön Gereksinimler

### Donanım Gereksinimleri

#### Minimum Sistem
- **CPU**: Intel i5-8400 / AMD Ryzen 5 2600 veya üzeri
- **RAM**: 8 GB DDR4
- **GPU**: NVIDIA GTX 1650 Ti (4GB VRAM)
- **Depolama**: 10 GB boş alan (HDD)
- **Ağ**: Gigabit Ethernet (kameralar için)

#### Önerilen Sistem
- **CPU**: Intel i7-10700 / AMD Ryzen 7 3700X veya üzeri
- **RAM**: 16 GB DDR4 veya üzeri
- **GPU**: NVIDIA RTX 3060 (8GB VRAM) veya üzeri
- **Depolama**: 20 GB boş alan (SSD)
- **Ağ**: Gigabit Ethernet + PoE Switch

### Yazılım Gereksinimleri

#### İşletim Sistemi
- **Windows**: Windows 10 (64-bit) veya Windows 11
- **Linux**: Ubuntu 18.04 LTS veya üzeri, CentOS 7+
- **macOS**: macOS 10.15+ (GPU desteği sınırlı)

#### Python
- **Sürüm**: Python 3.8, 3.9, 3.10, veya 3.11
- **Paket Yöneticisi**: pip 21.0+

## 🔧 Adım Adım Kurulum

### 1. Sistem Hazırlığı

#### Windows için
```powershell
# PowerShell'i yönetici olarak açın

# Chocolatey yükleyin (isteğe bağlı)
Set-ExecutionPolicy Bypass -Scope Process -Force
iex ((New-Object System.Net.WebClient).DownloadString('https://chocolatey.org/install.ps1'))

# Git yükleyin
choco install git

# Python yükleyin
choco install python
```

#### Linux (Ubuntu) için
```bash
# Sistem paketlerini güncelleyin
sudo apt update && sudo apt upgrade -y

# Gerekli paketleri yükleyin
sudo apt install -y python3 python3-pip python3-venv git build-essential

# OpenCV bağımlılıkları
sudo apt install -y libopencv-dev python3-opencv
sudo apt install -y libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1

# PyQt5 bağımlılıkları
sudo apt install -y python3-pyqt5 python3-pyqt5.qtmultimedia pyqt5-dev-tools
```

### 2. NVIDIA GPU Kurulumu (İsteğe Bağlı ama Önerilen)

#### NVIDIA Sürücüsü
```bash
# Ubuntu için
sudo apt install nvidia-driver-470
sudo reboot

# Windows için NVIDIA web sitesinden indirin:
# https://www.nvidia.com/drivers/
```

#### CUDA Toolkit 11.8
```bash
# Ubuntu için
wget https://developer.download.nvidia.com/compute/cuda/11.8.0/local_installers/cuda_11.8.0_520.61.05_linux.run
sudo sh cuda_11.8.0_520.61.05_linux.run

# PATH ayarları
echo 'export PATH=/usr/local/cuda-11.8/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda-11.8/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

#### cuDNN 8.7
```bash
# NVIDIA Developer hesabı gerekli
# https://developer.nvidia.com/cudnn adresinden indirin

# Ubuntu için
sudo dpkg -i libcudnn8_8.7.0.84-1+cuda11.8_amd64.deb
sudo dpkg -i libcudnn8-dev_8.7.0.84-1+cuda11.8_amd64.deb
```

### 3. Proje İndirme ve Kurulum

```bash
# Projeyi klonlayın
git clone <repository-url>
cd industrial-ai-camera-system

# Python sanal ortamı oluşturun
python3 -m venv venv

# Sanal ortamı aktifleştirin
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Pip'i güncelleyin
pip install --upgrade pip

# PyTorch'u CUDA desteği ile yükleyin (GPU için)
pip install torch==2.0.1+cu118 torchvision==0.15.2+cu118 --index-url https://download.pytorch.org/whl/cu118

# Diğer bağımlılıkları yükleyin
pip install -r requirements.txt
```

### 4. Konfigürasyon

#### Temel Konfigürasyon
```bash
# Uygulamayı ilk kez çalıştırın (konfigürasyon dosyası oluşturulur)
python src/main.py

# Konfigürasyon dosyasını düzenleyin
nano config.yaml  # Linux
notepad config.yaml  # Windows
```

#### Kamera Ayarları
```yaml
cameras:
  - id: 1
    name: "Ana Kamera"
    rtsp_url: "rtsp://admin:password@192.168.1.100:554/stream1"
    enabled: true
    roi:
      x: 100
      y: 100
      width: 400
      height: 300
```

### 5. Test ve Doğrulama

#### GPU Testi
```python
# GPU test scripti
python -c "
import torch
print(f'CUDA Available: {torch.cuda.is_available()}')
print(f'CUDA Version: {torch.version.cuda}')
print(f'Device Count: {torch.cuda.device_count()}')
if torch.cuda.is_available():
    print(f'Device Name: {torch.cuda.get_device_name(0)}')
    print(f'Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB')
"
```

#### Kamera Bağlantı Testi
```python
# Kamera test scripti
import cv2

rtsp_url = "rtsp://admin:password@192.168.1.100:554/stream1"
cap = cv2.VideoCapture(rtsp_url)

if cap.isOpened():
    ret, frame = cap.read()
    if ret:
        print("Kamera bağlantısı başarılı!")
        print(f"Çözünürlük: {frame.shape[1]}x{frame.shape[0]}")
    else:
        print("Frame alınamadı!")
else:
    print("Kamera bağlantısı başarısız!")

cap.release()
```

## 🚀 İlk Çalıştırma

### 1. Uygulamayı Başlatın
```bash
cd industrial-ai-camera-system
source venv/bin/activate  # Linux/Mac
# veya venv\Scripts\activate  # Windows

python src/main.py
```

### 2. Kamera Ekleyin
1. Uygulamada "Kamera Ayarları" bölümüne gidin
2. RTSP URL'ini girin
3. Kamera adını belirleyin
4. "Bağlan" butonuna tıklayın

### 3. ROI Ayarlayın
1. Kameraya bağlandıktan sonra "ROI Seç" butonuna tıklayın
2. Fare ile ilgi alanını seçin
3. Seçim otomatik olarak kaydedilir

### 4. AI Analizi Başlatın
1. Cycle süresini ayarlayın (örn: 5 saniye)
2. "Başlat" butonuna tıklayın
3. Bildirimleri takip edin

## 🔧 Sorun Giderme

### Yaygın Kurulum Sorunları

#### 1. Python Bulunamadı
```bash
# Linux için
sudo apt install python3 python3-pip

# Windows için Python'u PATH'e ekleyin
# Sistem Özellikleri > Gelişmiş > Ortam Değişkenleri
```

#### 2. CUDA Kurulum Sorunları
```bash
# CUDA versiyonunu kontrol edin
nvcc --version

# NVIDIA sürücüsünü kontrol edin
nvidia-smi

# PyTorch CUDA desteğini test edin
python -c "import torch; print(torch.cuda.is_available())"
```

#### 3. OpenCV Sorunları
```bash
# Linux için
sudo apt install libopencv-dev python3-opencv

# Pip ile yeniden yükleyin
pip uninstall opencv-python
pip install opencv-python==4.8.1.78
```

#### 4. PyQt5 Sorunları
```bash
# Linux için
sudo apt install python3-pyqt5

# Windows için
pip install PyQt5==5.15.9
```

#### 5. RTSP Bağlantı Sorunları
- Kamera IP adresini ping ile test edin
- Firewall ayarlarını kontrol edin
- Kamera kullanıcı adı/şifresini doğrulayın
- RTSP port'unun açık olduğunu kontrol edin

### Log Dosyaları
Sorun yaşadığınızda log dosyalarını kontrol edin:
```bash
# Uygulama logları
tail -f data/logs/application.log

# Bildirim logları
tail -f data/logs/notifications.log
```

## 📊 Performans Optimizasyonu

### GPU Bellek Optimizasyonu
```python
# config.yaml dosyasında
ai:
  use_cuda: true
  device: "cuda:0"
  memory_fraction: 0.8  # GPU belleğinin %80'ini kullan
```

### Batch Size Ayarları
GTX 1650 Ti için önerilen ayarlar:
- **Batch Size**: 1
- **Input Size**: 640x640
- **Memory Fraction**: 0.8

### Ağ Optimizasyonu
- Gigabit Ethernet kullanın
- PoE+ switch ile kameraları besleyin
- VLAN segmentasyonu yapın

## 🔄 Güncelleme

### Uygulama Güncellemesi
```bash
# Git ile güncelleyin
git pull origin main

# Bağımlılıkları güncelleyin
pip install -r requirements.txt --upgrade

# Veritabanı migrasyonu (gerekirse)
python src/utils/migrate_db.py
```

### Model Güncellemesi
```bash
# Yeni modelleri indirin
mkdir -p models
cd models

# YOLOv8 modelleri
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt
```

## 🛡️ Güvenlik Ayarları

### Firewall Konfigürasyonu
```bash
# Linux için (UFW)
sudo ufw allow 8080/tcp  # Web arayüzü
sudo ufw allow 554/tcp   # RTSP
sudo ufw enable

# Windows için Windows Defender Firewall'dan portları açın
```

### SSL Sertifikası (Opsiyonel)
```bash
# Self-signed sertifika oluşturun
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes
```

## 📱 Mobil Erişim

### Web Arayüzü
Uygulama web arayüzü ile uzaktan erişilebilir:
```
http://your-server-ip:8080
```

### VPN Kurulumu
Güvenli uzak erişim için VPN kullanın:
```bash
# WireGuard kurulumu
sudo apt install wireguard
```

## 🔧 Gelişmiş Konfigürasyon

### Özel AI Modelleri
```python
# Kendi modelinizi ekleyin
# src/ai/custom_models.py dosyası oluşturun

class CustomDetector:
    def __init__(self, model_path):
        self.model = torch.load(model_path)
    
    def detect(self, image):
        # Özel tespit kodunuz
        pass
```

### Veritabanı Ayarları
```yaml
# config.yaml
database:
  type: "sqlite"  # veya "postgresql", "mysql"
  path: "data/notifications.db"
  backup_interval: 24  # saat
```

### Monitoring
```yaml
# config.yaml
monitoring:
  enabled: true
  prometheus_port: 9090
  grafana_dashboard: true
```

Bu kurulum kılavuzu ile sisteminizi başarıyla kurabilir ve çalıştırabilirsiniz. Sorun yaşadığınızda GitHub Issues bölümünden destek alabilirsiniz.