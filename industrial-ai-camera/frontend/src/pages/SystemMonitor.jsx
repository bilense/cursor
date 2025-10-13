import React from 'react'
import { Box, Typography } from '@mui/material'

function SystemMonitor() {
  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Sistem İzleme
      </Typography>
      <Typography variant="body1" color="text.secondary">
        Bu sayfada sistem kaynakları ve performans metrikleri görüntülenir.
      </Typography>
    </Box>
  )
}

export default SystemMonitor