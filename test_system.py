"""
Sistem test scripti - GPU, bağımlılıklar ve temel fonksiyonları test eder
"""
import sys
import importlib


def test_python_version():
    """Python versiyonunu kontrol et"""
    print("🐍 Python Versiyonu Kontrolü...")
    version = sys.version_info
    print(f"   Python {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("   ❌ Python 3.8+ gerekli!")
        return False
    print("   ✅ Python versiyonu uygun")
    return True


def test_package(package_name, display_name=None):
    """Paketi test et"""
    if display_name is None:
        display_name = package_name
    
    try:
        importlib.import_module(package_name)
        print(f"   ✅ {display_name}")
        return True
    except ImportError:
        print(f"   ❌ {display_name} yüklenemedi")
        return False


def test_dependencies():
    """Bağımlılıkları kontrol et"""
    print("\n📦 Bağımlılık Kontrolü...")
    
    packages = [
        ('fastapi', 'FastAPI'),
        ('uvicorn', 'Uvicorn'),
        ('torch', 'PyTorch'),
        ('torchvision', 'TorchVision'),
        ('cv2', 'OpenCV'),
        ('numpy', 'NumPy'),
        ('PIL', 'Pillow'),
        ('pydantic', 'Pydantic'),
    ]
    
    results = [test_package(pkg, name) for pkg, name in packages]
    return all(results)


def test_cuda():
    """CUDA desteğini kontrol et"""
    print("\n🎯 GPU/CUDA Kontrolü...")
    
    try:
        import torch
        
        print(f"   PyTorch Versiyonu: {torch.__version__}")
        
        if torch.cuda.is_available():
            print(f"   ✅ CUDA kullanılabilir!")
            print(f"   GPU: {torch.cuda.get_device_name(0)}")
            print(f"   CUDA Versiyonu: {torch.version.cuda}")
            print(f"   GPU Sayısı: {torch.cuda.device_count()}")
            
            # Basit GPU testi
            x = torch.rand(5, 3).cuda()
            print(f"   ✅ GPU test başarılı")
            return True
        else:
            print("   ⚠️  CUDA kullanılamıyor - CPU modunda çalışacak")
            print("   İpucu: NVIDIA GPU ve CUDA driver kurulu olmalı")
            return False
            
    except Exception as e:
        print(f"   ❌ CUDA testi başarısız: {e}")
        return False


def test_yolo():
    """YOLO modelini test et"""
    print("\n🤖 AI Model Kontrolü...")
    
    try:
        from ultralytics import YOLO
        print("   ✅ Ultralytics YOLO yüklendi")
        
        # Küçük bir model yükle
        print("   Model yükleniyor (ilk seferde indirme yapılabilir)...")
        model = YOLO('yolov8n.pt')
        print("   ✅ YOLO modeli başarıyla yüklendi")
        
        return True
        
    except Exception as e:
        print(f"   ❌ YOLO testi başarısız: {e}")
        return False


def test_opencv():
    """OpenCV ve kamera desteğini test et"""
    print("\n📹 OpenCV Kontrolü...")
    
    try:
        import cv2
        print(f"   OpenCV Versiyonu: {cv2.__version__}")
        print("   ✅ OpenCV başarıyla yüklendi")
        return True
        
    except Exception as e:
        print(f"   ❌ OpenCV testi başarısız: {e}")
        return False


def test_backend_imports():
    """Backend modüllerini import et"""
    print("\n🔧 Backend Modül Kontrolü...")
    
    try:
        from backend.core.camera_manager import CameraManager
        from backend.core.ai_processor import AIProcessor
        from backend.core.processor import CameraProcessor
        from backend.models.camera import CameraConfig
        
        print("   ✅ CameraManager")
        print("   ✅ AIProcessor")
        print("   ✅ CameraProcessor")
        print("   ✅ Models")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Backend import hatası: {e}")
        return False


def main():
    """Ana test fonksiyonu"""
    print("=" * 60)
    print("🎥 Endüstriyel AI Kamera Sistemi - Sistem Testi")
    print("=" * 60)
    
    results = {
        'Python Versiyonu': test_python_version(),
        'Bağımlılıklar': test_dependencies(),
        'GPU/CUDA': test_cuda(),
        'OpenCV': test_opencv(),
        'YOLO Model': test_yolo(),
        'Backend Modüller': test_backend_imports(),
    }
    
    print("\n" + "=" * 60)
    print("📊 Test Sonuçları")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "✅ BAŞARILI" if result else "❌ BAŞARISIZ"
        print(f"{test_name:.<40} {status}")
    
    all_passed = all(results.values())
    
    print("=" * 60)
    if all_passed:
        print("🎉 Tüm testler başarılı! Sistem hazır.")
        print("\nSistemi başlatmak için:")
        print("  python -m backend.main")
        print("  veya")
        print("  ./run.sh")
    else:
        print("⚠️  Bazı testler başarısız. Lütfen hataları düzeltin.")
        print("\nGerekli paketleri yüklemek için:")
        print("  pip install -r requirements.txt")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
