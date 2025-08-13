import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import BackgroundDecor from './components/BackgroundDecor'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BackgroundDecor />
    <App />
  </React.StrictMode>
)

