"""
Ana Kullanıcı Arayüzü - PyQt5 Tabanlı
"""
import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QLabel, QPushButton, 
                             QComboBox, QSpinBox, QCheckBox, QTextEdit, QTabWidget,
                             QGroupBox, QSlider, QProgressBar, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QSplitter, QFrame,
                             QScrollArea, QDialog, QDialogButtonBox, QFormLayout,
                             QLineEdit, QMessageBox, QFileDialog, QStatusBar)
from PyQt5.QtCore import (Qt, QTimer, QThread, pyqtSignal, QMutex, QMutexLocker,
                          QSize, QRect)
from PyQt5.QtGui import (QPixmap, QImage, QPainter, QPen, QColor, QFont, 
                         QIcon, QBrush, QPalette)
from typing import Dict, List, Any, Optional
import os
from datetime import datetime

class CameraDisplayWidget(QLabel):
    """Kamera görüntü widget'ı"""
    
    # Sinyaller
    mouse_pressed = pyqtSignal(int, int)
    mouse_moved = pyqtSignal(int, int)
    mouse_released = pyqtSignal(int, int)
    roi_selected = pyqtSignal(dict)
    
    def __init__(self, camera_id: int):
        super().__init__()
        self.camera_id = camera_id
        self.setMinimumSize(320, 240)
        self.setStyleSheet("border: 2px solid gray; background-color: black;")
        self.setAlignment(Qt.AlignCenter)
        self.setText(f"Kamera {camera_id}\nBağlı Değil")
        
        # ROI seçimi için değişkenler
        self.roi_selection_active = False
        self.roi_start_point = None
        self.roi_end_point = None
        self.current_roi = None
        
        # Mouse tracking
        self.setMouseTracking(True)
        
        # Görüntü değişkenleri
        self.current_frame = None
        self.display_frame = None
        
    def set_frame(self, frame: np.ndarray):
        """Frame güncelle"""
        if frame is None:
            self.setText(f"Kamera {self.camera_id}\nBağlı Değil")
            return
        
        self.current_frame = frame.copy()
        self.update_display()
    
    def update_display(self):
        """Görüntüyü güncelle"""
        if self.current_frame is None:
            return
        
        # Frame'i kopyala
        display_frame = self.current_frame.copy()
        
        # ROI çiz
        if self.current_roi:
            self.draw_roi(display_frame, self.current_roi, (0, 255, 0), "ROI")
        
        # Aktif seçimi çiz
        if (self.roi_selection_active and 
            self.roi_start_point and self.roi_end_point):
            x1, y1 = self.roi_start_point
            x2, y2 = self.roi_end_point
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
        
        # QPixmap'e çevir ve göster
        self.display_frame = display_frame
        self.show_frame(display_frame)
    
    def show_frame(self, frame: np.ndarray):
        """Frame'i widget üzerinde göster"""
        try:
            # BGR'den RGB'ye çevir
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # QImage oluştur
            h, w, ch = rgb_frame.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            
            # Widget boyutuna ölçekle
            widget_size = self.size()
            scaled_image = qt_image.scaled(widget_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            # QPixmap'e çevir ve göster
            pixmap = QPixmap.fromImage(scaled_image)
            self.setPixmap(pixmap)
            
        except Exception as e:
            print(f"Frame gösterme hatası: {e}")
    
    def draw_roi(self, frame: np.ndarray, roi: Dict[str, int], 
                 color: tuple = (0, 255, 0), label: str = "ROI"):
        """ROI çiz"""
        if not roi or roi.get("width", 0) <= 0 or roi.get("height", 0) <= 0:
            return
        
        x, y, w, h = roi["x"], roi["y"], roi["width"], roi["height"]
        
        # ROI çerçevesi
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        # Label
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        cv2.rectangle(frame, (x, y - label_size[1] - 10), 
                     (x + label_size[0], y), color, -1)
        cv2.putText(frame, label, (x, y - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    def start_roi_selection(self):
        """ROI seçimini başlat"""
        self.roi_selection_active = True
        self.roi_start_point = None
        self.roi_end_point = None
        self.setCursor(Qt.CrossCursor)
    
    def stop_roi_selection(self):
        """ROI seçimini durdur"""
        self.roi_selection_active = False
        self.roi_start_point = None
        self.roi_end_point = None
        self.setCursor(Qt.ArrowCursor)
        self.update_display()
    
    def set_roi(self, roi: Dict[str, int]):
        """ROI ayarla"""
        self.current_roi = roi.copy() if roi else None
        self.update_display()
    
    def mousePressEvent(self, event):
        """Mouse basma eventi"""
        if self.roi_selection_active and event.button() == Qt.LeftButton:
            # Widget koordinatlarını frame koordinatlarına çevir
            frame_pos = self.widget_to_frame_coordinates(event.x(), event.y())
            if frame_pos:
                self.roi_start_point = frame_pos
                self.mouse_pressed.emit(frame_pos[0], frame_pos[1])
    
    def mouseMoveEvent(self, event):
        """Mouse hareket eventi"""
        if (self.roi_selection_active and 
            self.roi_start_point and 
            event.buttons() & Qt.LeftButton):
            
            frame_pos = self.widget_to_frame_coordinates(event.x(), event.y())
            if frame_pos:
                self.roi_end_point = frame_pos
                self.update_display()
                self.mouse_moved.emit(frame_pos[0], frame_pos[1])
    
    def mouseReleaseEvent(self, event):
        """Mouse bırakma eventi"""
        if (self.roi_selection_active and 
            event.button() == Qt.LeftButton and 
            self.roi_start_point and self.roi_end_point):
            
            # ROI hesapla
            x1, y1 = self.roi_start_point
            x2, y2 = self.roi_end_point
            
            x = min(x1, x2)
            y = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            if width > 10 and height > 10:  # Minimum boyut kontrolü
                roi = {"x": x, "y": y, "width": width, "height": height}
                self.current_roi = roi
                self.roi_selected.emit(roi)
            
            self.stop_roi_selection()
            self.mouse_released.emit(x2, y2)
    
    def widget_to_frame_coordinates(self, widget_x: int, widget_y: int) -> Optional[tuple]:
        """Widget koordinatlarını frame koordinatlarına çevir"""
        if self.current_frame is None:
            return None
        
        try:
            # Widget ve frame boyutları
            widget_size = self.size()
            frame_h, frame_w = self.current_frame.shape[:2]
            
            # Ölçekleme faktörü hesapla
            scale_x = frame_w / widget_size.width()
            scale_y = frame_h / widget_size.height()
            
            # Aspect ratio koruması için
            scale = max(scale_x, scale_y)
            
            # Gerçek görüntü boyutları widget içinde
            display_w = int(frame_w / scale)
            display_h = int(frame_h / scale)
            
            # Merkez offset
            offset_x = (widget_size.width() - display_w) // 2
            offset_y = (widget_size.height() - display_h) // 2
            
            # Widget koordinatlarını düzelt
            adjusted_x = widget_x - offset_x
            adjusted_y = widget_y - offset_y
            
            # Frame koordinatlarına çevir
            frame_x = int(adjusted_x * scale)
            frame_y = int(adjusted_y * scale)
            
            # Sınırları kontrol et
            if (0 <= frame_x < frame_w and 0 <= frame_y < frame_h):
                return (frame_x, frame_y)
            
            return None
            
        except Exception as e:
            print(f"Koordinat çevirme hatası: {e}")
            return None

class CameraControlWidget(QWidget):
    """Kamera kontrol widget'ı"""
    
    # Sinyaller
    camera_connect_requested = pyqtSignal(int)
    camera_disconnect_requested = pyqtSignal(int)
    stream_start_requested = pyqtSignal(int)
    stream_stop_requested = pyqtSignal(int)
    roi_selection_requested = pyqtSignal(int)
    screenshot_requested = pyqtSignal(int)
    
    def __init__(self, camera_id: int):
        super().__init__()
        self.camera_id = camera_id
        self.setup_ui()
        
    def setup_ui(self):
        """UI kurulumu"""
        layout = QVBoxLayout()
        
        # Kamera bilgileri
        self.info_label = QLabel(f"Kamera {self.camera_id}")
        self.info_label.setFont(QFont("Arial", 10, QFont.Bold))
        layout.addWidget(self.info_label)
        
        # Durum
        self.status_label = QLabel("Bağlı Değil")
        self.status_label.setStyleSheet("color: red;")
        layout.addWidget(self.status_label)
        
        # Bağlantı kontrolleri
        button_layout = QHBoxLayout()
        
        self.connect_btn = QPushButton("Bağlan")
        self.connect_btn.clicked.connect(lambda: self.camera_connect_requested.emit(self.camera_id))
        button_layout.addWidget(self.connect_btn)
        
        self.disconnect_btn = QPushButton("Kes")
        self.disconnect_btn.clicked.connect(lambda: self.camera_disconnect_requested.emit(self.camera_id))
        self.disconnect_btn.setEnabled(False)
        button_layout.addWidget(self.disconnect_btn)
        
        layout.addLayout(button_layout)
        
        # Stream kontrolleri
        stream_layout = QHBoxLayout()
        
        self.start_stream_btn = QPushButton("Canlı")
        self.start_stream_btn.clicked.connect(lambda: self.stream_start_requested.emit(self.camera_id))
        self.start_stream_btn.setEnabled(False)
        stream_layout.addWidget(self.start_stream_btn)
        
        self.stop_stream_btn = QPushButton("Durdur")
        self.stop_stream_btn.clicked.connect(lambda: self.stream_stop_requested.emit(self.camera_id))
        self.stop_stream_btn.setEnabled(False)
        stream_layout.addWidget(self.stop_stream_btn)
        
        layout.addLayout(stream_layout)
        
        # ROI ve Screenshot
        action_layout = QHBoxLayout()
        
        self.roi_btn = QPushButton("ROI Seç")
        self.roi_btn.clicked.connect(lambda: self.roi_selection_requested.emit(self.camera_id))
        self.roi_btn.setEnabled(False)
        action_layout.addWidget(self.roi_btn)
        
        self.screenshot_btn = QPushButton("SS Al")
        self.screenshot_btn.clicked.connect(lambda: self.screenshot_requested.emit(self.camera_id))
        self.screenshot_btn.setEnabled(False)
        action_layout.addWidget(self.screenshot_btn)
        
        layout.addLayout(action_layout)
        
        # ROI bilgileri
        self.roi_info = QLabel("ROI: Seçilmedi")
        self.roi_info.setStyleSheet("font-size: 8pt; color: gray;")
        layout.addWidget(self.roi_info)
        
        self.setLayout(layout)
        self.setMaximumWidth(150)
    
    def update_status(self, is_connected: bool, is_streaming: bool):
        """Durum güncelle"""
        if is_connected:
            if is_streaming:
                self.status_label.setText("Canlı Yayın")
                self.status_label.setStyleSheet("color: green;")
            else:
                self.status_label.setText("Bağlı")
                self.status_label.setStyleSheet("color: blue;")
        else:
            self.status_label.setText("Bağlı Değil")
            self.status_label.setStyleSheet("color: red;")
        
        # Buton durumları
        self.connect_btn.setEnabled(not is_connected)
        self.disconnect_btn.setEnabled(is_connected)
        self.start_stream_btn.setEnabled(is_connected and not is_streaming)
        self.stop_stream_btn.setEnabled(is_connected and is_streaming)
        self.roi_btn.setEnabled(is_connected)
        self.screenshot_btn.setEnabled(is_connected)
    
    def update_roi_info(self, roi: Dict[str, int]):
        """ROI bilgisini güncelle"""
        if roi and roi.get("width", 0) > 0:
            self.roi_info.setText(f"ROI: {roi['width']}x{roi['height']}")
        else:
            self.roi_info.setText("ROI: Seçilmedi")

class NotificationWidget(QWidget):
    """Bildirim widget'ı"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        
    def setup_ui(self):
        """UI kurulumu"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("Bildirimler")
        title.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(title)
        
        # Bildirim listesi
        self.notification_list = QTextEdit()
        self.notification_list.setMaximumHeight(200)
        self.notification_list.setReadOnly(True)
        layout.addWidget(self.notification_list)
        
        # Temizle butonu
        self.clear_btn = QPushButton("Temizle")
        self.clear_btn.clicked.connect(self.clear_notifications)
        layout.addWidget(self.clear_btn)
        
        self.setLayout(layout)
    
    def add_notification(self, notification):
        """Bildirim ekle"""
        timestamp = notification.timestamp.strftime("%H:%M:%S")
        message = f"[{timestamp}] {notification.title}: {notification.message}"
        
        # Renk kodlaması
        if notification.priority.value >= 3:  # HIGH, CRITICAL
            color = "red"
        elif notification.priority.value == 2:  # MEDIUM
            color = "orange"
        else:  # LOW, INFO
            color = "black"
        
        html_message = f'<span style="color: {color};">{message}</span><br>'
        self.notification_list.insertHtml(html_message)
        
        # En alta scroll
        scrollbar = self.notification_list.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def clear_notifications(self):
        """Bildirimleri temizle"""
        self.notification_list.clear()

class CycleControlWidget(QWidget):
    """Cycle kontrol widget'ı"""
    
    # Sinyaller
    cycle_start_requested = pyqtSignal()
    cycle_stop_requested = pyqtSignal()
    cycle_time_changed = pyqtSignal(int)
    manual_cycle_requested = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        
    def setup_ui(self):
        """UI kurulumu"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("Cycle Kontrolü")
        title.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(title)
        
        # Cycle süresi
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Cycle Süresi:"))
        
        self.cycle_time_spin = QSpinBox()
        self.cycle_time_spin.setRange(1, 3600)
        self.cycle_time_spin.setValue(5)
        self.cycle_time_spin.setSuffix(" saniye")
        self.cycle_time_spin.valueChanged.connect(
            lambda value: self.cycle_time_changed.emit(value)
        )
        time_layout.addWidget(self.cycle_time_spin)
        
        layout.addLayout(time_layout)
        
        # Kontrol butonları
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("Başlat")
        self.start_btn.clicked.connect(self.cycle_start_requested.emit)
        self.start_btn.setStyleSheet("background-color: green; color: white;")
        button_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("Durdur")
        self.stop_btn.clicked.connect(self.cycle_stop_requested.emit)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("background-color: red; color: white;")
        button_layout.addWidget(self.stop_btn)
        
        layout.addLayout(button_layout)
        
        # Manuel cycle
        self.manual_btn = QPushButton("Manuel Cycle")
        self.manual_btn.clicked.connect(self.manual_cycle_requested.emit)
        layout.addWidget(self.manual_btn)
        
        # Durum
        self.status_label = QLabel("Durduruldu")
        self.status_label.setStyleSheet("color: red; font-weight: bold;")
        layout.addWidget(self.status_label)
        
        # İstatistikler
        self.stats_label = QLabel("İstatistik: -")
        self.stats_label.setStyleSheet("font-size: 8pt; color: gray;")
        layout.addWidget(self.stats_label)
        
        self.setLayout(layout)
    
    def update_cycle_status(self, status: str, stats: Dict[str, Any] = None):
        """Cycle durumunu güncelle"""
        self.status_label.setText(status.title())
        
        if status == "running":
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
        else:
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
        
        if stats:
            total = stats.get('total_cycles', 0)
            success_rate = stats.get('success_rate', 0)
            self.stats_label.setText(f"Toplam: {total}, Başarı: {success_rate:.1f}%")

class MainWindow(QMainWindow):
    """Ana pencere"""
    
    def __init__(self, app_controller):
        super().__init__()
        self.app_controller = app_controller
        self.camera_displays: Dict[int, CameraDisplayWidget] = {}
        self.camera_controls: Dict[int, CameraControlWidget] = {}
        
        # Timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_displays)
        self.update_timer.start(100)  # 10 FPS
        
        self.setup_ui()
        self.setup_connections()
        
        # Pencere ayarları
        self.setWindowTitle("Endüstriyel AI Kamera Sistemi")
        self.setMinimumSize(1200, 800)
        self.showMaximized()
    
    def setup_ui(self):
        """UI kurulumu"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Ana layout
        main_layout = QHBoxLayout(central_widget)
        
        # Sol panel - kamera görüntüleri
        left_panel = self.create_camera_panel()
        main_layout.addWidget(left_panel, 3)
        
        # Sağ panel - kontroller
        right_panel = self.create_control_panel()
        main_layout.addWidget(right_panel, 1)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Sistem başlatıldı")
    
    def create_camera_panel(self) -> QWidget:
        """Kamera paneli oluştur"""
        panel = QWidget()
        layout = QGridLayout(panel)
        
        # 4 kamera için 2x2 grid
        for i in range(4):
            camera_id = i + 1
            row = i // 2
            col = i % 2
            
            # Kamera container
            camera_container = QWidget()
            camera_layout = QVBoxLayout(camera_container)
            
            # Kamera display
            camera_display = CameraDisplayWidget(camera_id)
            self.camera_displays[camera_id] = camera_display
            camera_layout.addWidget(camera_display)
            
            # Kamera kontrol
            camera_control = CameraControlWidget(camera_id)
            self.camera_controls[camera_id] = camera_control
            camera_layout.addWidget(camera_control)
            
            layout.addWidget(camera_container, row, col)
        
        return panel
    
    def create_control_panel(self) -> QWidget:
        """Kontrol paneli oluştur"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Cycle kontrolü
        self.cycle_control = CycleControlWidget()
        layout.addWidget(self.cycle_control)
        
        # Bildirimler
        self.notification_widget = NotificationWidget()
        layout.addWidget(self.notification_widget)
        
        # AI Ayarları
        ai_group = QGroupBox("AI Ayarları")
        ai_layout = QVBoxLayout(ai_group)
        
        # Task türü seçimi
        task_layout = QHBoxLayout()
        task_layout.addWidget(QLabel("Görev:"))
        
        self.task_combo = QComboBox()
        self.task_combo.addItems(["detection", "classification", "anomaly"])
        task_layout.addWidget(self.task_combo)
        
        ai_layout.addLayout(task_layout)
        
        # Confidence threshold
        conf_layout = QHBoxLayout()
        conf_layout.addWidget(QLabel("Güven Eşiği:"))
        
        self.confidence_slider = QSlider(Qt.Horizontal)
        self.confidence_slider.setRange(10, 95)
        self.confidence_slider.setValue(50)
        conf_layout.addWidget(self.confidence_slider)
        
        self.confidence_label = QLabel("0.50")
        conf_layout.addWidget(self.confidence_label)
        
        ai_layout.addLayout(conf_layout)
        
        layout.addWidget(ai_group)
        
        # Spacer
        layout.addStretch()
        
        return panel
    
    def setup_connections(self):
        """Sinyal bağlantıları kurulumu"""
        # Kamera kontrol sinyalleri
        for camera_id, control in self.camera_controls.items():
            control.camera_connect_requested.connect(
                lambda cid=camera_id: self.app_controller.connect_camera(cid)
            )
            control.camera_disconnect_requested.connect(
                lambda cid=camera_id: self.app_controller.disconnect_camera(cid)
            )
            control.stream_start_requested.connect(
                lambda cid=camera_id: self.app_controller.start_camera_stream(cid)
            )
            control.stream_stop_requested.connect(
                lambda cid=camera_id: self.app_controller.stop_camera_stream(cid)
            )
            control.roi_selection_requested.connect(
                lambda cid=camera_id: self.start_roi_selection(cid)
            )
            control.screenshot_requested.connect(
                lambda cid=camera_id: self.app_controller.capture_screenshot(cid)
            )
        
        # ROI seçim sinyalleri
        for camera_id, display in self.camera_displays.items():
            display.roi_selected.connect(
                lambda roi, cid=camera_id: self.app_controller.set_camera_roi(cid, roi)
            )
        
        # Cycle kontrol sinyalleri
        self.cycle_control.cycle_start_requested.connect(
            self.app_controller.start_cycle
        )
        self.cycle_control.cycle_stop_requested.connect(
            self.app_controller.stop_cycle
        )
        self.cycle_control.cycle_time_changed.connect(
            self.app_controller.set_cycle_time
        )
        self.cycle_control.manual_cycle_requested.connect(
            self.app_controller.execute_manual_cycle
        )
        
        # AI ayar sinyalleri
        self.confidence_slider.valueChanged.connect(
            lambda value: self.confidence_label.setText(f"{value/100:.2f}")
        )
    
    def start_roi_selection(self, camera_id: int):
        """ROI seçimini başlat"""
        if camera_id in self.camera_displays:
            self.camera_displays[camera_id].start_roi_selection()
            self.status_bar.showMessage(f"Kamera {camera_id} için ROI seçin...")
    
    def update_displays(self):
        """Görüntüleri güncelle"""
        try:
            # Kamera durumlarını güncelle
            camera_info = self.app_controller.get_camera_info()
            
            for camera_id in range(1, 5):
                if camera_id in camera_info:
                    info = camera_info[camera_id]
                    
                    # Kamera kontrollerini güncelle
                    if camera_id in self.camera_controls:
                        self.camera_controls[camera_id].update_status(
                            info.get('is_connected', False),
                            info.get('is_streaming', False)
                        )
                    
                    # Frame güncelle
                    if camera_id in self.camera_displays:
                        frame = self.app_controller.get_camera_frame(camera_id)
                        self.camera_displays[camera_id].set_frame(frame)
                        
                        # ROI güncelle
                        roi = self.app_controller.get_camera_roi(camera_id)
                        if roi:
                            self.camera_displays[camera_id].set_roi(roi)
                            if camera_id in self.camera_controls:
                                self.camera_controls[camera_id].update_roi_info(roi)
            
            # Cycle durumunu güncelle
            cycle_status = self.app_controller.get_cycle_status()
            if cycle_status:
                self.cycle_control.update_cycle_status(
                    cycle_status.get('status', 'stopped'),
                    cycle_status.get('stats', {})
                )
            
        except Exception as e:
            print(f"Display güncelleme hatası: {e}")
    
    def add_notification(self, notification):
        """Bildirim ekle"""
        self.notification_widget.add_notification(notification)
    
    def closeEvent(self, event):
        """Pencere kapatma eventi"""
        reply = QMessageBox.question(
            self, 'Çıkış', 'Uygulamayı kapatmak istediğinizden emin misiniz?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.app_controller.shutdown()
            event.accept()
        else:
            event.ignore()