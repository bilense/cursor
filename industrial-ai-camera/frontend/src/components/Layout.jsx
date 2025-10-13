import React, { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import {
  Box,
  Drawer,
  AppBar,
  Toolbar,
  List,
  Typography,
  Divider,
  IconButton,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Badge,
  Avatar,
  Chip,
} from '@mui/material'
import {
  Menu as MenuIcon,
  Dashboard as DashboardIcon,
  Videocam as VideocamIcon,
  Psychology as PsychologyIcon,
  Notifications as NotificationsIcon,
  Settings as SettingsIcon,
  Monitor as MonitorIcon,
  ChevronLeft as ChevronLeftIcon,
  Circle as CircleIcon,
} from '@mui/icons-material'
import { useSelector } from 'react-redux'

const drawerWidth = 240

const menuItems = [
  { text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard' },
  { text: 'Kameralar', icon: <VideocamIcon />, path: '/cameras' },
  { text: 'AI Tespit', icon: <PsychologyIcon />, path: '/detection' },
  { text: 'Bildirimler', icon: <NotificationsIcon />, path: '/notifications' },
  { text: 'Sistem İzleme', icon: <MonitorIcon />, path: '/system' },
  { text: 'Ayarlar', icon: <SettingsIcon />, path: '/settings' },
]

function Layout({ children }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(true)
  
  const notifications = useSelector(state => state.notifications.liveNotifications)
  const unreadCount = notifications.filter(n => !n.read).length
  
  const cameras = useSelector(state => state.cameras.list)
  const connectedCameras = cameras.filter(c => c.status === 'connected').length
  
  const systemStatus = useSelector(state => state.system.status)
  
  const handleDrawerToggle = () => {
    setOpen(!open)
  }
  
  const handleNavigation = (path) => {
    navigate(path)
  }
  
  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar
        position="fixed"
        sx={{
          width: `calc(100% - ${open ? drawerWidth : 60}px)`,
          ml: `${open ? drawerWidth : 60}px`,
          transition: 'all 0.3s',
          backgroundColor: 'background.paper',
          borderBottom: '1px solid rgba(255, 255, 255, 0.12)',
        }}
        elevation={0}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="open drawer"
            onClick={handleDrawerToggle}
            edge="start"
            sx={{ mr: 2 }}
          >
            {open ? <ChevronLeftIcon /> : <MenuIcon />}
          </IconButton>
          
          <Typography variant="h6" noWrap component="div" sx={{ flexGrow: 1 }}>
            Endüstriyel AI Kamera Sistemi
          </Typography>
          
          <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
            {/* Camera Status */}
            <Chip
              icon={<VideocamIcon />}
              label={`${connectedCameras}/${cameras.length} Kamera`}
              color={connectedCameras > 0 ? 'success' : 'default'}
              size="small"
            />
            
            {/* CPU Usage */}
            {systemStatus.cpu && (
              <Chip
                label={`CPU: ${Math.round(systemStatus.cpu.average_percent || 0)}%`}
                color={
                  systemStatus.cpu.average_percent > 80 ? 'error' :
                  systemStatus.cpu.average_percent > 60 ? 'warning' : 'success'
                }
                size="small"
              />
            )}
            
            {/* GPU Status */}
            {systemStatus.gpu?.gpu_load && (
              <Chip
                label={`GPU: ${Math.round(systemStatus.gpu.gpu_load)}%`}
                color={
                  systemStatus.gpu.gpu_load > 80 ? 'error' :
                  systemStatus.gpu.gpu_load > 60 ? 'warning' : 'success'
                }
                size="small"
              />
            )}
            
            {/* Notifications */}
            <IconButton color="inherit" onClick={() => handleNavigation('/notifications')}>
              <Badge badgeContent={unreadCount} color="error">
                <NotificationsIcon />
              </Badge>
            </IconButton>
            
            {/* User Avatar */}
            <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main' }}>
              A
            </Avatar>
          </Box>
        </Toolbar>
      </AppBar>
      
      <Drawer
        sx={{
          width: open ? drawerWidth : 60,
          flexShrink: 0,
          transition: 'all 0.3s',
          '& .MuiDrawer-paper': {
            width: open ? drawerWidth : 60,
            boxSizing: 'border-box',
            transition: 'all 0.3s',
            overflowX: 'hidden',
          },
        }}
        variant="permanent"
        anchor="left"
      >
        <Toolbar>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <CircleIcon sx={{ color: 'success.main' }} />
            {open && (
              <Typography variant="h6" noWrap>
                AI Camera
              </Typography>
            )}
          </Box>
        </Toolbar>
        <Divider />
        
        <List>
          {menuItems.map((item) => (
            <ListItem key={item.text} disablePadding sx={{ display: 'block' }}>
              <ListItemButton
                sx={{
                  minHeight: 48,
                  justifyContent: open ? 'initial' : 'center',
                  px: 2.5,
                  backgroundColor: location.pathname === item.path ? 'action.selected' : 'transparent',
                  '&:hover': {
                    backgroundColor: 'action.hover',
                  },
                }}
                onClick={() => handleNavigation(item.path)}
              >
                <ListItemIcon
                  sx={{
                    minWidth: 0,
                    mr: open ? 3 : 'auto',
                    justifyContent: 'center',
                    color: location.pathname === item.path ? 'primary.main' : 'text.secondary',
                  }}
                >
                  {item.text === 'Bildirimler' && unreadCount > 0 ? (
                    <Badge badgeContent={unreadCount} color="error">
                      {item.icon}
                    </Badge>
                  ) : (
                    item.icon
                  )}
                </ListItemIcon>
                {open && (
                  <ListItemText
                    primary={item.text}
                    sx={{
                      opacity: open ? 1 : 0,
                      color: location.pathname === item.path ? 'primary.main' : 'text.primary',
                    }}
                  />
                )}
              </ListItemButton>
            </ListItem>
          ))}
        </List>
        
        <Box sx={{ flexGrow: 1 }} />
        
        {open && (
          <Box sx={{ p: 2 }}>
            <Typography variant="caption" color="text.secondary">
              Version 1.0.0
            </Typography>
          </Box>
        )}
      </Drawer>
      
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          bgcolor: 'background.default',
          p: 3,
          width: `calc(100% - ${open ? drawerWidth : 60}px)`,
          minHeight: '100vh',
          mt: 8,
        }}
      >
        {children}
      </Box>
    </Box>
  )
}

export default Layout