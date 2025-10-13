#!/bin/bash

# Endüstriyel AI Kamera Sistemi Başlatma Scripti

echo "=========================================="
echo "Endüstriyel AI Kamera Sistemi"
echo "=========================================="

# Sanal ortamı kontrol et
if [ ! -d "venv" ]; then
    echo "⚠️  Sanal ortam bulunamadı. Oluşturuluyor..."
    python3 -m venv venv
fi

# Sanal ortamı aktifleştir
echo "📦 Sanal ortam aktifleştiriliyor..."
source venv/bin/activate

# Bağımlılıkları kontrol et
echo "🔍 Bağımlılıklar kontrol ediliyor..."
pip install -q -r requirements.txt

# CUDA kontrolü
echo "🎯 GPU kontrolü..."
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"

# Sunucuyu başlat
echo "🚀 Sunucu başlatılıyor..."
echo "📱 Web arayüzü: http://localhost:8000"
echo "=========================================="

python -m backend.main
