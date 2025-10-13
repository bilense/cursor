import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../services/api'

export const fetchNotificationRules = createAsyncThunk(
  'notifications/fetchRules',
  async () => {
    const response = await api.get('/api/notifications/rules')
    return response.data
  }
)

export const createNotificationRule = createAsyncThunk(
  'notifications/createRule',
  async (ruleData) => {
    const response = await api.post('/api/notifications/rules', ruleData)
    return response.data
  }
)

export const updateNotificationRule = createAsyncThunk(
  'notifications/updateRule',
  async ({ ruleId, updates }) => {
    const response = await api.patch(`/api/notifications/rules/${ruleId}`, updates)
    return { ruleId, ...response.data }
  }
)

export const deleteNotificationRule = createAsyncThunk(
  'notifications/deleteRule',
  async (ruleId) => {
    const response = await api.delete(`/api/notifications/rules/${ruleId}`)
    return { ruleId, ...response.data }
  }
)

export const fetchNotificationHistory = createAsyncThunk(
  'notifications/fetchHistory',
  async ({ cameraId, limit } = {}) => {
    const params = new URLSearchParams()
    if (cameraId) params.append('camera_id', cameraId)
    if (limit) params.append('limit', limit)
    
    const response = await api.get(`/api/notifications/history?${params}`)
    return response.data
  }
)

const notificationSlice = createSlice({
  name: 'notifications',
  initialState: {
    rules: [],
    history: [],
    liveNotifications: [],
    channels: [],
    priorities: [],
    loading: false,
    error: null,
  },
  reducers: {
    addLiveNotification: (state, action) => {
      state.liveNotifications.unshift(action.payload)
      // Keep only last 50 live notifications
      if (state.liveNotifications.length > 50) {
        state.liveNotifications = state.liveNotifications.slice(0, 50)
      }
    },
    clearLiveNotifications: (state) => {
      state.liveNotifications = []
    },
    markAsRead: (state, action) => {
      const notification = state.liveNotifications.find(n => n.id === action.payload)
      if (notification) {
        notification.read = true
      }
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch rules
      .addCase(fetchNotificationRules.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchNotificationRules.fulfilled, (state, action) => {
        state.loading = false
        state.rules = action.payload.rules
      })
      .addCase(fetchNotificationRules.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message
      })
      // Create rule
      .addCase(createNotificationRule.fulfilled, (state) => {
        // Refresh rules after creating
      })
      // Update rule
      .addCase(updateNotificationRule.fulfilled, (state, action) => {
        const rule = state.rules.find(r => r.id === action.payload.ruleId)
        if (rule) {
          Object.assign(rule, action.payload.updates)
        }
      })
      // Delete rule
      .addCase(deleteNotificationRule.fulfilled, (state, action) => {
        state.rules = state.rules.filter(r => r.id !== action.payload.ruleId)
      })
      // Fetch history
      .addCase(fetchNotificationHistory.fulfilled, (state, action) => {
        state.history = action.payload.notifications
      })
  },
})

export const {
  addLiveNotification,
  clearLiveNotifications,
  markAsRead,
} = notificationSlice.actions

export default notificationSlice.reducer