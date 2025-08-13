import React, { useEffect, useMemo, useState } from 'react'
import Header from './components/Header'
import UploadZone from './components/UploadZone'
import StatsPanel from './components/StatsPanel'
import ResultViewer from './components/ResultViewer'
import './neon.css'
import Toaster from './components/Toaster'
import ResultModal from './components/ResultModal'
import AnalyzePopup from './components/AnalyzePopup'
import WelcomeModal from './components/WelcomeModal'

const API_BASE = import.meta?.env?.VITE_API_BASE || 'http://localhost:8000'

export default function App() {
  const [lang, setLang] = useState('ru')
  const t = useMemo(() => (lang === 'ru' ? ru : en), [lang])

  const [stats, setStats] = useState(null)
  const [result, setResult] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [busy, setBusy] = useState(false)
  const [neuralMode, setNeuralMode] = useState(true)
  const [bgSpeed, setBgSpeed] = useState('normal')
  const [toast, setToast] = useState({ message: '', type: 'info' })
  const [showModal, setShowModal] = useState(false)
  const [showWelcome, setShowWelcome] = useState(() => {
    try { return !window.localStorage.getItem('sxai_welcome_seen') } catch { return true }
  })

  const closeWelcome = () => {
    try { window.localStorage.setItem('sxai_welcome_seen', '1') } catch {}
    setShowWelcome(false)
  }

  const fetchStats = async () => {
    try {
      const r = await fetch(`${API_BASE}/stats`)
      const j = await r.json()
      setStats(j)
    } catch (e) {
      console.error(e)
    }
  }

  useEffect(() => {
    const openHandler = () => setShowModal(true)
    window.addEventListener('open-result-modal', openHandler)
    return () => window.removeEventListener('open-result-modal', openHandler)
  }, [])

  useEffect(() => {
    fetchStats()
    const id = setInterval(fetchStats, 5000)
    return () => clearInterval(id)
  }, [])

  const onUpload = async (file) => {
    setBusy(true)
    setResult(null)
    try {
      setPreviewUrl(URL.createObjectURL(file))
      const form = new FormData()
      form.append('file', file)
      const r = await fetch(`${API_BASE}/analyze`, { method: 'POST', body: form })
      if (!r.ok) {
        const errText = await r.text()
        throw new Error(errText || 'Request failed')
      }
      const j = await r.json()
      setResult(j)
      setShowModal(true)
      setToast({ message: 'Анализ завершён', type: 'success' })
      fetchStats()
    } catch (e) {
      console.error(e)
      setToast({ message: `${e?.message || 'Failed to analyze'}. ${t.checkApi}` , type: 'error' })
    } finally {
      // гарантированно показать анимацию анализа не менее 1500ms
      setTimeout(() => setBusy(false), 1500)
    }
  }

  return (
    <div className="app-root">
      <div className={`neon-bg speed-${bgSpeed}`} />
      <Header
        lang={lang}
        setLang={setLang}
        neuralMode={neuralMode}
        setNeuralMode={setNeuralMode}
        bgSpeed={bgSpeed}
        setBgSpeed={setBgSpeed}
        t={t}
      />
      <main className="container">
        <section className="hero">
          <div className="logo">SLOTS<span className="dot">.</span>XAI</div>
          <div className="metrics">
            <Metric label={`🎯 ${t.accuracy}`} value={`${stats?.model?.accuracy_percent ?? 95}%`} />
            <Metric label={`⚡ ${t.speed}`} value={`${stats?.model?.speed_sec ?? 0.2}s`} />
            <Metric label={`🏆 ${t.success}`} value={`${stats?.model?.success_rate_percent ?? 90}%`} />
          </div>
        </section>

        <UploadZone onUpload={onUpload} t={t} busy={busy} preview={previewUrl} />
        <div className="grid">
          <StatsPanel stats={stats} t={t} />
          <ResultViewer result={result} image={previewUrl} t={t} busy={busy} />
        </div>
      </main>
      <footer className="footer">© 2025 SLOTS.XAI</footer>
      <Toaster message={toast.message} type={toast.type} onClose={() => setToast({ message: '' })} />
      <ResultModal visible={showModal} onClose={() => setShowModal(false)} result={result} image={previewUrl} t={t} />
      <AnalyzePopup visible={busy} t={t} />
      <WelcomeModal visible={showWelcome} onClose={closeWelcome} />
    </div>
  )
}

const Metric = ({ label, value }) => (
  <div className="metric">
    <div className="metric-value">{value}</div>
    <div className="metric-label">{label}</div>
  </div>
)

const ru = {
  uploadTitle: 'Загрузите скриншот слота',
  uploadDesc: 'PNG/JPG, перетащите файл или нажмите для выбора',
  analyzing: 'Анализ... Нейросеть на максималках',
  accuracy: 'Точность',
  speed: 'Скорость анализа',
  success: 'Успешность',
  divine: 'Божественная точность',
  instant: 'Мгновенный анализ',
  bonus: 'BONUS BUY предсказания',
  stats: 'Статистика AI',
  total: 'Всего анализов',
  ok: 'Успешных',
  avg: 'Среднее время',
  rating: 'Рейтинг пользователей',
  result: 'Результат',
  probability: 'Вероятность бонуски',
  platform: 'Платформа',
  recommendation: 'Рекомендация',
  notSlotTips: 'Проверьте, что видно баланс/ставку/барабаны и логотип платформы',
  buyBonusIn: 'Бонус упадет через {n} спинов',
  notSlot: 'Слот не обнаружен',
  close: 'Закрыть',
  neuralMode: 'Нейронный режим',
  applyingAI: 'Применяем силу ИИ…',
  analyzingLayers: 'Анализируем слои…',
  refining: 'Уточняем результаты…',
  openResult: 'Открыть результат',
  checkApi: 'Проверьте PNG/JPG и доступность API',
  reason_classifier_inactive: 'Классификатор не активен',
  reason_classifier_threshold: 'ИИ не распознал слот (низкая уверенность)',
  reason_no_ui_text: 'Не найден текст интерфейса слота',
  reason_no_visual_cues: 'Не обнаружены барабаны/кнопка SPIN',
}

const en = {
  uploadTitle: 'Upload slot screenshot',
  uploadDesc: 'PNG/JPG, drag & drop or click to pick',
  analyzing: 'Analyzing... Neural mode engaged',
  accuracy: 'Accuracy',
  speed: 'Speed',
  success: 'Success',
  divine: 'Divine accuracy',
  instant: 'Instant analysis',
  bonus: 'BONUS BUY predictions',
  stats: 'AI Statistics',
  total: 'Total analyses',
  ok: 'Successful',
  avg: 'Average time',
  rating: 'User rating',
  result: 'Result',
  probability: 'Bonus probability',
  platform: 'Platform',
  recommendation: 'Recommendation',
  notSlotTips: 'Make sure balance/bet/reels and platform logo are visible',
  buyBonusIn: 'Buy bonus in {n} spins',
  notSlot: 'Slot not detected',
  close: 'Close',
  neuralMode: 'Neural mode',
  applyingAI: 'Applying AI power…',
  analyzingLayers: 'Analyzing layers…',
  refining: 'Refining results…',
  openResult: 'Open result',
  checkApi: 'Check PNG/JPG and API availability',
  reason_classifier_inactive: 'Classifier inactive',
  reason_classifier_threshold: 'AI did not recognize a slot (low confidence)',
  reason_no_ui_text: 'Slot UI text not found',
  reason_no_visual_cues: 'Reels/SPIN button not detected',
}

