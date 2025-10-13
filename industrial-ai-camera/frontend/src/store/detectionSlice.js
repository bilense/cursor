import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../services/api'

export const detectInCamera = createAsyncThunk(
  'detection/detectInCamera',
  async ({ cameraId, detectionTypes, confidence }) => {
    const response = await api.post(`/api/detection/detect/camera/${cameraId}`, {
      detection_types: detectionTypes,
      confidence,
    })
    return response.data
  }
)

export const fetchDetectionClasses = createAsyncThunk(
  'detection/fetchClasses',
  async () => {
    const response = await api.get('/api/detection/classes')
    return response.data
  }
)

export const fetchModelInfo = createAsyncThunk(
  'detection/fetchModelInfo',
  async () => {
    const response = await api.get('/api/detection/models')
    return response.data
  }
)

const detectionSlice = createSlice({
  name: 'detection',
  initialState: {
    results: {},
    classes: {
      object_detection: [],
      classification: [],
    },
    models: {},
    activeDetections: {},
    confidence: 0.5,
    iouThreshold: 0.45,
    loading: false,
    error: null,
  },
  reducers: {
    setConfidence: (state, action) => {
      state.confidence = action.payload
    },
    setIouThreshold: (state, action) => {
      state.iouThreshold = action.payload
    },
    clearResults: (state) => {
      state.results = {}
    },
    updateActiveDetection: (state, action) => {
      const { cameraId, detections } = action.payload
      state.activeDetections[cameraId] = detections
    },
  },
  extraReducers: (builder) => {
    builder
      // Detect in camera
      .addCase(detectInCamera.pending, (state) => {
        state.loading = true
      })
      .addCase(detectInCamera.fulfilled, (state, action) => {
        state.loading = false
        const { camera_id } = action.payload
        state.results[camera_id] = action.payload
      })
      .addCase(detectInCamera.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message
      })
      // Fetch classes
      .addCase(fetchDetectionClasses.fulfilled, (state, action) => {
        state.classes = action.payload
      })
      // Fetch model info
      .addCase(fetchModelInfo.fulfilled, (state, action) => {
        state.models = action.payload.models
      })
  },
})

export const {
  setConfidence,
  setIouThreshold,
  clearResults,
  updateActiveDetection,
} = detectionSlice.actions

export default detectionSlice.reducer