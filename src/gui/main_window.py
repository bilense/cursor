"""
Ana Kullanıcı Arayüzü
4 kamera görüntüsü, kontroller ve ayarlar
"""

import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QGridLayout, QLabel, QPushButton, QSlider, 
                            QSpinBox, QComboBox, QTextEdit, QTabWidget,
                            QGroupBox, QCheckBox, QLineEdit, QMessageBox,
                            QFileDialog, QProgressBar, QStatusBar)
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QPixmap, QImage, QFont, QIcon
import logging
from typing import Dict, Optional, List
import os

class CameraDisplayWidget(QLabel):
    """Kamera görüntü widget'ı"""
    
    def __init__(self, camera_id: str, parent=None):
        super().__init__(parent)
        self.camera_id = camera_id
        self.setMinimumSize(320, 240)
        self.setStyleSheet("""
            QLabel {
                border: 2px solid #333;
                background-color: #000;
                color: #fff;
            }
        """)
        self.setText(f"Kamera {camera_id}\nBağlantı bekleniyor...")
        self.setAlignment(Qt.AlignCenter)
        self.setScaledContents(True)
    
    def update_frame(self, frame: np.ndarray):
        """Frame'i güncelle"""
        if frame is not None:
            # OpenCV BGR'yi RGB'ye çevir
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_frame.shape
            bytes_per_line = ch * w
            
            # QImage oluştur
            qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            
            # QPixmap'e çevir ve göster
            pixmap = QPixmap.fromImage(qt_image)
            self.setPixmap(pixmap)
        else:
            self.setText(f"Kamera {self.camera_id}\nGörüntü yok")
    
    def set_roi_overlay(self, roi: List[int]):
        """ROI overlay göster"""
        # Bu özellik daha sonra geliştirilebilir
        pass

