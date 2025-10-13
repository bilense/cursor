import { configureStore } from '@reduxjs/toolkit'
import cameraReducer from './cameraSlice'
import detectionReducer from './detectionSlice'
import notificationReducer from './notificationSlice'
import systemReducer from './systemSlice'

export const store = configureStore({
  reducer: {
    cameras: cameraReducer,
    detection: detectionReducer,
    notifications: notificationReducer,
    system: systemReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['cameras/updateFrame'],
        ignoredPaths: ['cameras.frames'],
      },
    }),
})

export default store