#!/usr/bin/env python3
"""
Endüstriyel AI Kamera Sistemi - Başlatma Scripti
Bu script uygulamayı başlatmak için kullanılır.
"""

import sys
import os

# Proje kök dizinini Python path'ine ekle
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Ana uygulamayı başlat
from src.main import main

if __name__ == "__main__":
    sys.exit(main())