import { store } from '../store'
import { addLiveNotification } from '../store/notificationSlice'
import { updateFrame } from '../store/cameraSlice'
import { updateActiveDetection } from '../store/detectionSlice'

let ws = null
let reconnectInterval = null
let reconnectAttempts = 0
const MAX_RECONNECT_ATTEMPTS = 10
const RECONNECT_DELAY = 3000

export const initializeWebSocket = () => {
  const wsUrl = `ws://localhost:8000/api/notifications/ws`
  
  try {
    ws = new WebSocket(wsUrl)
    
    ws.onopen = () => {
      console.log('WebSocket connected')
      reconnectAttempts = 0
      
      // Clear any existing reconnect interval
      if (reconnectInterval) {
        clearInterval(reconnectInterval)
        reconnectInterval = null
      }
      
      // Send ping every 30 seconds to keep connection alive
      setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send('ping')
        }
      }, 30000)
    }
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        
        if (data === 'pong') {
          return // Ping response
        }
        
        // Handle different message types
        switch (data.type) {
          case 'notification':
            handleNotification(data.data)
            break
            
          case 'frame':
            handleFrame(data)
            break
            
          case 'detection':
            handleDetection(data)
            break
            
          default:
            console.log('Unknown message type:', data.type)
        }
      } catch (error) {
        console.error('Error processing WebSocket message:', error)
      }
    }
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
    
    ws.onclose = () => {
      console.log('WebSocket disconnected')
      ws = null
      
      // Attempt to reconnect
      if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
        reconnectAttempts++
        console.log(`Attempting to reconnect (${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})...`)
        
        setTimeout(() => {
          initializeWebSocket()
        }, RECONNECT_DELAY)
      } else {
        console.error('Max reconnection attempts reached')
      }
    }
  } catch (error) {
    console.error('Failed to initialize WebSocket:', error)
  }
}

const handleNotification = (notification) => {
  // Add notification to store
  store.dispatch(addLiveNotification({
    ...notification,
    read: false,
    receivedAt: new Date().toISOString(),
  }))
  
  // Show browser notification if permitted
  if (Notification.permission === 'granted') {
    new Notification(notification.title, {
      body: notification.message,
      icon: '/camera-icon.png',
      tag: notification.id,
    })
  }
}

const handleFrame = (data) => {
  // Update camera frame in store
  store.dispatch(updateFrame({
    cameraId: data.camera_id,
    frame: data.frame,
    timestamp: data.timestamp,
  }))
}

const handleDetection = (data) => {
  // Update detection results in store
  store.dispatch(updateActiveDetection({
    cameraId: data.camera_id,
    detections: data.detections,
  }))
}

export const sendWebSocketMessage = (message) => {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(message))
  } else {
    console.error('WebSocket is not connected')
  }
}

export const closeWebSocket = () => {
  if (ws) {
    ws.close()
    ws = null
  }
  
  if (reconnectInterval) {
    clearInterval(reconnectInterval)
    reconnectInterval = null
  }
}

export const getWebSocketStatus = () => {
  if (!ws) return 'disconnected'
  
  switch (ws.readyState) {
    case WebSocket.CONNECTING:
      return 'connecting'
    case WebSocket.OPEN:
      return 'connected'
    case WebSocket.CLOSING:
      return 'closing'
    case WebSocket.CLOSED:
      return 'disconnected'
    default:
      return 'unknown'
  }
}

// Request browser notification permission
export const requestNotificationPermission = async () => {
  if ('Notification' in window && Notification.permission === 'default') {
    const permission = await Notification.requestPermission()
    return permission === 'granted'
  }
  return Notification.permission === 'granted'
}