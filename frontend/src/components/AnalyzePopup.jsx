import React from 'react'

export default function AnalyzePopup({ visible, t }) {
  if (!visible) return null
  const steps = [t.applyingAI, t.analyzingLayers, t.refining]
  return (
    <div className="analyze-popup">
      <div className="ap-card">
        <div className="ap-title">{t.analyzing}</div>
        <div className="ap-scene">
          <div className="ap-chip">🧠</div>
          <div className="ap-link" />
          <div className="ap-chip">🖼️</div>
        </div>
        <div className="ap-progress"><div className="ap-bar" /></div>
        <div className="ap-steps">
          {steps.map((s, i) => (
            <div className="ap-step" key={i} style={{ animationDelay: `${i * 0.6}s` }}>{s}</div>
          ))}
        </div>
      </div>
    </div>
  )
}

