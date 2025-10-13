import React from 'react'
import { Box, Typography } from '@mui/material'

function Notifications() {
  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Bildirimler
      </Typography>
      <Typography variant="body1" color="text.secondary">
        Bu sayfada bildirim kuralları yönetimi ve bildirim geçmişi görüntülenir.
      </Typography>
    </Box>
  )
}

export default Notifications