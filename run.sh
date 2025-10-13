#!/bin/bash

# Endüstriyel AI Kamera Sistemi Çalıştırma Scripti

# Renk kodları
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=========================================="
echo "Endüstriyel AI Kamera Sistemi"
echo "=========================================="

# Sanal ortamı kontrol et
if [ ! -d "venv" ]; then
    echo -e "${RED}Hata: Sanal ortam bulunamadı. Önce ./install.sh çalıştırın.${NC}"
    exit 1
fi

# Sanal ortamı aktifleştir
echo "Sanal ortam aktifleştiriliyor..."
source venv/bin/activate

# Python sürümünü kontrol et
PYTHON_VERSION=$(python --version 2>&1)
echo "Python sürümü: $PYTHON_VERSION"

# Gerekli modülleri kontrol et
echo "Modüller kontrol ediliyor..."
python -c "
import sys
try:
    import cv2
    import torch
    import numpy as np
    from PyQt5.QtWidgets import QApplication
    print('✓ Tüm modüller yüklü')
except ImportError as e:
    print(f'✗ Modül hatası: {e}')
    sys.exit(1)
"

if [ $? -ne 0 ]; then
    echo -e "${RED}Hata: Gerekli modüller bulunamadı. Önce ./install.sh çalıştırın.${NC}"
    exit 1
fi

# Konfigürasyon dosyasını kontrol et
if [ ! -f "config_local.yaml" ]; then
    echo -e "${YELLOW}Uyarı: config_local.yaml bulunamadı. config.yaml kullanılıyor.${NC}"
    CONFIG_FILE="config.yaml"
else
    CONFIG_FILE="config_local.yaml"
fi

echo "Konfigürasyon dosyası: $CONFIG_FILE"

# GPU durumunu kontrol et
if command -v nvidia-smi &> /dev/null; then
    echo "NVIDIA GPU durumu:"
    nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader,nounits
else
    echo -e "${YELLOW}Uyarı: NVIDIA GPU bulunamadı. CPU modunda çalışacak.${NC}"
fi

echo ""
echo "Sistem başlatılıyor..."
echo "Çıkmak için Ctrl+C kullanın"
echo ""

# Sistemi başlat
python main.py --config "$CONFIG_FILE"