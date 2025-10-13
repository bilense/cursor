import React from 'react'
import { Box, Typography } from '@mui/material'

function Settings() {
  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Ayarlar
      </Typography>
      <Typography variant="body1" color="text.secondary">
        Bu sayfada sistem ayarları ve konfigürasyonlar yönetilir.
      </Typography>
    </Box>
  )
}

export default Settings