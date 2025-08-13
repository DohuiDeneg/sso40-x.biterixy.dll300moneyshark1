import React, { useEffect, useRef } from 'react'

export default function ResultModal({ visible, onClose, result, image, t }) {
  const canvasRef = useRef(null)
  const imgRef = useRef(null)
  const isSlot = !!result?.validation?.is_slot
  const spins = result?.bonus_buy_advice?.spins_until_buy || 0
  const tone = useModalTone(imgRef)
  const reasonCodes = result?.validation?.reason_codes || []
  const reasons = result?.validation?.reasons || []

  useEffect(() => {
    const open = () => onClose && onClose(false)
    const sub = () => setTimeout(() => {}, 0)
    const handler = () => {}
    const openListener = () => setTimeout(() => {}, 0)
  }, [])

  useEffect(() => {
    const onOpen = () => { /* external trigger */ }
    const open = () => {}
  }, [])

  useEffect(() => {
    const handler = () => {}
  }, [])

  useEffect(() => {
    if (!visible) return
    if (!result || !image) return
    const img = imgRef.current
    const canvas = canvasRef.current
    if (!img || !canvas) return
    const ctx = canvas.getContext('2d')
    img.onload = () => {
      const w = result?.processed_size?.width || img.width
      const h = result?.processed_size?.height || img.height
      canvas.width = w
      canvas.height = h
      ctx.clearRect(0,0,w,h)
      ctx.drawImage(img, 0, 0, w, h)
    }
    img.src = image
  }, [visible, result, image])

  if (!visible) return null
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose} aria-label={t.close}>✖</button>
        <div className="modal-canvas-wrap">
          <img ref={imgRef} alt="hidden" style={{ display: 'none' }} />
          <canvas ref={canvasRef} className="modal-canvas" />
          <div className={`modal-overlay ${isSlot ? 'good' : 'bad'} ${tone}`}>
            <div className="modal-title" style={{ textTransform: 'uppercase' }}>
              {(isSlot ? t.buyBonusIn.replace('{n}', spins) : t.notSlot)}
            </div>
            {isSlot ? (
              <div className="modal-kpis">
                <div className="modal-pill">🎰 {t.probability}: {(result?.bonus_buy_probability * 100).toFixed(0)}%</div>
                <div className="modal-pill">🎯 {t.accuracy}: {result?.metrics?.accuracy_percent}%</div>
                <div className="modal-pill">⚡ {t.speed}: {Number(result?.metrics?.analysis_speed_sec || 0).toFixed(3)}s</div>
              </div>
            ) : (
              <div className="modal-kpis">
                <div className="modal-pill">
                  {(reasonCodes.map((c) => t[`reason_${c}`]).filter(Boolean)[0]) || reasons[0] || ''}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function useModalTone(imgRef) {
  if (!imgRef?.current) return 'tone-dark'
  try {
    const img = imgRef.current
    const canvas = document.createElement('canvas')
    const w = Math.min(64, img.naturalWidth || 64)
    const h = Math.min(64, img.naturalHeight || 64)
    if (w === 0 || h === 0) return 'tone-dark'
    canvas.width = w; canvas.height = h
    const ctx = canvas.getContext('2d')
    ctx.drawImage(img, 0, 0, w, h)
    const data = ctx.getImageData(0, 0, w, h).data
    let sum = 0
    for (let i = 0; i < data.length; i += 4) {
      sum += 0.2126 * data[i] + 0.7152 * data[i+1] + 0.0722 * data[i+2]
    }
    const avg = sum / (data.length / 4)
    return avg > 140 ? 'tone-light' : 'tone-dark'
  } catch (_) {
    return 'tone-dark'
  }
}

