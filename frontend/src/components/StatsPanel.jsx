import React from 'react'

export default function StatsPanel({ stats, t }) {
  return (
    <section className="panel">
      <h3 className="panel-title">{t.stats}</h3>
      <div className="stats-grid">
        <KPI label={t.total} value={stats?.total_analyses ?? 0} />
        <KPI label={t.ok} value={stats?.successful_predictions ?? 0} />
        <KPI label={t.avg} value={`${stats?.average_time_sec ?? 0}s`} />
      </div>
      <div className="panel-subtitle small">
        <div>CLS: {stats?.model?.classifier_weights || '—'}</div>
        <div>DET: {stats?.model?.detector_weights || '—'}</div>
      </div>
      <h4 className="panel-subtitle">{t.rating}</h4>
      <ul className="rating-list">
        {(stats?.user_ratings ?? []).map((r, idx) => (
          <li key={idx} className="rating-item">
            <span className="user">{r.user}</span>
            <span className="score">{r.score}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

const KPI = ({ label, value }) => (
  <div className="kpi">
    <div className="kpi-value">{value}</div>
    <div className="kpi-label">{label}</div>
  </div>
)

