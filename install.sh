#!/bin/bash

# Endüstriyel AI Kamera Sistemi Kurulum Scripti
# Ubuntu 20.04+ için optimize edilmiştir

set -e

echo "=========================================="
echo "Endüstriyel AI Kamera Sistemi Kurulumu"
echo "=========================================="

# Renk kodları
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Hata fonksiyonu
error_exit() {
    echo -e "${RED}Hata: $1${NC}" >&2
    exit 1
}

# Başarı mesajı
success_msg() {
    echo -e "${GREEN}✓ $1${NC}"
}

# Uyarı mesajı
warning_msg() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Sistem kontrolü
check_system() {
    echo "Sistem gereksinimleri kontrol ediliyor..."
    
    # Python sürümü kontrolü
    if ! command -v python3 &> /dev/null; then
        error_exit "Python3 bulunamadı. Lütfen Python 3.8+ yükleyin."
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    if [[ $(echo "$PYTHON_VERSION < 3.8" | bc -l) -eq 1 ]]; then
        error_exit "Python 3.8+ gerekli. Mevcut sürüm: $PYTHON_VERSION"
    fi
    success_msg "Python $PYTHON_VERSION bulundu"
    
    # pip kontrolü
    if ! command -v pip3 &> /dev/null; then
        error_exit "pip3 bulunamadı. Lütfen pip yükleyin."
    fi
    success_msg "pip3 bulundu"
    
    # CUDA kontrolü
    if command -v nvidia-smi &> /dev/null; then
        success_msg "NVIDIA GPU bulundu"
        nvidia-smi --query-gpu=name --format=csv,noheader,nounits
    else
        warning_msg "NVIDIA GPU bulunamadı. CPU modunda çalışacak."
    fi
}

# Sistem paketlerini güncelle
update_system() {
    echo "Sistem paketleri güncelleniyor..."
    sudo apt update && sudo apt upgrade -y
    success_msg "Sistem paketleri güncellendi"
}

# Gerekli sistem paketlerini yükle
install_system_packages() {
    echo "Gerekli sistem paketleri yükleniyor..."
    
    PACKAGES=(
        "python3-dev"
        "python3-pip"
        "python3-venv"
        "build-essential"
        "cmake"
        "pkg-config"
        "libopencv-dev"
        "libgtk-3-dev"
        "libavcodec-dev"
        "libavformat-dev"
        "libswscale-dev"
        "libv4l-dev"
        "libxvidcore-dev"
        "libx264-dev"
        "libjpeg-dev"
        "libpng-dev"
        "libtiff-dev"
        "libatlas-base-dev"
        "gfortran"
        "wget"
        "curl"
        "git"
    )
    
    for package in "${PACKAGES[@]}"; do
        if ! dpkg -l | grep -q "^ii  $package "; then
            echo "Yükleniyor: $package"
            sudo apt install -y "$package"
        else
            success_msg "$package zaten yüklü"
        fi
    done
    
    success_msg "Sistem paketleri yüklendi"
}

# CUDA kurulumu (opsiyonel)
install_cuda() {
    if command -v nvidia-smi &> /dev/null; then
        echo "CUDA kurulumu kontrol ediliyor..."
        
        if ! command -v nvcc &> /dev/null; then
            echo "CUDA kurulumu başlatılıyor..."
            
            # CUDA repository ekle
            wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2004/x86_64/cuda-ubuntu2004.pin
            sudo mv cuda-ubuntu2004.pin /etc/apt/preferences.d/cuda-repository-pin-600
            wget https://developer.download.nvidia.com/compute/cuda/11.8.0/local_installers/cuda-repo-ubuntu2004-11-8-local_11.8.0-520.61.05-1_amd64.deb
            sudo dpkg -i cuda-repo-ubuntu2004-11-8-local_11.8.0-520.61.05-1_amd64.deb
            sudo cp /var/cuda-repo-ubuntu2004-11-8-local/cuda-*-keyring.gpg /usr/share/keyrings/
            sudo apt update
            sudo apt install -y cuda
            
            success_msg "CUDA yüklendi"
        else
            success_msg "CUDA zaten yüklü"
        fi
    else
        warning_msg "NVIDIA GPU bulunamadı, CUDA kurulumu atlanıyor"
    fi
}

# Python sanal ortamı oluştur
create_venv() {
    echo "Python sanal ortamı oluşturuluyor..."
    
    if [ -d "venv" ]; then
        warning_msg "Sanal ortam zaten mevcut"
    else
        python3 -m venv venv
        success_msg "Sanal ortam oluşturuldu"
    fi
    
    # Sanal ortamı aktifleştir
    source venv/bin/activate
    success_msg "Sanal ortam aktifleştirildi"
}

# Python bağımlılıklarını yükle
install_python_packages() {
    echo "Python bağımlılıkları yükleniyor..."
    
    # pip'i güncelle
    pip install --upgrade pip
    
    # PyTorch kurulumu (CUDA varsa)
    if command -v nvidia-smi &> /dev/null; then
        echo "PyTorch CUDA sürümü yükleniyor..."
        pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
    else
        echo "PyTorch CPU sürümü yükleniyor..."
        pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
    fi
    
    # Diğer bağımlılıklar
    pip install -r requirements.txt
    
    success_msg "Python bağımlılıkları yüklendi"
}

# Konfigürasyon dosyalarını hazırla
setup_config() {
    echo "Konfigürasyon dosyaları hazırlanıyor..."
    
    if [ ! -f "config_local.yaml" ]; then
        cp config.yaml config_local.yaml
        success_msg "Konfigürasyon dosyası oluşturuldu: config_local.yaml"
    else
        success_msg "Konfigürasyon dosyası zaten mevcut"
    fi
    
    # Gerekli dizinleri oluştur
    mkdir -p detections
    mkdir -p config_backups
    mkdir -p logs
    mkdir -p models
    
    success_msg "Dizinler oluşturuldu"
}

# Test çalıştır
run_tests() {
    echo "Sistem testleri çalıştırılıyor..."
    
    if python test_system.py; then
        success_msg "Tüm testler başarılı"
    else
        warning_msg "Bazı testler başarısız, ancak kurulum devam ediyor"
    fi
}

# Ana kurulum fonksiyonu
main() {
    echo "Kurulum başlatılıyor..."
    
    check_system
    update_system
    install_system_packages
    install_cuda
    create_venv
    install_python_packages
    setup_config
    run_tests
    
    echo ""
    echo "=========================================="
    echo -e "${GREEN}Kurulum tamamlandı!${NC}"
    echo "=========================================="
    echo ""
    echo "Sistemi başlatmak için:"
    echo "  source venv/bin/activate"
    echo "  python main.py"
    echo ""
    echo "Test çalıştırmak için:"
    echo "  python test_system.py"
    echo ""
    echo "Konfigürasyonu düzenlemek için:"
    echo "  nano config_local.yaml"
    echo ""
    echo -e "${YELLOW}Not: RTSP kamera URL'lerini config_local.yaml dosyasında güncelleyin.${NC}"
}

# Script'i çalıştır
main "$@"