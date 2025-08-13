import React from 'react'

export default function WelcomeModal({ visible, onClose }) {
  if (!visible) return null
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-canvas-wrap" style={{ position: 'relative', paddingTop: 12 }}>
          {/* Иллюстрация без фона */}
          <div className="welcome-art-wrap">
            <svg className="welcome-art" viewBox="0 0 600 260" xmlns="http://www.w3.org/2000/svg">
              <defs>
                <linearGradient id="g-cyan" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#00ffcc" stopOpacity="1"/>
                  <stop offset="100%" stopColor="#8af2ff" stopOpacity="1"/>
                </linearGradient>
                <linearGradient id="g-mag" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#ff00ff" stopOpacity="1"/>
                  <stop offset="100%" stopColor="#ff9dff" stopOpacity="1"/>
                </linearGradient>
                <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                  <feGaussianBlur stdDeviation="6" result="coloredBlur"/>
                  <feMerge>
                    <feMergeNode in="coloredBlur"/>
                    <feMergeNode in="SourceGraphic"/>
                  </feMerge>
                </filter>
              </defs>
              <g filter="url(#glow)">
                <path d="M20,200 C120,140 160,220 260,180 C360,140 420,220 580,180" stroke="url(#g-cyan)" strokeWidth="6" fill="none" strokeLinecap="round"/>
                <circle cx="120" cy="90" r="26" fill="url(#g-mag)"/>
                <circle cx="220" cy="120" r="18" fill="url(#g-cyan)"/>
                <circle cx="520" cy="80" r="22" fill="url(#g-mag)"/>
                <text x="50%" y="58%" dominantBaseline="middle" textAnchor="middle" fontFamily="Orbitron, Inter, system-ui" fontSize="54" fontWeight="800" fill="#e6f3ff">SLOTS.XAI</text>
              </g>
            </svg>
          </div>
          {/* Текст под арт */}
          <div className="welcome-text-block">
            SLOTS.XAI — это ИИ, который анализирует ваши скриншоты слотов, распознаёт интерфейс и подсказывает лучший
            момент для покупки бонуса. Быстро. Красиво. Точно.
          </div>
          <div className="welcome-controls">
            <button className="welcome-btn" onClick={onClose}>Продолжить</button>
          </div>
        </div>
      </div>
    </div>
  )
}

