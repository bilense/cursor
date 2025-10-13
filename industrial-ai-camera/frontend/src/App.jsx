import React, { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Box } from '@mui/material'
import { useDispatch } from 'react-redux'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Cameras from './pages/Cameras'
import Detection from './pages/Detection'
import Notifications from './pages/Notifications'
import Settings from './pages/Settings'
import SystemMonitor from './pages/SystemMonitor'
import { initializeWebSocket } from './services/websocket'
import { fetchCameras } from './store/cameraSlice'
import { fetchSystemInfo } from './store/systemSlice'

function App() {
  const dispatch = useDispatch()

  useEffect(() => {
    // WebSocket bağlantısını başlat
    initializeWebSocket()
    
    // İlk verileri yükle
    dispatch(fetchCameras())
    dispatch(fetchSystemInfo())
    
    // Periyodik güncelleme
    const interval = setInterval(() => {
      dispatch(fetchCameras())
      dispatch(fetchSystemInfo())
    }, 5000)
    
    return () => clearInterval(interval)
  }, [dispatch])

  return (
    <Box sx={{ display: 'flex', height: '100vh' }}>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/cameras" element={<Cameras />} />
          <Route path="/detection" element={<Detection />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/system" element={<SystemMonitor />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </Layout>
    </Box>
  )
}

export default App