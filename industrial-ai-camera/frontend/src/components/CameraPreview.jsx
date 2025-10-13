import React, { useEffect, useRef, useState } from 'react'
import {
  Box,
  Card,
  CardContent,
  Typography,
  IconButton,
  Chip,
  CircularProgress,
} from '@mui/material'
import {
  PlayArrow as PlayIcon,
  Pause as PauseIcon,
  Refresh as RefreshIcon,
  Settings as SettingsIcon,
  Circle as CircleIcon,
} from '@mui/icons-material'
import { useDispatch } from 'react-redux'
import { controlCamera } from '../store/cameraSlice'

function CameraPreview({ camera, showControls = true, height = 200 }) {
  const dispatch = useDispatch()
  const imgRef = useRef(null)
  const [loading, setLoading] = useState(true)
  const [streamUrl, setStreamUrl] = useState('')
  
  useEffect(() => {
    // Set stream URL
    if (camera && camera.status === 'connected') {
      setStreamUrl(`http://localhost:8000/api/cameras/${camera.id}/stream`)
      setLoading(false)
    }
  }, [camera])
  
  const handlePlayPause = () => {
    const action = camera.status === 'paused' ? 'resume' : 'pause'
    dispatch(controlCamera({ cameraId: camera.id, action }))
  }
  
  const handleRestart = () => {
    dispatch(controlCamera({ cameraId: camera.id, action: 'restart' }))
  }
  
  const getStatusColor = () => {
    switch (camera.status) {
      case 'connected':
        return 'success'
      case 'connecting':
        return 'warning'
      case 'error':
        return 'error'
      case 'paused':
        return 'default'
      default:
        return 'default'
    }
  }
  
  const getStatusIcon = () => {
    switch (camera.status) {
      case 'connected':
        return <CircleIcon sx={{ fontSize: 10 }} />
      case 'connecting':
        return <CircularProgress size={10} />
      case 'error':
        return <CircleIcon sx={{ fontSize: 10 }} />
      case 'paused':
        return <CircleIcon sx={{ fontSize: 10 }} />
      default:
        return <CircleIcon sx={{ fontSize: 10 }} />
    }
  }
  
  return (
    <Card sx={{ height: '100%' }}>
      <Box sx={{ position: 'relative', height, backgroundColor: '#000', overflow: 'hidden' }}>
        {camera.status === 'connected' && streamUrl ? (
          <img
            ref={imgRef}
            src={streamUrl}
            alt={camera.name}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
            }}
            onLoad={() => setLoading(false)}
            onError={() => setLoading(false)}
          />
        ) : (
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: '100%',
              backgroundColor: 'rgba(255, 255, 255, 0.05)',
            }}
          >
            {loading ? (
              <CircularProgress />
            ) : (
              <Typography variant="body2" color="text.secondary">
                {camera.status === 'error' ? 'Bağlantı hatası' : 'Kamera kapalı'}
              </Typography>
            )}
          </Box>
        )}
        
        {/* Overlay Info */}
        <Box
          sx={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            p: 1,
            background: 'linear-gradient(to bottom, rgba(0,0,0,0.7) 0%, transparent 100%)',
          }}
        >
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="subtitle2" sx={{ color: 'white' }}>
              {camera.name}
            </Typography>
            <Chip
              icon={getStatusIcon()}
              label={camera.status}
              size="small"
              color={getStatusColor()}
              sx={{ height: 20 }}
            />
          </Box>
        </Box>
        
        {/* Controls */}
        {showControls && (
          <Box
            sx={{
              position: 'absolute',
              bottom: 0,
              left: 0,
              right: 0,
              p: 1,
              background: 'linear-gradient(to top, rgba(0,0,0,0.7) 0%, transparent 100%)',
              display: 'flex',
              justifyContent: 'center',
              gap: 1,
            }}
          >
            <IconButton
              size="small"
              onClick={handlePlayPause}
              disabled={camera.status !== 'connected' && camera.status !== 'paused'}
              sx={{ color: 'white' }}
            >
              {camera.status === 'paused' ? <PlayIcon /> : <PauseIcon />}
            </IconButton>
            <IconButton
              size="small"
              onClick={handleRestart}
              disabled={camera.status === 'connecting'}
              sx={{ color: 'white' }}
            >
              <RefreshIcon />
            </IconButton>
            <IconButton
              size="small"
              sx={{ color: 'white' }}
            >
              <SettingsIcon />
            </IconButton>
          </Box>
        )}
      </Box>
      
      <CardContent sx={{ py: 1 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="caption" color="text.secondary">
            {camera.resolution} • {camera.fps} FPS
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Cycle: {camera.cycle_time}s
          </Typography>
        </Box>
      </CardContent>
    </Card>
  )
}

export default CameraPreview