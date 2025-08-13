import React, { useEffect } from 'react'

export default function Toaster({ message, type = 'info', onClose }) {
  useEffect(() => {
    if (!message) return
    const id = setTimeout(() => onClose?.(), 3500)
    return () => clearTimeout(id)
  }, [message])
  if (!message) return null
  return (
    <div className={`toast ${type}`} onClick={onClose}>
      <div className="toast-glow" />
      <div className="toast-content">{message}</div>
    </div>
  )
}

