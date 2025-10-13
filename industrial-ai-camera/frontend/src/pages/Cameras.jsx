import React, { useState } from 'react'
import {
  Box,
  Grid,
  Button,
  Typography,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Card,
} from '@mui/material'
import { Add as AddIcon } from '@mui/icons-material'
import { useSelector, useDispatch } from 'react-redux'
import { addCamera, removeCamera, fetchCameras } from '../store/cameraSlice'
import { useSnackbar } from 'notistack'
import CameraPreview from '../components/CameraPreview'

function Cameras() {
  const dispatch = useDispatch()
  const { enqueueSnackbar } = useSnackbar()
  const cameras = useSelector(state => state.cameras.list)
  const maxCameras = useSelector(state => state.cameras.maxCameras)
  
  const [open, setOpen] = useState(false)
  const [formData, setFormData] = useState({
    camera_id: '',
    name: '',
    rtsp_url: '',
    fps: 30,
    resolution: '1920x1080',
    cycle_time: 10,
  })
  
  const handleOpen = () => setOpen(true)
  const handleClose = () => {
    setOpen(false)
    setFormData({
      camera_id: '',
      name: '',
      rtsp_url: '',
      fps: 30,
      resolution: '1920x1080',
      cycle_time: 10,
    })
  }
  
  const handleInputChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    })
  }
  
  const handleSubmit = async () => {
    try {
      await dispatch(addCamera(formData)).unwrap()
      enqueueSnackbar('Kamera başarıyla eklendi', { variant: 'success' })
      handleClose()
      dispatch(fetchCameras())
    } catch (error) {
      enqueueSnackbar('Kamera eklenirken hata oluştu', { variant: 'error' })
    }
  }
  
  const handleRemoveCamera = async (cameraId) => {
    try {
      await dispatch(removeCamera(cameraId)).unwrap()
      enqueueSnackbar('Kamera kaldırıldı', { variant: 'success' })
    } catch (error) {
      enqueueSnackbar('Kamera kaldırılamadı', { variant: 'error' })
    }
  }
  
  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">
          Kameralar ({cameras.length}/{maxCameras})
        </Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={handleOpen}
          disabled={cameras.length >= maxCameras}
        >
          Kamera Ekle
        </Button>
      </Box>
      
      <Grid container spacing={3}>
        {cameras.map(camera => (
          <Grid item xs={12} sm={6} md={4} lg={3} key={camera.id}>
            <Card sx={{ height: '100%' }}>
              <CameraPreview camera={camera} height={250} />
              <Box sx={{ p: 2 }}>
                <Typography variant="subtitle1" gutterBottom>
                  {camera.name}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  ID: {camera.id}
                </Typography>
                <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
                  <Button
                    size="small"
                    variant="outlined"
                    color="primary"
                    fullWidth
                  >
                    Ayarlar
                  </Button>
                  <Button
                    size="small"
                    variant="outlined"
                    color="error"
                    onClick={() => handleRemoveCamera(camera.id)}
                    fullWidth
                  >
                    Kaldır
                  </Button>
                </Box>
              </Box>
            </Card>
          </Grid>
        ))}
        
        {cameras.length === 0 && (
          <Grid item xs={12}>
            <Box sx={{ textAlign: 'center', py: 8 }}>
              <Typography variant="h6" color="text.secondary" gutterBottom>
                Henüz kamera eklenmemiş
              </Typography>
              <Typography variant="body2" color="text.secondary" gutterBottom>
                Başlamak için yukarıdaki "Kamera Ekle" butonuna tıklayın
              </Typography>
            </Box>
          </Grid>
        )}
      </Grid>
      
      {/* Add Camera Dialog */}
      <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
        <DialogTitle>Yeni Kamera Ekle</DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 2 }}>
            <TextField
              name="camera_id"
              label="Kamera ID"
              value={formData.camera_id}
              onChange={handleInputChange}
              fullWidth
              required
              helperText="Benzersiz bir ID girin"
            />
            <TextField
              name="name"
              label="Kamera Adı"
              value={formData.name}
              onChange={handleInputChange}
              fullWidth
              required
            />
            <TextField
              name="rtsp_url"
              label="RTSP URL"
              value={formData.rtsp_url}
              onChange={handleInputChange}
              fullWidth
              required
              helperText="Örnek: rtsp://username:password@192.168.1.100:554/stream"
            />
            <Grid container spacing={2}>
              <Grid item xs={6}>
                <TextField
                  name="fps"
                  label="FPS"
                  type="number"
                  value={formData.fps}
                  onChange={handleInputChange}
                  fullWidth
                  inputProps={{ min: 1, max: 60 }}
                />
              </Grid>
              <Grid item xs={6}>
                <FormControl fullWidth>
                  <InputLabel>Çözünürlük</InputLabel>
                  <Select
                    name="resolution"
                    value={formData.resolution}
                    onChange={handleInputChange}
                    label="Çözünürlük"
                  >
                    <MenuItem value="640x480">640x480</MenuItem>
                    <MenuItem value="1280x720">1280x720 (HD)</MenuItem>
                    <MenuItem value="1920x1080">1920x1080 (Full HD)</MenuItem>
                    <MenuItem value="2560x1440">2560x1440 (2K)</MenuItem>
                    <MenuItem value="3840x2160">3840x2160 (4K)</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
            </Grid>
            <TextField
              name="cycle_time"
              label="Cycle Time (saniye)"
              type="number"
              value={formData.cycle_time}
              onChange={handleInputChange}
              fullWidth
              inputProps={{ min: 1, max: 3600 }}
              helperText="Otomatik görüntü alma aralığı"
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleClose}>İptal</Button>
          <Button 
            onClick={handleSubmit} 
            variant="contained"
            disabled={!formData.camera_id || !formData.name || !formData.rtsp_url}
          >
            Ekle
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}

export default Cameras