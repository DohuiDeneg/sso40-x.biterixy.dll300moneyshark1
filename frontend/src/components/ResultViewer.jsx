import React, { useEffect, useMemo, useRef } from 'react'

export default function ResultViewer({ result, image, t, busy }) {
  const canvasRef = useRef(null)
  const imgRef = useRef(null)
  const isSlot = !!result?.validation?.is_slot
  const reasons = result?.validation?.reasons || []
  const reasonCodes = result?.validation?.reason_codes || []
  const vendor = result?.validation?.vendor || null
  const advice = result?.bonus_buy_advice?.message

  const overlayMessage = useMemo(() => {
    if (!result) return ''
    if (isSlot) {
      const n = result?.bonus_buy_advice?.spins_until_buy || 0
      const msg = t.buyBonusIn.replace('{n}', n)
      return msg
    }
    const localized = reasonCodes.map((c) => t[`reason_${c}`]).filter(Boolean)
    const whyList = localized.length ? localized : reasons
    const why = whyList.length ? `: ${whyList.join('; ')}` : ''
    return `${t.notSlot}${why}`
  }, [result, isSlot, advice, reasons, reasonCodes, t])

  useEffect(() => {
    if (!result || !imgRef.current || !canvasRef.current || !image) return
    const img = imgRef.current
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    img.onload = () => {
      const w = result?.processed_size?.width || img.width
      const h = result?.processed_size?.height || img.height
      canvas.width = w
      canvas.height = h
      ctx.clearRect(0,0,w,h)
      ctx.drawImage(img, 0, 0, w, h)
      if (isSlot) animateBoxes(ctx, result.boxes || [])
    }
    img.src = image
  }, [result, isSlot, image])

  return (
    <section className="panel panel-large">
      <div className="panel-subtitle" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>{t.result}</span>
        {!!result && <button className="neon-btn" onClick={() => window.dispatchEvent(new CustomEvent('open-result-modal'))}>🪄 {t.openResult}</button>}
      </div>
      {/* заголовок ниже заменён на панель подзаголовка с кнопкой */}
      {!result && <div className="muted">—</div>}
      {!!result && (
        <>
          <div className="canvas-wrap">
            <img ref={imgRef} alt="hidden" style={{ display: 'none' }} />
            <canvas ref={canvasRef} />
            <AnalysisOverlay
              isSlot={isSlot}
              title={overlayMessage}
              probability={(result?.bonus_buy_probability * 100).toFixed(0)}
              accuracy={`${result?.metrics?.accuracy_percent}%`}
              platform={vendor}
              tips={t.notSlotTips}
              t={t}
              imageRef={imgRef}
            />
            {busy && <ScanOverlay />}
          </div>
        </>
      )}
    </section>
  )
}

function animateBoxes(ctx, boxes) {
  let t = 0
  const draw = () => {
    t += 0.02
    boxes.forEach((b, idx) => {
      const pulse = 0.6 + 0.4 * Math.sin(t + idx)
      ctx.lineWidth = 2 + 2 * pulse
      ctx.strokeStyle = `rgba(0,255,204,${0.5 + 0.5 * pulse})`
      ctx.shadowColor = 'rgba(0,255,204,0.6)'
      ctx.shadowBlur = 8 + 12 * pulse
      ctx.beginPath()
      ctx.rect(b.x1, b.y1, b.x2 - b.x1, b.y2 - b.y1)
      ctx.stroke()
      ctx.shadowBlur = 0
    })
    requestAnimationFrame(draw)
  }
  draw()
}

function AnalysisOverlay({ isSlot, title, probability, accuracy, platform, tips, t, imageRef }) {
  const tone = useImageTone(imageRef)
  return (
    <div className={`overlay-center card ${isSlot ? 'good' : 'bad'} ${tone}`}>
      <div className="overlay-title marquee">
        <span>{title}</span>
      </div>
      <div className="overlay-kpis">
        {isSlot ? (
          <>
            <div className="kpi-pill"><span className="label">{t.probability}</span><span className="value">{probability}%</span></div>
            <div className="kpi-pill"><span className="label">{t.accuracy}</span><span className="value">{accuracy}</span></div>
            {platform && <div className="kpi-pill"><span className="label">{t.platform}</span><span className="value">{platform}</span></div>}
          </>
        ) : (
          <div className="muted small">{tips}</div>
        )}
      </div>
    </div>
  )
}

function ScanOverlay() {
  return (
    <div className="scan-overlay">
      <div className="scan-glow" />
      <div className="scan-line" />
      <div className="scan-dots" />
    </div>
  )
}

function useImageTone(imgRef) {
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

