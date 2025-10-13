import React from 'react'
import {
  Box,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Typography,
  Chip,
  Avatar,
} from '@mui/material'
import {
  Psychology as PsychologyIcon,
  Warning as WarningIcon,
  Category as CategoryIcon,
} from '@mui/icons-material'
import { useSelector } from 'react-redux'

function RecentDetections() {
  const detectionResults = useSelector(state => state.detection.results)
  
  // Flatten and sort all detections by timestamp
  const allDetections = Object.entries(detectionResults)
    .flatMap(([cameraId, result]) => 
      result.detections?.map(det => ({
        ...det,
        cameraId,
        timestamp: result.timestamp,
      })) || []
    )
    .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
    .slice(0, 10)
  
  const getDetectionIcon = (type) => {
    switch (type) {
      case 'object':
        return <PsychologyIcon />
      case 'anomaly':
        return <WarningIcon />
      case 'classification':
        return <CategoryIcon />
      default:
        return <PsychologyIcon />
    }
  }
  
  const getDetectionColor = (type) => {
    switch (type) {
      case 'object':
        return 'primary'
      case 'anomaly':
        return 'error'
      case 'classification':
        return 'info'
      default:
        return 'default'
    }
  }
  
  if (allDetections.length === 0) {
    return (
      <Box sx={{ py: 4, textAlign: 'center' }}>
        <Typography variant="body2" color="text.secondary">
          Henüz tespit yok
        </Typography>
      </Box>
    )
  }
  
  return (
    <List>
      {allDetections.map((detection, index) => (
        <ListItem key={index} sx={{ px: 0 }}>
          <ListItemIcon>
            <Avatar sx={{ bgcolor: `${getDetectionColor(detection.type)}.main`, width: 32, height: 32 }}>
              {getDetectionIcon(detection.type)}
            </Avatar>
          </ListItemIcon>
          <ListItemText
            primary={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Typography variant="body2">
                  {detection.class_name || detection.type}
                </Typography>
                <Chip
                  label={`${(detection.confidence * 100).toFixed(0)}%`}
                  size="small"
                  color={getDetectionColor(detection.type)}
                />
              </Box>
            }
            secondary={
              <Typography variant="caption" color="text.secondary">
                Kamera: {detection.cameraId} • {new Date(detection.timestamp).toLocaleTimeString('tr-TR')}
              </Typography>
            }
          />
        </ListItem>
      ))}
    </List>
  )
}

export default RecentDetections