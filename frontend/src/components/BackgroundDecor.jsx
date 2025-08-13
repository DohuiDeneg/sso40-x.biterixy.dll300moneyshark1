import React from 'react'

export default function BackgroundDecor() {
  return (
    <div className="bg-decor" aria-hidden>
      <SVGWave className="bg-wave layer1" speed={14} />
      <SVGWave className="bg-wave layer2" speed={18} />
      <SVGRings className="bg-rings" />
      <SVGPulse className="bg-pulse" />
      <SVGPulse className="bg-pulse small" />
      {/* Serve from frontend/public. Place files in frontend/public/ */}
      <Bouncer src="/references.png" size={72} speed={0.6} />
      <Orbiter src="/references2.png" size={64} angularSpeed={0.012} radius={160} />
      <SineFloater src="/references3.png" size={80} speedX={0.5} ampY={24} freqY={0.02} />
      <TextBouncer text="SLOTS.XAI" size="24pt" speed={0.45} />
    </div>
  )
}

function SVGWave({ className }) {
  return (
    <svg className={className} viewBox="0 0 600 200" preserveAspectRatio="none">
      <defs>
        <linearGradient id="g1" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="rgba(0,255,204,0.18)" />
          <stop offset="100%" stopColor="rgba(255,0,255,0.18)" />
        </linearGradient>
      </defs>
      <path d="M0,120 C120,80 180,160 300,120 C420,80 480,160 600,120 L600,200 L0,200 Z" fill="url(#g1)" />
    </svg>
  )
}

function SVGRings({ className }) {
  return (
    <svg className={className} viewBox="0 0 300 300">
      <circle cx="150" cy="150" r="90" fill="none" stroke="rgba(0,255,204,.2)" strokeWidth="2" />
      <circle cx="150" cy="150" r="60" fill="none" stroke="rgba(255,0,255,.2)" strokeWidth="2" />
      <circle cx="150" cy="150" r="30" fill="none" stroke="rgba(255,255,255,.08)" strokeWidth="2" />
    </svg>
  )
}

function SVGPulse({ className }) {
  return (
    <div className={className} />
  )
}

function Bouncer({ src, size = 64, speed = 0.6 }) {
  const ref = React.useRef(null)
  const pos = React.useRef({ x: 0, y: 0 })
  const vel = React.useRef({ x: speed, y: speed * 0.75 })
  React.useEffect(() => {
    const el = ref.current
    if (!el) return
    const parent = el.parentElement
    if (!parent) return
    // начальные координаты — случайные в пределах контейнера
    const init = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      pos.current.x = Math.random() * Math.max(0, pw - size)
      pos.current.y = Math.random() * Math.max(0, ph - size)
      el.style.transform = `translate(${pos.current.x}px, ${pos.current.y}px)`
    }
    init()

    let raf
    const step = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      pos.current.x += vel.current.x
      pos.current.y += vel.current.y
      if (pos.current.x <= 0 || pos.current.x + size >= pw) vel.current.x *= -1
      if (pos.current.y <= 0 || pos.current.y + size >= ph) vel.current.y *= -1
      el.style.transform = `translate(${pos.current.x}px, ${pos.current.y}px)`
      raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    const onResize = () => init()
    window.addEventListener('resize', onResize)
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', onResize) }
  }, [size, speed])
  return (
    <img
      ref={ref}
      src={src}
      alt="ref"
      onError={(e) => {
        const map = {
          '/references.png': '/svg_3d_images/references.png',
          '/references2.png': '/svg_3d_images/references.png',
          '/references3.png': '/svg_3d_images/references.png',
        }
        e.currentTarget.src = map[src] || '/svg_3d_images/references.png'
      }}
      style={{ position: 'absolute', left: 0, top: 0, width: size, height: size, opacity: 0.18, filter: 'blur(1px) saturate(1.05)', mixBlendMode: 'screen' }}
    />
  )
}

