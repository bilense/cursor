// API Base URL
const API_BASE = '/api';

// Global state
let cameras = [];
let selectedCameraId = null;
let updateInterval = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadSystemStatus();
    loadCameras();
    startAutoUpdate();
});

// ============== API Calls ==============

async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        }
    };

    if (data) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(`${API_BASE}${endpoint}`, options);
    if (!response.ok) {
        throw new Error(`API Error: ${response.statusText}`);
    }

    return response.json();
}

// ============== System Status ==============

async function loadSystemStatus() {
    try {
        const status = await apiCall('/system/status');
        
        document.getElementById('systemStatusText').textContent = 
            status.cuda_available ? '✅ Aktif (GPU)' : '⚠️ Aktif (CPU)';
        
        document.getElementById('gpuName').textContent = 
            status.gpu_name || 'CPU Mode';
        
        if (!status.cuda_available) {
            document.getElementById('systemStatusText').style.color = '#f59e0b';
        }
    } catch (error) {
        console.error('Sistem durumu yüklenemedi:', error);
        document.getElementById('systemStatusText').textContent = '❌ Bağlantı Hatası';
    }
}

// ============== Camera Management ==============

async function loadCameras() {
    try {
        cameras = await apiCall('/cameras');
        renderCameraList();
        renderCameraGrid();
        
        if (cameras.length > 0 && !selectedCameraId) {
            selectCamera(cameras[0].id);
        }
    } catch (error) {
        console.error('Kameralar yüklenemedi:', error);
    }
}

function renderCameraList() {
    const container = document.getElementById('cameraList');
    
    if (cameras.length === 0) {
        container.innerHTML = '<p class="text-muted">Henüz kamera yok</p>';
        return;
    }

    container.innerHTML = cameras.map(camera => `
        <div class="camera-item ${camera.id === selectedCameraId ? 'active' : ''}" 
             onclick="selectCamera(${camera.id})">
            <div class="camera-item-header">
                <span class="camera-item-title">📹 ${camera.name}</span>
                <span class="camera-status-badge connected">
                    🟢 Aktif
                </span>
            </div>
            <div class="camera-item-info">
                <div>Görev: ${getTaskLabel(camera.ai_task)}</div>
                <div>Cycle: ${camera.cycle_time}s</div>
            </div>
            <div class="camera-item-actions">
                <button class="btn btn-small btn-secondary" onclick="event.stopPropagation(); editCamera(${camera.id})">
                    ✏️ Düzenle
                </button>
                <button class="btn btn-small btn-danger" onclick="event.stopPropagation(); deleteCamera(${camera.id})">
                    🗑️ Sil
                </button>
            </div>
        </div>
    `).join('');
}

