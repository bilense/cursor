#!/bin/bash

# Endüstriyel AI Kamera Sistemi - Kurulum Script'i

set -e

echo "================================================"
echo "  Endüstriyel AI Kamera Sistemi Kurulumu"
echo "================================================"

# Check if running with sudo
if [ "$EUID" -ne 0 ]; then 
    echo "Bu script'i sudo ile çalıştırın: sudo ./setup.sh"
    exit 1
fi

# System update
echo "1. Sistem güncelleniyor..."
apt-get update && apt-get upgrade -y

# Install system dependencies
echo "2. Sistem bağımlılıkları yükleniyor..."
apt-get install -y \
    python3.10 \
    python3-pip \
    python3-venv \
    ffmpeg \
    git \
    curl \
    wget \
    build-essential \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgl1-mesa-glx

# Install Docker
echo "3. Docker yükleniyor..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
else
    echo "Docker zaten yüklü"
fi

# Install Docker Compose
echo "4. Docker Compose yükleniyor..."
if ! command -v docker-compose &> /dev/null; then
    curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    chmod +x /usr/local/bin/docker-compose
else
    echo "Docker Compose zaten yüklü"
fi

# Install NVIDIA Docker support
echo "5. NVIDIA Docker desteği yükleniyor..."
if lspci | grep -i nvidia > /dev/null; then
    distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
    curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | apt-key add -
    curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | tee /etc/apt/sources.list.d/nvidia-docker.list
    apt-get update
    apt-get install -y nvidia-docker2
    systemctl restart docker
    echo "NVIDIA Docker desteği yüklendi"
else
    echo "NVIDIA GPU bulunamadı, CPU modu kullanılacak"
fi

# Create necessary directories
echo "6. Gerekli klasörler oluşturuluyor..."
mkdir -p backend/data backend/static models

# Download YOLOv8 model
echo "7. YOLOv8 modeli indiriliyor..."
cd models
if [ ! -f "yolov8n.pt" ]; then
    wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt
fi
cd ..

# Create .env file
echo "8. Konfigürasyon dosyası oluşturuluyor..."
if [ ! -f "backend/.env" ]; then
    cat > backend/.env << EOF
DEBUG=False
USE_GPU=true
CUDA_DEVICE=0
MAX_CAMERAS=4
DATABASE_URL=sqlite:///./data/industrial_camera.db
REDIS_HOST=redis
REDIS_PORT=6379
SECRET_KEY=$(openssl rand -hex 32)
EOF
    echo ".env dosyası oluşturuldu"
fi

# Set permissions
echo "9. Dosya izinleri ayarlanıyor..."
chown -R $SUDO_USER:$SUDO_USER .
chmod +x scripts/*.sh

# Build and start services
echo "10. Docker container'ları başlatılıyor..."
docker-compose build
docker-compose up -d

# Wait for services to be ready
echo "11. Servislerin başlaması bekleniyor..."
sleep 10

# Check service status
echo "12. Servis durumu kontrol ediliyor..."
docker-compose ps

# Print access information
echo ""
echo "================================================"
echo "  Kurulum Tamamlandı!"
echo "================================================"
echo ""
echo "Erişim Bilgileri:"
echo "  - Web Arayüzü: http://localhost:3000"
echo "  - API Dokümantasyonu: http://localhost:8000/docs"
echo "  - Sistem Durumu: http://localhost:8000/health"
echo ""
echo "Varsayılan Ayarlar:"
echo "  - Maksimum Kamera: 4"
echo "  - GPU: $(if lspci | grep -i nvidia > /dev/null; then echo "Etkin"; else echo "Devre Dışı (CPU Modu)"; fi)"
echo ""
echo "Komutlar:"
echo "  - Başlat: docker-compose up -d"
echo "  - Durdur: docker-compose down"
echo "  - Logları Görüntüle: docker-compose logs -f"
echo "  - Yeniden Başlat: docker-compose restart"
echo ""
echo "================================================"