function Orbiter({ src, size = 64, angularSpeed = 0.01, radius = 140 }) {
  const ref = React.useRef(null)
  const t = React.useRef(Math.random() * Math.PI * 2)
  React.useEffect(() => {
    const el = ref.current
    if (!el) return
    const parent = el.parentElement
    if (!parent) return
    let raf
    const step = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      t.current += angularSpeed
      const cx = pw * 0.7
      const cy = ph * 0.35
      const x = cx + Math.cos(t.current) * radius
      const y = cy + Math.sin(t.current * 1.1) * (radius * 0.6)
      el.style.transform = `translate(${x}px, ${y}px)`
      raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [angularSpeed, radius])
  return (
    <img
      ref={ref}
      src={src}
      alt="ref2"
      onError={(e) => { if (src !== '/svg_3d_images/references.png') e.currentTarget.src = '/svg_3d_images/references.png' }}
      style={{ position: 'absolute', left: 0, top: 0, width: size, height: size, opacity: 0.14, filter: 'blur(0.6px)', mixBlendMode: 'screen' }}
    />
  )
}

function SineFloater({ src, size = 80, speedX = 0.4, ampY = 20, freqY = 0.016 }) {
  const ref = React.useRef(null)
  const pos = React.useRef({ x: 0 })
  const dir = React.useRef(1)
  const t = React.useRef(Math.random() * 1000)
  React.useEffect(() => {
    const el = ref.current
    if (!el) return
    const parent = el.parentElement
    if (!parent) return
    // старт снизу слева
    pos.current.x = 20
    let raf
    const step = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      t.current += 1
      pos.current.x += speedX * dir.current
      if (pos.current.x <= 0 || pos.current.x + size >= pw) dir.current *= -1
      const y = ph * 0.75 + Math.sin(t.current * freqY) * ampY
      el.style.transform = `translate(${pos.current.x}px, ${y}px)`
      raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [speedX, ampY, freqY, size])
  return (
    <img
      ref={ref}
      src={src}
      alt="ref3"
      onError={(e) => { if (src !== '/svg_3d_images/references.png') e.currentTarget.src = '/svg_3d_images/references.png' }}
      style={{ position: 'absolute', left: 0, top: 0, width: size, height: size, opacity: 0.16, filter: 'blur(0.6px)', mixBlendMode: 'screen' }}
    />
  )
}

function TextBouncer({ text = 'SLOTS.XAI', size = 160, speed = 0.5 }) {
  const ref = React.useRef(null)
  const pos = React.useRef({ x: 0, y: 0 })
  const vel = React.useRef({ x: speed, y: speed * 0.7 })
  React.useEffect(() => {
    const el = ref.current
    if (!el) return
    const parent = el.parentElement
    if (!parent) return
    const init = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      const r = el.getBoundingClientRect()
      pos.current.x = Math.random() * Math.max(0, pw - r.width)
      pos.current.y = Math.random() * Math.max(0, ph - r.height)
      el.style.transform = `translate(${pos.current.x}px, ${pos.current.y}px)`
    }
    init()
    let raf
    const step = () => {
      const pw = parent.clientWidth || window.innerWidth
      const ph = parent.clientHeight || window.innerHeight
      const r = el.getBoundingClientRect()
      pos.current.x += vel.current.x
      pos.current.y += vel.current.y
      if (pos.current.x <= 0 || pos.current.x + r.width >= pw) vel.current.x *= -1
      if (pos.current.y <= 0 || pos.current.y + r.height >= ph) vel.current.y *= -1
      el.style.transform = `translate(${pos.current.x}px, ${pos.current.y}px)`
      raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    const onResize = () => init()
    window.addEventListener('resize', onResize)
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', onResize) }
  }, [size, speed])
  const computedFontSize = typeof size === 'number' ? `${size}px` : size
  return (
    <div
      ref={ref}
      style={{
        position: 'absolute', left: 0, top: 0, pointerEvents: 'none',
        fontFamily: 'Orbitron, Inter, system-ui', fontWeight: 800, textTransform: 'uppercase',
        fontSize: computedFontSize, letterSpacing: '0.06em', whiteSpace: 'nowrap',
        color: 'rgba(0,255,204,0.16)', textShadow: '0 0 22px rgba(0,255,204,0.25)',
        WebkitTextStroke: '1px rgba(0,0,0,0.45)', mixBlendMode: 'screen',
      }}
    >{text}</div>
  )
}