function renderCameraGrid() {
    const container = document.getElementById('cameraGrid');
    
    if (cameras.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>📹 Kamera eklemek için yukarıdaki "Kamera Ekle" butonuna tıklayın</p>
            </div>
        `;
        return;
    }

    container.innerHTML = cameras.map(camera => `
        <div class="camera-view" id="camera-view-${camera.id}">
            <div class="camera-view-header">
                <span class="camera-view-title">${camera.name} (Kamera ${camera.id})</span>
                <div class="camera-view-controls">
                    <button class="btn btn-small ${camera.live_view_active ? 'btn-danger' : 'btn-success'}" 
                            onclick="toggleLiveView(${camera.id})">
                        ${camera.live_view_active ? '⏸️ Durdur' : '▶️ Başlat'}
                    </button>
                    <button class="btn btn-small btn-secondary" onclick="captureSnapshot(${camera.id})">
                        📷 Snapshot
                    </button>
                    ${camera.ai_task === 'anomaly_detection' ? `
                        <button class="btn btn-small btn-primary" onclick="setBaseline(${camera.id})">
                            🎯 Baseline
                        </button>
                    ` : ''}
                </div>
            </div>
            <div class="camera-view-stream" id="stream-${camera.id}">
                ${camera.live_view_active ? `
                    <img src="${API_BASE}/cameras/${camera.id}/stream" alt="Camera ${camera.id}">
                ` : `
                    <div class="camera-view-placeholder">
                        <p>Canlı görüntü kapalı</p>
                        <p style="font-size: 0.9rem; margin-top: 0.5rem;">Başlatmak için ▶️ butonuna tıklayın</p>
                    </div>
                `}
            </div>
            <div class="camera-view-footer">
                <div><strong>Görev:</strong> ${getTaskLabel(camera.ai_task)}</div>
                <div><strong>Cycle Time:</strong> ${camera.cycle_time} saniye</div>
                ${camera.roi ? `<div><strong>ROI:</strong> ${camera.roi.x}, ${camera.roi.y}, ${camera.roi.width}x${camera.roi.height}</div>` : ''}
            </div>
        </div>
    `).join('');
}

function selectCamera(cameraId) {
    selectedCameraId = cameraId;
    renderCameraList();
    loadCameraDetails(cameraId);
}

async function loadCameraDetails(cameraId) {
    try {
        const result = await apiCall(`/cameras/${cameraId}/latest_result`);
        const alerts = await apiCall(`/cameras/${cameraId}/alerts?limit=10`);
        
        renderLatestDetection(result);
        renderAlerts(alerts);
    } catch (error) {
        console.error('Kamera detayları yüklenemedi:', error);
    }
}

function renderLatestDetection(result) {
    const container = document.getElementById('latestDetection');
    
    if (!result) {
        container.innerHTML = '<p class="text-muted">Henüz tespit yok</p>';
        return;
    }

    container.innerHTML = `
        <div class="detection-item">
            <div><strong>Kamera:</strong> ${result.camera_id}</div>
            <div><strong>Zaman:</strong> ${formatTimestamp(result.timestamp)}</div>
            <div><strong>Görev:</strong> ${getTaskLabel(result.task_type)}</div>
            <div><strong>Tespit Sayısı:</strong> ${result.detections.length}</div>
            ${result.alert_triggered ? `
                <div style="color: var(--danger-color); font-weight: 600; margin-top: 0.5rem;">
                    🔔 ${result.alert_message}
                </div>
            ` : ''}
        </div>
        ${result.detections.length > 0 ? `
            <div style="margin-top: 1rem;">
                <strong>Tespitler:</strong>
                ${result.detections.map(det => `
                    <div class="detection-item">
                        ${det.class ? `<div>Sınıf: ${det.class}</div>` : ''}
                        ${det.type ? `<div>Tip: ${det.type}</div>` : ''}
                        <div>Güven: ${(det.confidence * 100).toFixed(1)}%</div>
                    </div>
                `).join('')}
            </div>
        ` : ''}
    `;
}

function renderAlerts(alerts) {
    const container = document.getElementById('alertsContainer');
    
    if (alerts.length === 0) {
        container.innerHTML = '<p class="text-muted">Henüz alert yok</p>';
        return;
    }

    container.innerHTML = alerts.reverse().map(alert => `
        <div class="alert-item ${alert.alert_triggered ? 'danger' : ''}">
            <div><strong>Kamera ${alert.camera_id}</strong></div>
            <div>${alert.alert_message || 'Tespit'}</div>
            <div>${alert.detections.length} tespit</div>
            <div class="alert-time">${formatTimestamp(alert.timestamp)}</div>
        </div>
    `).join('');
}

// ============== Camera Controls ==============

async function toggleLiveView(cameraId) {
    try {
        const camera = cameras.find(c => c.id === cameraId);
        const action = camera.live_view_active ? 'stop' : 'start';
        
        await apiCall(`/cameras/${cameraId}/live_view/${action}`, 'POST');
        await loadCameras();
    } catch (error) {
        console.error('Live view toggle hatası:', error);
        alert('Live view değiştirilemedi: ' + error.message);
    }
}

async function captureSnapshot(cameraId) {
    try {
        const response = await fetch(`${API_BASE}/cameras/${cameraId}/snapshot`);
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `camera_${cameraId}_snapshot_${Date.now()}.jpg`;
        a.click();
        
        URL.revokeObjectURL(url);
    } catch (error) {
        console.error('Snapshot hatası:', error);
        alert('Snapshot alınamadı: ' + error.message);
    }
}

async function setBaseline(cameraId) {
    try {
        await apiCall(`/cameras/${cameraId}/baseline`, 'POST');
        alert('Baseline başarıyla ayarlandı');
    } catch (error) {
        console.error('Baseline hatası:', error);
        alert('Baseline ayarlanamadı: ' + error.message);
    }
}

// ============== Modal ==============

function showAddCameraModal() {
    document.getElementById('modalTitle').textContent = 'Kamera Ekle';
    document.getElementById('cameraForm').reset();
    document.getElementById('cameraId').disabled = false;
    document.getElementById('cameraModal').classList.add('show');
}

function editCamera(cameraId) {
    const camera = cameras.find(c => c.id === cameraId);
    if (!camera) return;

    document.getElementById('modalTitle').textContent = 'Kamera Düzenle';
    document.getElementById('cameraId').value = camera.id;
    document.getElementById('cameraId').disabled = true;
    document.getElementById('cameraName').value = camera.name;
    document.getElementById('rtspUrl').value = camera.rtsp_url;
    document.getElementById('aiTask').value = camera.ai_task;
    document.getElementById('cycleTime').value = camera.cycle_time;
    document.getElementById('targetClasses').value = camera.target_classes ? camera.target_classes.join(', ') : '';
    document.getElementById('cameraEnabled').checked = camera.enabled;
    document.getElementById('alertEnabled').checked = camera.alert_enabled;

    if (camera.roi) {
        document.getElementById('roiX').value = camera.roi.x;
        document.getElementById('roiY').value = camera.roi.y;
        document.getElementById('roiWidth').value = camera.roi.width;
        document.getElementById('roiHeight').value = camera.roi.height;
    }

    document.getElementById('cameraModal').classList.add('show');
}

function closeModal() {
    document.getElementById('cameraModal').classList.remove('show');
}

async function saveCameraConfig(event) {
    event.preventDefault();

    const cameraId = parseInt(document.getElementById('cameraId').value);
    const targetClassesStr = document.getElementById('targetClasses').value.trim();
    
    const config = {
        id: cameraId,
        name: document.getElementById('cameraName').value,
        rtsp_url: document.getElementById('rtspUrl').value,
        ai_task: document.getElementById('aiTask').value,
        cycle_time: parseInt(document.getElementById('cycleTime').value),
        target_classes: targetClassesStr ? targetClassesStr.split(',').map(s => s.trim()) : null,
        enabled: document.getElementById('cameraEnabled').checked,
        alert_enabled: document.getElementById('alertEnabled').checked,
        live_view_active: false,
        roi: null
    };

    // ROI
    const roiX = document.getElementById('roiX').value;
    const roiY = document.getElementById('roiY').value;
    const roiWidth = document.getElementById('roiWidth').value;
    const roiHeight = document.getElementById('roiHeight').value;

    if (roiX && roiY && roiWidth && roiHeight) {
        config.roi = {
            x: parseInt(roiX),
            y: parseInt(roiY),
            width: parseInt(roiWidth),
            height: parseInt(roiHeight)
        };
    }

    try {
        const isEdit = cameras.some(c => c.id === cameraId);
        
        if (isEdit) {
            await apiCall(`/cameras/${cameraId}`, 'PUT', config);
        } else {
            await apiCall('/cameras', 'POST', config);
        }

        closeModal();
        await loadCameras();
    } catch (error) {
        console.error('Kamera kaydedilemedi:', error);
        alert('Kamera kaydedilemedi: ' + error.message);
    }
}

async function deleteCamera(cameraId) {
    if (!confirm(`Kamera ${cameraId} silinecek. Emin misiniz?`)) {
        return;
    }

    try {
        await apiCall(`/cameras/${cameraId}`, 'DELETE');
        await loadCameras();
        
        if (selectedCameraId === cameraId) {
            selectedCameraId = null;
            document.getElementById('latestDetection').innerHTML = '<p class="text-muted">Henüz tespit yok</p>';
            document.getElementById('alertsContainer').innerHTML = '<p class="text-muted">Henüz alert yok</p>';
        }
    } catch (error) {
        console.error('Kamera silinemedi:', error);
        alert('Kamera silinemedi: ' + error.message);
    }
}

// ============== Auto Update ==============

function startAutoUpdate() {
    updateInterval = setInterval(() => {
        if (selectedCameraId !== null) {
            loadCameraDetails(selectedCameraId);
        }
    }, 2000); // Her 2 saniyede bir güncelle
}

// ============== Utilities ==============

function getTaskLabel(task) {
    const labels = {
        'object_detection': 'Nesne Tespiti',
        'anomaly_detection': 'Anomali Tespiti',
        'classification': 'Sınıflandırma'
    };
    return labels[task] || task;
}

function formatTimestamp(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleString('tr-TR');
}

// Close modal on outside click
window.onclick = function(event) {
    const modal = document.getElementById('cameraModal');
    if (event.target === modal) {
        closeModal();
    }
}
