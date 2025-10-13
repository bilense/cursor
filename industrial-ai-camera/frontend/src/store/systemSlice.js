import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../services/api'

export const fetchSystemInfo = createAsyncThunk(
  'system/fetchInfo',
  async () => {
    const response = await api.get('/api/system/info')
    return response.data
  }
)

export const fetchSystemStatus = createAsyncThunk(
  'system/fetchStatus',
  async () => {
    const response = await api.get('/api/system/status')
    return response.data
  }
)

export const fetchStorageInfo = createAsyncThunk(
  'system/fetchStorage',
  async () => {
    const response = await api.get('/api/system/storage')
    return response.data
  }
)

export const runGarbageCollection = createAsyncThunk(
  'system/runGC',
  async () => {
    const response = await api.post('/api/system/gc')
    return response.data
  }
)

export const restartService = createAsyncThunk(
  'system/restartService',
  async (serviceName) => {
    const response = await api.post('/api/system/restart', { service_name: serviceName })
    return response.data
  }
)

const systemSlice = createSlice({
  name: 'system',
  initialState: {
    info: {
      platform: {},
      gpu: {},
      opencv_version: '',
      torch_version: '',
      cuda_version: '',
    },
    status: {
      cpu: {},
      memory: {},
      disk: {},
      network: {},
      process: {},
    },
    storage: {
      used_gb: 0,
      file_count: 0,
      max_storage_gb: 100,
      disk: {},
    },
    statusHistory: [],
    loading: false,
    error: null,
  },
  reducers: {
    addStatusToHistory: (state, action) => {
      state.statusHistory.push(action.payload)
      // Keep only last 100 entries
      if (state.statusHistory.length > 100) {
        state.statusHistory = state.statusHistory.slice(-100)
      }
    },
    clearStatusHistory: (state) => {
      state.statusHistory = []
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch system info
      .addCase(fetchSystemInfo.fulfilled, (state, action) => {
        state.info = action.payload
      })
      // Fetch system status
      .addCase(fetchSystemStatus.fulfilled, (state, action) => {
        state.status = action.payload
        // Add to history for charts
        state.statusHistory.push({
          timestamp: action.payload.timestamp,
          cpu: action.payload.cpu.average_percent,
          memory: action.payload.memory.percent,
          gpu: action.payload.gpu?.gpu_load || 0,
        })
        if (state.statusHistory.length > 100) {
          state.statusHistory = state.statusHistory.slice(-100)
        }
      })
      // Fetch storage info
      .addCase(fetchStorageInfo.fulfilled, (state, action) => {
        state.storage = action.payload
      })
      // Garbage collection
      .addCase(runGarbageCollection.fulfilled, (state, action) => {
        // Update memory status after GC
        if (action.payload.memory_freed_mb > 0) {
          state.status.process.memory_mb = action.payload.memory_after_mb
        }
      })
  },
})

export const { addStatusToHistory, clearStatusHistory } = systemSlice.actions
export default systemSlice.reducer