class MainWindow(QMainWindow):
    """Ana pencere"""
    
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.logger = logging.getLogger(__name__)
        
        # Kamera display widget'ları
        self.camera_displays = {}
        
        # Timer'lar
        self.display_timer = QTimer()
        self.display_timer.timeout.connect(self.update_displays)
        
        # UI'yi başlat
        self.init_ui()
        self.start_display_timer()
    
    def init_ui(self):
        """Kullanıcı arayüzünü başlat"""
        self.setWindowTitle("Endüstriyel AI Kamera Sistemi")
        self.setGeometry(100, 100, 1400, 900)
        
        # Ana widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Ana layout
        main_layout = QHBoxLayout(central_widget)
        
        # Sol panel - Kamera görüntüleri
        left_panel = self.create_camera_panel()
        main_layout.addWidget(left_panel, 2)
        
        # Sağ panel - Kontroller ve ayarlar
        right_panel = self.create_control_panel()
        main_layout.addWidget(right_panel, 1)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Sistem hazır")
        
        # Menü çubuğu
        self.create_menu_bar()
    
    def create_camera_panel(self) -> QWidget:
        """Kamera görüntü panelini oluştur"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Başlık
        title = QLabel("Kamera Görüntüleri")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Kamera grid
        camera_grid = QGridLayout()
        
        # 4 kamera için display widget'ları oluştur
        for i in range(4):
            camera_id = f"camera_{i+1}"
            display = CameraDisplayWidget(camera_id)
            self.camera_displays[camera_id] = display
            
            row = i // 2
            col = i % 2
            camera_grid.addWidget(display, row, col)
        
        layout.addLayout(camera_grid)
        
        # Kamera kontrolleri
        camera_controls = self.create_camera_controls()
        layout.addWidget(camera_controls)
        
        return panel
    
    def create_camera_controls(self) -> QGroupBox:
        """Kamera kontrollerini oluştur"""
        group = QGroupBox("Kamera Kontrolleri")
        layout = QVBoxLayout(group)
        
        # Kamera açma/kapama butonları
        button_layout = QHBoxLayout()
        
        for i in range(4):
            camera_id = f"camera_{i+1}"
            btn = QPushButton(f"Kamera {i+1} Aç/Kapat")
            btn.clicked.connect(lambda checked, cid=camera_id: self.toggle_camera(cid))
            button_layout.addWidget(btn)
        
        layout.addLayout(button_layout)
        
        # ROI ayarları
        roi_group = QGroupBox("ROI Ayarları")
        roi_layout = QVBoxLayout(roi_group)
        
        # Kamera seçimi
        self.camera_selector = QComboBox()
        self.camera_selector.addItems([f"Kamera {i+1}" for i in range(4)])
        roi_layout.addWidget(QLabel("Kamera Seçin:"))
        roi_layout.addWidget(self.camera_selector)
        
        # ROI koordinatları
        roi_coords_layout = QHBoxLayout()
        roi_coords_layout.addWidget(QLabel("X:"))
        self.roi_x = QSpinBox()
        self.roi_x.setRange(0, 1920)
        roi_coords_layout.addWidget(self.roi_x)
        
        roi_coords_layout.addWidget(QLabel("Y:"))
        self.roi_y = QSpinBox()
        self.roi_y.setRange(0, 1080)
        roi_coords_layout.addWidget(self.roi_y)
        
        roi_coords_layout.addWidget(QLabel("W:"))
        self.roi_w = QSpinBox()
        self.roi_w.setRange(1, 1920)
        roi_coords_layout.addWidget(self.roi_w)
        
        roi_coords_layout.addWidget(QLabel("H:"))
        self.roi_h = QSpinBox()
        self.roi_h.setRange(1, 1080)
        roi_coords_layout.addWidget(self.roi_h)
        
        roi_layout.addLayout(roi_coords_layout)
        
        # ROI uygula butonu
        apply_roi_btn = QPushButton("ROI Uygula")
        apply_roi_btn.clicked.connect(self.apply_roi)
        roi_layout.addWidget(apply_roi_btn)
        
        layout.addWidget(roi_group)
        
        return group
    
    def create_control_panel(self) -> QWidget:
        """Kontrol panelini oluştur"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Tab widget
        tab_widget = QTabWidget()
        
        # Sistem ayarları tab'ı
        system_tab = self.create_system_tab()
        tab_widget.addTab(system_tab, "Sistem")
        
        # AI ayarları tab'ı
        ai_tab = self.create_ai_tab()
        tab_widget.addTab(ai_tab, "AI Modelleri")
        
        # Bildirimler tab'ı
        notification_tab = self.create_notification_tab()
        tab_widget.addTab(notification_tab, "Bildirimler")
        
        # Log tab'ı
        log_tab = self.create_log_tab()
        tab_widget.addTab(log_tab, "Loglar")
        
        layout.addWidget(tab_widget)
        
        return panel
    
    def create_system_tab(self) -> QWidget:
        """Sistem ayarları tab'ını oluştur"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Cycle time ayarı
        cycle_group = QGroupBox("Cycle Time")
        cycle_layout = QVBoxLayout(cycle_group)
        
        cycle_layout.addWidget(QLabel("Cycle Time (saniye):"))
        self.cycle_time_slider = QSlider(Qt.Horizontal)
        self.cycle_time_slider.setRange(1, 60)
        self.cycle_time_slider.setValue(5)
        self.cycle_time_slider.valueChanged.connect(self.update_cycle_time)
        cycle_layout.addWidget(self.cycle_time_slider)
        
        self.cycle_time_label = QLabel("5 saniye")
        cycle_layout.addWidget(self.cycle_time_label)
        
        layout.addWidget(cycle_group)
        
        # Sistem durumu
        status_group = QGroupBox("Sistem Durumu")
        status_layout = QVBoxLayout(status_group)
        
        self.status_labels = {}
        status_items = [
            ("Aktif Kameralar", "0"),
            ("GPU Kullanımı", "0%"),
            ("Bellek Kullanımı", "0 MB"),
            ("Toplam Tespit", "0")
        ]
        
        for label_text, value in status_items:
            label = QLabel(f"{label_text}: {value}")
            self.status_labels[label_text] = label
            status_layout.addWidget(label)
        
        layout.addWidget(status_group)
        
        # Sistem kontrolleri
        control_group = QGroupBox("Sistem Kontrolleri")
        control_layout = QVBoxLayout(control_group)
        
        start_btn = QPushButton("Sistemi Başlat")
        start_btn.clicked.connect(self.start_system)
        control_layout.addWidget(start_btn)
        
        stop_btn = QPushButton("Sistemi Durdur")
        stop_btn.clicked.connect(self.stop_system)
        control_layout.addWidget(stop_btn)
        
        test_btn = QPushButton("Test Bildirimi")
        test_btn.clicked.connect(self.test_notification)
        control_layout.addWidget(test_btn)
        
        layout.addWidget(control_group)
        
        return widget
    
    def create_ai_tab(self) -> QWidget:
        """AI ayarları tab'ını oluştur"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Nesne tespiti ayarları
        object_group = QGroupBox("Nesne Tespiti")
        object_layout = QVBoxLayout(object_group)
        
        self.object_detection_cb = QCheckBox("Nesne Tespiti Etkin")
        self.object_detection_cb.setChecked(True)
        object_layout.addWidget(self.object_detection_cb)
        
        object_layout.addWidget(QLabel("Güven Eşiği:"))
        self.confidence_slider = QSlider(Qt.Horizontal)
        self.confidence_slider.setRange(10, 95)
        self.confidence_slider.setValue(50)
        self.confidence_slider.valueChanged.connect(self.update_confidence)
        object_layout.addWidget(self.confidence_slider)
        
        self.confidence_label = QLabel("0.50")
        object_layout.addWidget(self.confidence_label)
        
        layout.addWidget(object_group)
        
        # Anomali tespiti ayarları
        anomaly_group = QGroupBox("Anomali Tespiti")
        anomaly_layout = QVBoxLayout(anomaly_group)
        
        self.anomaly_detection_cb = QCheckBox("Anomali Tespiti Etkin")
        self.anomaly_detection_cb.setChecked(True)
        anomaly_layout.addWidget(self.anomaly_detection_cb)
        
        anomaly_layout.addWidget(QLabel("Anomali Eşiği:"))
        self.anomaly_threshold_slider = QSlider(Qt.Horizontal)
        self.anomaly_threshold_slider.setRange(10, 95)
        self.anomaly_threshold_slider.setValue(80)
        anomaly_layout.addWidget(self.anomaly_threshold_slider)
        
        self.anomaly_threshold_label = QLabel("0.80")
        anomaly_layout.addWidget(self.anomaly_threshold_label)
        
        layout.addWidget(anomaly_group)
        
        # Model yönetimi
        model_group = QGroupBox("Model Yönetimi")
        model_layout = QVBoxLayout(model_group)
        
        load_model_btn = QPushButton("Modelleri Yeniden Yükle")
        load_model_btn.clicked.connect(self.reload_models)
        model_layout.addWidget(load_model_btn)
        
        train_anomaly_btn = QPushButton("Anomali Modelini Eğit")
        train_anomaly_btn.clicked.connect(self.train_anomaly_model)
        model_layout.addWidget(train_anomaly_btn)
        
        layout.addWidget(model_group)
        
        return widget
    
    def create_notification_tab(self) -> QWidget:
        """Bildirim ayarları tab'ını oluştur"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Bildirim türleri
        notification_group = QGroupBox("Bildirim Türleri")
        notification_layout = QVBoxLayout(notification_group)
        
        self.email_cb = QCheckBox("Email Bildirimi")
        self.email_cb.setChecked(True)
        notification_layout.addWidget(self.email_cb)
        
        self.sound_cb = QCheckBox("Ses Bildirimi")
        self.sound_cb.setChecked(True)
        notification_layout.addWidget(self.sound_cb)
        
        self.log_cb = QCheckBox("Log Bildirimi")
        self.log_cb.setChecked(True)
        notification_layout.addWidget(self.log_cb)
        
        layout.addWidget(notification_group)
        
        # Email ayarları
        email_group = QGroupBox("Email Ayarları")
        email_layout = QVBoxLayout(email_group)
        
        email_layout.addWidget(QLabel("SMTP Sunucu:"))
        self.smtp_server = QLineEdit("smtp.gmail.com")
        email_layout.addWidget(self.smtp_server)
        
        email_layout.addWidget(QLabel("Port:"))
        self.smtp_port = QSpinBox()
        self.smtp_port.setRange(1, 65535)
        self.smtp_port.setValue(587)
        email_layout.addWidget(self.smtp_port)
        
        email_layout.addWidget(QLabel("Kullanıcı Adı:"))
        self.email_username = QLineEdit()
        email_layout.addWidget(self.email_username)
        
        email_layout.addWidget(QLabel("Şifre:"))
        self.email_password = QLineEdit()
        self.email_password.setEchoMode(QLineEdit.Password)
        email_layout.addWidget(self.email_password)
        
        layout.addWidget(email_group)
        
        # Bildirim geçmişi
        history_group = QGroupBox("Bildirim Geçmişi")
        history_layout = QVBoxLayout(history_group)
        
        self.notification_history = QTextEdit()
        self.notification_history.setMaximumHeight(200)
        history_layout.addWidget(self.notification_history)
        
        clear_history_btn = QPushButton("Geçmişi Temizle")
        clear_history_btn.clicked.connect(self.clear_notification_history)
        history_layout.addWidget(clear_history_btn)
        
        layout.addWidget(history_group)
        
        return widget
    
    def create_log_tab(self) -> QWidget:
        """Log tab'ını oluştur"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Log görüntüleme
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        layout.addWidget(self.log_display)
        
        # Log kontrolleri
        log_controls = QHBoxLayout()
        
        refresh_log_btn = QPushButton("Logları Yenile")
        refresh_log_btn.clicked.connect(self.refresh_logs)
        log_controls.addWidget(refresh_log_btn)
        
        clear_log_btn = QPushButton("Logları Temizle")
        clear_log_btn.clicked.connect(self.clear_logs)
        log_controls.addWidget(clear_log_btn)
        
        save_log_btn = QPushButton("Logları Kaydet")
        save_log_btn.clicked.connect(self.save_logs)
        log_controls.addWidget(save_log_btn)
        
        layout.addLayout(log_controls)
        
        return widget
    
    def create_menu_bar(self):
        """Menü çubuğunu oluştur"""
        menubar = self.menuBar()
        
        # Dosya menüsü
        file_menu = menubar.addMenu('Dosya')
        
        load_config_action = file_menu.addAction('Konfigürasyon Yükle')
        load_config_action.triggered.connect(self.load_config)
        
        save_config_action = file_menu.addAction('Konfigürasyon Kaydet')
        save_config_action.triggered.connect(self.save_config)
        
        file_menu.addSeparator()
        
        exit_action = file_menu.addAction('Çıkış')
        exit_action.triggered.connect(self.close)
        
        # Yardım menüsü
        help_menu = menubar.addMenu('Yardım')
        
        about_action = help_menu.addAction('Hakkında')
        about_action.triggered.connect(self.show_about)
    
    def start_display_timer(self):
        """Display timer'ını başlat"""
        self.display_timer.start(100)  # 100ms
    
    def update_displays(self):
        """Kamera görüntülerini güncelle"""
        if hasattr(self.system, 'camera_manager'):
            frames = self.system.camera_manager.capture_frames()
            
            for camera_id, frame in frames.items():
                if camera_id in self.camera_displays:
                    self.camera_displays[camera_id].update_frame(frame)
    
    def toggle_camera(self, camera_id: str):
        """Kamerayı aç/kapat"""
        if hasattr(self.system, 'camera_manager'):
            if self.system.camera_manager.is_camera_active(camera_id):
                self.system.camera_manager.disable_camera(camera_id)
                self.status_bar.showMessage(f"{camera_id} kapatıldı")
            else:
                if self.system.camera_manager.enable_camera(camera_id):
                    self.status_bar.showMessage(f"{camera_id} açıldı")
                else:
                    QMessageBox.warning(self, "Hata", f"{camera_id} açılamadı!")
    
    def apply_roi(self):
        """ROI ayarını uygula"""
        camera_index = self.camera_selector.currentIndex()
        camera_id = f"camera_{camera_index + 1}"
        
        roi = [
            self.roi_x.value(),
            self.roi_y.value(),
            self.roi_w.value(),
            self.roi_h.value()
        ]
        
        if hasattr(self.system, 'camera_manager'):
            self.system.camera_manager.set_roi(camera_id, roi)
            self.status_bar.showMessage(f"{camera_id} ROI güncellendi")
    
    def update_cycle_time(self, value):
        """Cycle time'ı güncelle"""
        self.cycle_time_label.setText(f"{value} saniye")
        if hasattr(self.system, 'cycle_timer'):
            self.system.cycle_timer.setInterval(value * 1000)
    
    def update_confidence(self, value):
        """Güven eşiğini güncelle"""
        confidence = value / 100.0
        self.confidence_label.setText(f"{confidence:.2f}")
        # AI processor'da güncelleme yapılabilir
    
    def start_system(self):
        """Sistemi başlat"""
        self.status_bar.showMessage("Sistem başlatılıyor...")
        # Sistem başlatma işlemleri
    
    def stop_system(self):
        """Sistemi durdur"""
        self.status_bar.showMessage("Sistem durduruluyor...")
        # Sistem durdurma işlemleri
    
    def test_notification(self):
        """Test bildirimi gönder"""
        if hasattr(self.system, 'notification_system'):
            self.system.notification_system.test_notification()
            self.status_bar.showMessage("Test bildirimi gönderildi")
    
    def reload_models(self):
        """Modelleri yeniden yükle"""
        if hasattr(self.system, 'ai_processor'):
            if self.system.ai_processor.load_models():
                self.status_bar.showMessage("Modeller yeniden yüklendi")
            else:
                QMessageBox.warning(self, "Hata", "Model yükleme hatası!")
    
    def train_anomaly_model(self):
        """Anomali modelini eğit"""
        QMessageBox.information(self, "Bilgi", "Anomali modeli eğitimi başlatılacak")
        # Eğitim işlemleri
    
    def clear_notification_history(self):
        """Bildirim geçmişini temizle"""
        if hasattr(self.system, 'notification_system'):
            self.system.notification_system.clear_notification_history()
            self.notification_history.clear()
            self.status_bar.showMessage("Bildirim geçmişi temizlendi")
    
    def refresh_logs(self):
        """Logları yenile"""
        # Log dosyasından oku ve göster
        try:
            with open('ai_camera_system.log', 'r', encoding='utf-8') as f:
                logs = f.read()
                self.log_display.setPlainText(logs)
        except FileNotFoundError:
            self.log_display.setPlainText("Log dosyası bulunamadı")
    
    def clear_logs(self):
        """Logları temizle"""
        self.log_display.clear()
    
    def save_logs(self):
        """Logları kaydet"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Logları Kaydet", "logs.txt", "Text Files (*.txt)"
        )
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.log_display.toPlainText())
    
    def load_config(self):
        """Konfigürasyon yükle"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Konfigürasyon Yükle", "", "YAML Files (*.yaml *.yml)"
        )
        if filename:
            # Konfigürasyon yükleme işlemleri
            pass
    
    def save_config(self):
        """Konfigürasyon kaydet"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Konfigürasyon Kaydet", "config.yaml", "YAML Files (*.yaml *.yml)"
        )
        if filename:
            # Konfigürasyon kaydetme işlemleri
            pass
    
    def show_about(self):
        """Hakkında dialog'u göster"""
        QMessageBox.about(self, "Hakkında", 
                         "Endüstriyel AI Kamera Sistemi\n"
                         "Nesne tespiti, anomali tespiti ve sınıflandırma\n"
                         "Versiyon 1.0")
    
    def closeEvent(self, event):
        """Pencere kapatılırken"""
        if hasattr(self.system, 'camera_manager'):
            self.system.camera_manager.stop_all_cameras()
        event.accept()