import React from 'react'

export default function Header({ lang, setLang, neuralMode, setNeuralMode, bgSpeed, setBgSpeed, t }) {
  return (
    <header className="header">
      <div className="badge glow tilt">SLOTS<span className="dot">.</span>XAI</div>
      <div className="spacer" />
      <div className="toggle-group">
        <button
          className={`neon-btn wobble ${neuralMode ? 'active' : ''}`}
          onClick={() => setNeuralMode(!neuralMode)}
        >
          {neuralMode ? '⚡ ' : ''}{t.neuralMode}
        </button>
        <select
          className="select neon"
          value={bgSpeed}
          onChange={(e) => setBgSpeed(e.target.value)}
          title="Background speed"
        >
          <option value="slow">Slow BG</option>
          <option value="normal">Normal BG</option>
          <option value="fast">Fast BG</option>
        </select>
        <select
          className="select neon"
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          title={lang === 'ru' ? 'Русский' : 'English'}
        >
          <option value="ru">🇷🇺 RU</option>
          <option value="en">🇺🇸 EN</option>
        </select>
      </div>
    </header>
  )
}

