import React, { useEffect } from 'react'
import {
  Grid,
  Card,
  CardContent,
  Typography,
  Box,
  Paper,
  LinearProgress,
  IconButton,
} from '@mui/material'
import {
  Videocam as VideocamIcon,
  Psychology as PsychologyIcon,
  Notifications as NotificationsIcon,
  Storage as StorageIcon,
  Memory as MemoryIcon,
  Speed as SpeedIcon,
  TrendingUp as TrendingUpIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material'
import { useSelector, useDispatch } from 'react-redux'
import { fetchSystemStatus } from '../store/systemSlice'
import CameraPreview from '../components/CameraPreview'
import SystemChart from '../components/SystemChart'
import RecentDetections from '../components/RecentDetections'

function StatCard({ title, value, icon, color, subtitle }) {
  return (
    <Card sx={{ height: '100%', position: 'relative', overflow: 'visible' }}>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <Box>
            <Typography color="text.secondary" gutterBottom variant="body2">
              {title}
            </Typography>
            <Typography variant="h4" component="div">
              {value}
            </Typography>
            {subtitle && (
              <Typography variant="caption" color="text.secondary">
                {subtitle}
              </Typography>
            )}
          </Box>
          <Box
            sx={{
              backgroundColor: `${color}.main`,
              borderRadius: 2,
              p: 1,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {icon}
          </Box>
        </Box>
      </CardContent>
    </Card>
  )
}

function Dashboard() {
  const dispatch = useDispatch()
  const cameras = useSelector(state => state.cameras.list)
  const systemStatus = useSelector(state => state.system.status)
  const systemInfo = useSelector(state => state.system.info)
  const notifications = useSelector(state => state.notifications.liveNotifications)
  const detectionResults = useSelector(state => state.detection.results)
  
  const connectedCameras = cameras.filter(c => c.status === 'connected').length
  const totalCameras = cameras.length
  const recentNotifications = notifications.slice(0, 5)
  const totalDetections = Object.values(detectionResults).reduce(
    (sum, result) => sum + (result.detections?.length || 0), 0
  )
  
  useEffect(() => {
    const interval = setInterval(() => {
      dispatch(fetchSystemStatus())
    }, 5000)
    
    return () => clearInterval(interval)
  }, [dispatch])
  
  const handleRefresh = () => {
    dispatch(fetchSystemStatus())
  }
  
  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" gutterBottom>
          Dashboard
        </Typography>
        <IconButton onClick={handleRefresh}>
          <RefreshIcon />
        </IconButton>
      </Box>
      
      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Aktif Kameralar"
            value={`${connectedCameras}/${totalCameras}`}
            icon={<VideocamIcon sx={{ color: 'white' }} />}
            color="primary"
            subtitle={totalCameras > 0 ? `${Math.round(connectedCameras/totalCameras * 100)}% çevrimiçi` : 'Kamera yok'}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Toplam Tespit"
            value={totalDetections}
            icon={<PsychologyIcon sx={{ color: 'white' }} />}
            color="success"
            subtitle="Son 24 saat"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Bildirimler"
            value={notifications.filter(n => !n.read).length}
            icon={<NotificationsIcon sx={{ color: 'white' }} />}
            color="warning"
            subtitle={`${notifications.length} toplam`}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="GPU Kullanımı"
            value={systemInfo.gpu?.available ? `${Math.round(systemStatus.gpu?.gpu_load || 0)}%` : 'N/A'}
            icon={<SpeedIcon sx={{ color: 'white' }} />}
            color="info"
            subtitle={systemInfo.gpu?.device_name || 'GPU bulunamadı'}
          />
        </Grid>
      </Grid>
      
      {/* System Resources */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Sistem Kaynakları
            </Typography>
            <SystemChart />
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Kaynak Kullanımı
            </Typography>
            <Box sx={{ mt: 2 }}>
              {/* CPU */}
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">CPU</Typography>
                  <Typography variant="body2">
                    {Math.round(systemStatus.cpu?.average_percent || 0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={systemStatus.cpu?.average_percent || 0}
                  color={
                    systemStatus.cpu?.average_percent > 80 ? 'error' :
                    systemStatus.cpu?.average_percent > 60 ? 'warning' : 'success'
                  }
                  sx={{ height: 8, borderRadius: 1 }}
                />
              </Box>
              
              {/* Memory */}
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">RAM</Typography>
                  <Typography variant="body2">
                    {Math.round(systemStatus.memory?.percent || 0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={systemStatus.memory?.percent || 0}
                  color={
                    systemStatus.memory?.percent > 80 ? 'error' :
                    systemStatus.memory?.percent > 60 ? 'warning' : 'success'
                  }
                  sx={{ height: 8, borderRadius: 1 }}
                />
                <Typography variant="caption" color="text.secondary">
                  {systemStatus.memory?.used_gb?.toFixed(1)} GB / {systemStatus.memory?.total_gb?.toFixed(1)} GB
                </Typography>
              </Box>
              
              {/* GPU */}
              {systemInfo.gpu?.available && (
                <Box sx={{ mb: 3 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2">GPU</Typography>
                    <Typography variant="body2">
                      {Math.round(systemStatus.gpu?.gpu_load || 0)}%
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={systemStatus.gpu?.gpu_load || 0}
                    color={
                      systemStatus.gpu?.gpu_load > 80 ? 'error' :
                      systemStatus.gpu?.gpu_load > 60 ? 'warning' : 'success'
                    }
                    sx={{ height: 8, borderRadius: 1 }}
                  />
                  <Typography variant="caption" color="text.secondary">
                    {systemInfo.gpu?.device_name}
                  </Typography>
                </Box>
              )}
              
              {/* Disk */}
              <Box>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Disk</Typography>
                  <Typography variant="body2">
                    {Math.round(systemStatus.disk?.percent || 0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={systemStatus.disk?.percent || 0}
                  color={
                    systemStatus.disk?.percent > 80 ? 'error' :
                    systemStatus.disk?.percent > 60 ? 'warning' : 'primary'
                  }
                  sx={{ height: 8, borderRadius: 1 }}
                />
                <Typography variant="caption" color="text.secondary">
                  {systemStatus.disk?.used_gb?.toFixed(1)} GB / {systemStatus.disk?.total_gb?.toFixed(1)} GB
                </Typography>
              </Box>
            </Box>
          </Paper>
        </Grid>
      </Grid>
      
      {/* Camera Previews */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Kamera Önizlemeleri
            </Typography>
            <Grid container spacing={2}>
              {cameras.slice(0, 4).map(camera => (
                <Grid item xs={12} sm={6} md={3} key={camera.id}>
                  <CameraPreview camera={camera} />
                </Grid>
              ))}
              {cameras.length === 0 && (
                <Grid item xs={12}>
                  <Typography variant="body2" color="text.secondary" align="center">
                    Henüz kamera eklenmemiş
                  </Typography>
                </Grid>
              )}
            </Grid>
          </Paper>
        </Grid>
      </Grid>
      
      {/* Recent Activity */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Son Tespitler
            </Typography>
            <RecentDetections />
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Son Bildirimler
            </Typography>
            {recentNotifications.length > 0 ? (
              <Box>
                {recentNotifications.map(notification => (
                  <Box
                    key={notification.id}
                    sx={{
                      p: 1.5,
                      mb: 1,
                      borderRadius: 1,
                      backgroundColor: 'background.default',
                      borderLeft: 3,
                      borderColor: 
                        notification.priority === 'critical' ? 'error.main' :
                        notification.priority === 'high' ? 'warning.main' :
                        notification.priority === 'medium' ? 'info.main' : 'success.main',
                    }}
                  >
                    <Typography variant="subtitle2">
                      {notification.title}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {notification.message}
                    </Typography>
                    <Typography variant="caption" display="block" color="text.secondary">
                      {new Date(notification.timestamp).toLocaleString('tr-TR')}
                    </Typography>
                  </Box>
                ))}
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary" align="center">
                Henüz bildirim yok
              </Typography>
            )}
          </Paper>
        </Grid>
      </Grid>
    </Box>
  )
}

export default Dashboard