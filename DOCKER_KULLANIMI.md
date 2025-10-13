# 🐳 Docker ile Kullanım

## Gereksinimler

- Docker 20.10+
- Docker Compose 2.0+
- NVIDIA Docker Runtime (GPU kullanımı için)

## NVIDIA Docker Runtime Kurulumu

### Ubuntu/Debian

```bash
# NVIDIA Docker repository ekle
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

# NVIDIA Docker runtime yükle
sudo apt-get update
sudo apt-get install -y nvidia-docker2

# Docker'ı yeniden başlat
sudo systemctl restart docker

# Test et
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

## Kullanım

### 1. Docker Image Oluşturma

```bash
# Image'i build et
docker build -t industrial-ai-camera:latest .

# Build durumunu kontrol et
docker images | grep industrial-ai-camera
```

### 2. Docker Compose ile Başlatma (Önerilen)

```bash
# Servisi başlat
docker-compose up -d

# Logları izle
docker-compose logs -f

# Durumu kontrol et
docker-compose ps

# Durdur
docker-compose down
```

### 3. Manuel Docker Çalıştırma

```bash
# GPU ile çalıştır
docker run -d \
  --name ai-camera-system \
  --gpus all \
  --network host \
  -v $(pwd)/data/screenshots:/app/data/screenshots \
  -v $(pwd)/data/logs:/app/data/logs \
  -v $(pwd)/ai_models:/app/ai_models \
  -e DEVICE=cuda \
  industrial-ai-camera:latest

# CPU modunda çalıştır
docker run -d \
  --name ai-camera-system \
  --network host \
  -v $(pwd)/data/screenshots:/app/data/screenshots \
  -v $(pwd)/data/logs:/app/data/logs \
  -v $(pwd)/ai_models:/app/ai_models \
  -e DEVICE=cpu \
  industrial-ai-camera:latest
```

### 4. Container Yönetimi

```bash
# Container'ı başlat
docker start ai-camera-system

# Container'ı durdur
docker stop ai-camera-system

# Logları görüntüle
docker logs -f ai-camera-system

# Container içine gir
docker exec -it ai-camera-system bash

# Container'ı sil
docker rm -f ai-camera-system
```

## Web Arayüzüne Erişim

Container başladıktan sonra:
```
http://localhost:8000
```

## Veri Kalıcılığı

Docker volume'ları sayesinde veriler container silinse bile korunur:

- `./data/screenshots` - Kaydedilen görüntüler
- `./data/logs` - Log dosyaları
- `./ai_models` - AI model dosyaları

## Sorun Giderme

### GPU Erişim Hatası

```bash
# NVIDIA runtime kontrol
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Hata alırsanız:
sudo systemctl restart docker
```

### Port Zaten Kullanımda

```bash
# Port 8000'i kullanan servisi bul
sudo lsof -i :8000

# Alternatif port kullan
docker run -p 8080:8000 ...
```

### Volume Permission Hatası

```bash
# Klasör izinlerini düzelt
sudo chown -R $USER:$USER data/ ai_models/
```

## Production Deployment

### Docker Compose Production

`docker-compose.prod.yml`:
```yaml
version: '3.8'

services:
  ai-camera:
    image: industrial-ai-camera:latest
    deploy:
      replicas: 1
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    # ... diğer ayarlar
```

Çalıştırma:
```bash
docker-compose -f docker-compose.prod.yml up -d
```

## Güncelleme

```bash
# Yeni versiyonu pull et veya build et
docker-compose pull
# veya
docker-compose build

# Servisi yeniden başlat
docker-compose up -d
```

## Yedekleme

```bash
# Volume backup
docker run --rm \
  -v ai-camera-screenshots:/data \
  -v $(pwd):/backup \
  ubuntu tar czf /backup/screenshots-backup-$(date +%Y%m%d).tar.gz /data

# Restore
docker run --rm \
  -v ai-camera-screenshots:/data \
  -v $(pwd):/backup \
  ubuntu tar xzf /backup/screenshots-backup.tar.gz -C /data
```
