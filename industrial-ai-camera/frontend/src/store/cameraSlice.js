import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../services/api'

// Async thunks
export const fetchCameras = createAsyncThunk(
  'cameras/fetchCameras',
  async () => {
    const response = await api.get('/api/cameras/')
    return response.data
  }
)

export const addCamera = createAsyncThunk(
  'cameras/addCamera',
  async (cameraData) => {
    const response = await api.post('/api/cameras/add', cameraData)
    return response.data
  }
)

export const removeCamera = createAsyncThunk(
  'cameras/removeCamera',
  async (cameraId) => {
    const response = await api.delete(`/api/cameras/${cameraId}`)
    return { cameraId, ...response.data }
  }
)

export const controlCamera = createAsyncThunk(
  'cameras/controlCamera',
  async ({ cameraId, action }) => {
    const response = await api.post(`/api/cameras/${cameraId}/control`, { action })
    return { cameraId, action, ...response.data }
  }
)

export const updateCameraConfig = createAsyncThunk(
  'cameras/updateConfig',
  async ({ cameraId, config }) => {
    const response = await api.post(`/api/cameras/${cameraId}/config`, config)
    return { cameraId, config, ...response.data }
  }
)

const cameraSlice = createSlice({
  name: 'cameras',
  initialState: {
    list: [],
    maxCameras: 4,
    frames: {},
    loading: false,
    error: null,
  },
  reducers: {
    updateFrame: (state, action) => {
      const { cameraId, frame } = action.payload
      state.frames[cameraId] = frame
    },
    clearFrames: (state) => {
      state.frames = {}
    },
    setError: (state, action) => {
      state.error = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch cameras
      .addCase(fetchCameras.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchCameras.fulfilled, (state, action) => {
        state.loading = false
        state.list = action.payload.cameras
        state.maxCameras = action.payload.max_cameras
      })
      .addCase(fetchCameras.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message
      })
      // Add camera
      .addCase(addCamera.fulfilled, (state) => {
        // Refresh cameras list after adding
      })
      .addCase(addCamera.rejected, (state, action) => {
        state.error = action.error.message
      })
      // Remove camera
      .addCase(removeCamera.fulfilled, (state, action) => {
        state.list = state.list.filter(cam => cam.id !== action.payload.cameraId)
        delete state.frames[action.payload.cameraId]
      })
      // Control camera
      .addCase(controlCamera.fulfilled, (state, action) => {
        const camera = state.list.find(cam => cam.id === action.payload.cameraId)
        if (camera) {
          if (action.payload.action === 'pause') {
            camera.status = 'paused'
          } else if (action.payload.action === 'resume') {
            camera.status = 'connected'
          }
        }
      })
      // Update config
      .addCase(updateCameraConfig.fulfilled, (state, action) => {
        const camera = state.list.find(cam => cam.id === action.payload.cameraId)
        if (camera) {
          Object.assign(camera, action.payload.config)
        }
      })
  },
})

export const { updateFrame, clearFrames, setError, clearError } = cameraSlice.actions
export default cameraSlice.reducer