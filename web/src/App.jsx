import { useEffect, useState, useCallback } from 'react'
import {
  Activity,
  Bell,
  CloudRain,
  Cpu,
  History,
  Leaf,
  MessageSquare,
  Mic,
  Printer,
  ShieldCheck,
  Sliders,
  Sprout,
  Star,
  TrendingUp,
  Upload,
  UserCheck,
  Volume2,
  Wind,
} from 'lucide-react'
import DistrictMap from './components/DistrictMap'
import { LivePriceSparkline, ProfitComparisonChart } from './components/AnalyticsCharts'
import { TRANSLATIONS } from './i18n'

const API = import.meta.env.DEV ? '/api' : ''

const DEMO_ACCOUNTS = {
  farmer: { phone: '9876543210', password: 'FarmerDemo#1', label: 'Farmer' },
  agronomist: { phone: '9876543211', password: 'AgroDemo#1', label: 'Agronomist' },
  admin: { phone: '9876543212', password: 'AdminDemo#1', label: 'Admin' },
}

export default function App() {
  const [lang, setLang] = useState('en')
  const t = TRANSLATIONS[lang] || TRANSLATIONS.en

  const [health, setHealth] = useState({ api: '...', mysql: '...', mysql_connected: false })
  const [token, setToken] = useState(localStorage.getItem('token') || '')
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('user') || 'null')
    } catch {
      return null
    }
  })

  const [loginPhone, setLoginPhone] = useState(DEMO_ACCOUNTS.farmer.phone)
  const [loginPass, setLoginPass] = useState(DEMO_ACCOUNTS.farmer.password)
  const [authErr, setAuthErr] = useState('')

  const [tab, setTab] = useState('recommend')
  const [districts, setDistricts] = useState([])
  const [district, setDistrict] = useState('Guntur')
  const [acres, setAcres] = useState(3.5)
  const [soilPh, setSoilPh] = useState(6.6)
  const [rainMm, setRainMm] = useState(860)
  const [waterSource, setWaterSource] = useState('canal')
  const [season, setSeason] = useState('kharif')

  // What-If sliders
  const [rainDelta, setRainDelta] = useState(0)
  const [priceDelta, setPriceDelta] = useState(0)
  const [costDelta, setCostDelta] = useState(0)

  const [recData, setRecData] = useState(null)
  const [loadingRec, setLoadingRec] = useState(false)

  // Real-time Market & Weather
  const [marketTicks, setMarketTicks] = useState([])
  const [marketHistory, setMarketHistory] = useState([])
  const [wsConnected, setWsConnected] = useState(false)
  const [weather, setWeather] = useState(null)
  const [notifications, setNotifications] = useState([])
  const [showNotifs, setShowNotifs] = useState(false)

  // Disease screening
  const [diseaseCrop, setDiseaseCrop] = useState('paddy')
  const [diseaseFile, setDiseaseFile] = useState(null)
  const [diseasePreview, setDiseasePreview] = useState('')
  const [diseaseResult, setDiseaseResult] = useState(null)
  const [diseaseErr, setDiseaseErr] = useState('')
  const [diseaseCases, setDiseaseCases] = useState([])

  // CSV upload
  const [csvFile, setCsvFile] = useState(null)
  const [csvResult, setCsvResult] = useState(null)
  const [csvErr, setCsvErr] = useState('')

  // History & Feedback
  const [predHistory, setPredHistory] = useState([])
  const [fbRating, setFbRating] = useState(5)
  const [fbYield, setFbYield] = useState('')
  const [fbSaved, setFbSaved] = useState('')

  // Q&A
  const [questionText, setQuestionText] = useState('')
  const [qaResult, setQaResult] = useState(null)
  const [qaHistory, setQaHistory] = useState([])

  // Expert & Admin
  const [expertQueue, setExpertQueue] = useState({ disease_cases: [], questions: [] })
  const [expertReplyText, setExpertReplyText] = useState({})
  const [adminOverview, setAdminOverview] = useState(null)

  const authHeaders = useCallback(
    () => (token ? { Authorization: `Bearer ${token}` } : {}),
    [token]
  )

  useEffect(() => {
    fetch(`${API}/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth({ api: 'API Offline', mysql: 'DB Offline', mysql_connected: false }))

    fetch(`${API}/realtime/districts`)
      .then((r) => r.json())
      .then((d) => Array.isArray(d) && setDistricts(d))
      .catch(() => {})
  }, [])

  useEffect(() => {
    fetch(`${API}/realtime/weather/${encodeURIComponent(district)}`)
      .then((r) => r.json())
      .then(setWeather)
      .catch(() => {})
  }, [district])

  // Real-time Market WebSocket + Sparkline History
  useEffect(() => {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/market`)
    ws.onopen = () => setWsConnected(true)
    ws.onclose = () => setWsConnected(false)
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data)
        if (msg.ticks) {
          setMarketTicks(msg.ticks)
          const point = {}
          msg.ticks.forEach((tk) => { point[tk.crop] = tk.modal_price })
          setMarketHistory((prev) => [...prev.slice(-14), point])
        }
      } catch {}
    }
    return () => ws.close()
  }, [])

  // Real-time User Notifications WebSocket
  useEffect(() => {
    if (!user?.id || !token) return
    fetch(`${API}/notifications`, { headers: authHeaders() })
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => Array.isArray(d) && setNotifications(d))
      .catch(() => {})

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/notifications/${user.id}`)
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data)
        if (msg.type === 'notification') {
          setNotifications((prev) => [{ ...msg, id: Date.now(), is_read: false }, ...prev])
        }
      } catch {}
    }
    return () => ws.close()
  }, [user, token, authHeaders])

  // Real-time Expert Queue WebSocket
  useEffect(() => {
    if (!user || (user.role !== 'agronomist' && user.role !== 'admin')) return
    const loadQueue = () => {
      fetch(`${API}/expert/queue`, { headers: authHeaders() })
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => d && setExpertQueue(d))
        .catch(() => {})
    }
    loadQueue()
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/expert-queue`)
    ws.onmessage = () => loadQueue()
    return () => ws.close()
  }, [user, authHeaders])

  async function doLogin(phone, password) {
    setAuthErr('')
    try {
      const res = await fetch(`${API}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone, password }),
      })
      const data = await res.json()
      if (!res.ok) {
        setAuthErr(data.detail || 'Login failed')
        return
      }
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
      setToken(data.access_token)
      setUser(data.user)
      if (data.user.role === 'agronomist') setTab('expert')
      else if (data.user.role === 'admin') setTab('admin')
      else setTab('recommend')
    } catch {
      setAuthErr('Cannot reach API server')
    }
  }

  function logout() {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setToken('')
    setUser(null)
  }

  async function runRecommend() {
    if (!token) return
    setLoadingRec(true)
    try {
      const res = await fetch(`${API}/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify({
          district,
          acres: Number(acres),
          soil_ph: Number(soilPh),
          rain_mm: Number(rainMm),
          water_source: waterSource,
          season,
        }),
      })
      if (res.ok) {
        setRecData(await res.json())
        setRainDelta(0)
        setPriceDelta(0)
        setCostDelta(0)
      }
    } finally {
      setLoadingRec(false)
    }
  }

  useEffect(() => {
    if (!token || !recData) return
    const timer = setTimeout(async () => {
      const res = await fetch(`${API}/what-if`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify({
          district,
          acres: Number(acres),
          soil_ph: Number(soilPh),
          rain_mm: Number(rainMm),
          water_source: waterSource,
          season,
          rain_delta_pct: rainDelta,
          price_delta_pct: priceDelta,
          cost_delta_pct: costDelta,
        }),
      })
      if (res.ok) setRecData(await res.json())
    }, 150)
    return () => clearTimeout(timer)
  }, [rainDelta, priceDelta, costDelta])

  async function runDiseaseScreen(e) {
    e.preventDefault()
    setDiseaseErr('')
    setDiseaseResult(null)
    if (!diseaseFile) {
      setDiseaseErr('Please choose a leaf photo first.')
      return
    }
    const fd = new FormData()
    fd.append('crop', diseaseCrop)
    fd.append('file', diseaseFile)
    const res = await fetch(`${API}/disease/screen`, {
      method: 'POST',
      headers: authHeaders(),
      body: fd,
    })
    const data = await res.json()
    if (!res.ok) setDiseaseErr(data.detail || 'Upload failed')
    else {
      setDiseaseResult(data)
      loadDiseaseCases()
    }
  }

  function loadDiseaseCases() {
    if (!token) return
    fetch(`${API}/disease/cases`, { headers: authHeaders() })
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => Array.isArray(d) && setDiseaseCases(d))
  }

  function loadHistory() {
    if (!token) return
    fetch(`${API}/predictions`, { headers: authHeaders() })
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => Array.isArray(d) && setPredHistory(d))
  }

  async function submitFeedback(predictionId) {
    setFbSaved('')
    const res = await fetch(`${API}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({
        prediction_id: predictionId,
        rating: Number(fbRating),
        actual_yield_q: fbYield ? Number(fbYield) : null,
      }),
    })
    if (res.ok) setFbSaved(`Saved feedback for prediction #${predictionId}!`)
  }

  async function uploadCsv(e) {
    e.preventDefault()
    setCsvErr('')
    setCsvResult(null)
    if (!csvFile) {
      setCsvErr('Please select a .csv file first.')
      return
    }
    const fd = new FormData()
    fd.append('file', csvFile)
    const res = await fetch(`${API}/data/upload-csv`, {
      method: 'POST',
      headers: authHeaders(),
      body: fd,
    })
    const data = await res.json()
    if (!res.ok) setCsvErr(data.detail || 'CSV upload failed')
    else setCsvResult(data)
  }

  async function askAdvisor(e) {
    e.preventDefault()
    if (!questionText.trim()) return
    const res = await fetch(`${API}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ question: questionText, language: lang }),
    })
    if (res.ok) {
      setQaResult(await res.json())
      setQuestionText('')
      fetch(`${API}/questions`, { headers: authHeaders() })
        .then((r) => (r.ok ? r.json() : []))
        .then((d) => Array.isArray(d) && setQaHistory(d))
    }
  }

  function speakText(text) {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : lang === 'kn' ? 'kn-IN' : 'en-IN'
    window.speechSynthesis.speak(utter)
  }

  function startVoiceInput() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRec) return
    const rec = new SpeechRec()
    rec.lang = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : lang === 'kn' ? 'kn-IN' : 'en-IN'
    rec.onresult = (ev) => setQuestionText(ev.results[0][0].transcript)
    rec.start()
  }

  async function sendExpertReply(type, id) {
    const reply = expertReplyText[`${type}-${id}`]
    if (!reply) return
    const url = type === 'disease' ? `${API}/expert/disease/${id}/reply` : `${API}/expert/question/${id}/reply`
    await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ reply }),
    })
    const q = await fetch(`${API}/expert/queue`, { headers: authHeaders() })
    if (q.ok) setExpertQueue(await q.json())
  }

  async function loadAdmin() {
    const r = await fetch(`${API}/admin/overview`, { headers: authHeaders() })
    if (r.ok) setAdminOverview(await r.json())
  }

  async function triggerRetrain() {
    await fetch(`${API}/admin/retrain`, { method: 'POST', headers: authHeaders() })
    loadAdmin()
  }

  const unreadCount = notifications.filter((n) => !n.is_read).length
  const topCrop = recData?.ranked_crops?.[0]

  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-slate-50 via-emerald-50/30 to-sky-50/30">
      {/* Hero Header */}
      <header className="bg-gradient-to-r from-emerald-900 via-emerald-800 to-teal-800 text-white shadow-lg no-print">
        <div className="max-w-7xl mx-auto px-4 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-2xl bg-emerald-700/60 border border-emerald-500/40">
              <Sprout className="w-7 h-7 text-emerald-300" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold tracking-tight">{t.appTitle}</h1>
              <p className="text-xs text-emerald-200">{t.subtitle}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className={`px-2.5 py-1 rounded-full font-semibold ${health.mysql_connected ? 'bg-emerald-700/80 text-emerald-100 border border-emerald-500/40' : 'bg-rose-700 text-white'}`}>
              {health.api}, {health.mysql}
            </span>
            <span className="px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-200 border border-amber-400/40 font-semibold">
              {t.practiceBadge}
            </span>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="bg-emerald-950/70 border border-emerald-600 rounded-xl px-2.5 py-1.5 text-white font-medium"
            >
              <option value="en">English</option>
              <option value="te">తెలుగు</option>
              <option value="hi">हिंदी</option>
              <option value="kn">ಕನ್ನಡ</option>
            </select>

            {user && (
              <>
                <button
                  onClick={() => setShowNotifs(!showNotifs)}
                  className="relative p-2 rounded-xl bg-emerald-700/80 hover:bg-emerald-600 transition"
                >
                  <Bell className="w-4 h-4" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 bg-rose-500 text-white text-[10px] w-4 h-4 rounded-full flex items-center justify-center font-bold">
                      {unreadCount}
                    </span>
                  )}
                </button>
                <span className="px-2.5 py-1.5 bg-emerald-950/60 rounded-xl font-medium">
                  {user.name} ({user.role})
                </span>
                <button onClick={logout} className="px-3 py-1.5 bg-emerald-700 hover:bg-emerald-600 rounded-xl font-semibold">
                  {t.logoutBtn}
                </button>
              </>
            )}
          </div>
        </div>

        {/* Live WebSocket Mandi Stream & Sparklines */}
        <div className="bg-emerald-950/60 border-t border-emerald-700/40 py-2 px-4">
          <div className="max-w-7xl mx-auto">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <span className={`w-2.5 h-2.5 rounded-full ${wsConnected ? 'bg-emerald-400 animate-pulse' : 'bg-slate-400'}`} />
                <span className="font-bold text-emerald-300">{t.liveMarket} (WebSocket):</span>
                <span className="text-emerald-200/80">{wsConnected ? 'Streaming live every 4s' : 'Connecting...'}</span>
              </div>
              {weather && (
                <div className="flex items-center gap-3 text-sky-200 font-medium">
                  <span className="flex items-center gap-1"><CloudRain className="w-3.5 h-3.5" /> {weather.district}: {weather.temp_c}°C | {weather.humidity_pct}% RH</span>
                  <span className="flex items-center gap-1"><Wind className="w-3.5 h-3.5" /> {weather.wind_kmh} km/h | 7d Rain: {weather.forecast_7d_rain_mm}mm ({weather.is_live ? 'Live' : 'Cached'})</span>
                </div>
              )}
            </div>
            <LivePriceSparkline history={marketHistory} />
          </div>
        </div>
      </header>

      {/* Notifications Drawer */}
      {showNotifs && user && (
        <div className="max-w-7xl mx-auto w-full px-4 mt-3">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-lg p-4">
            <h3 className="font-bold text-sm mb-2">Real-Time Notifications</h3>
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-500">No notifications yet.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {notifications.map((n) => (
                  <div key={n.id} className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-100 text-xs">
                    <p className="font-semibold text-emerald-900">{n.title}</p>
                    <p className="text-slate-700">{n.message}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      <main className="max-w-7xl mx-auto w-full px-4 py-5 flex-1">
        {!user ? (
          <div className="max-w-md mx-auto bg-white rounded-3xl shadow-md border border-slate-200 p-7 mt-8">
            <div className="flex items-center gap-2 mb-2">
              <Sprout className="w-6 h-6 text-emerald-700" />
              <h2 className="text-xl font-extrabold text-slate-800">{t.loginBtn}</h2>
            </div>
            <p className="text-xs text-slate-500 mb-4">{t.demoSwitch}</p>
            <div className="flex gap-2 mb-5">
              {Object.entries(DEMO_ACCOUNTS).map(([k, acc]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => {
                    setLoginPhone(acc.phone)
                    setLoginPass(acc.password)
                    doLogin(acc.phone, acc.password)
                  }}
                  className="flex-1 py-2.5 px-3 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-800 font-bold text-xs border border-emerald-200 transition"
                >
                  {acc.label}
                </button>
              ))}
            </div>
            <div className="space-y-3">
              <input value={loginPhone} onChange={(e) => setLoginPhone(e.target.value)} placeholder="Phone" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm" />
              <input type="password" value={loginPass} onChange={(e) => setLoginPass(e.target.value)} placeholder="Password" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm" />
              {authErr && <p className="text-xs text-rose-600 font-medium">{authErr}</p>}
              <button onClick={() => doLogin(loginPhone, loginPass)} className="w-full py-3 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-sm shadow-sm">
                {t.loginBtn}
              </button>
            </div>
          </div>
        ) : (
          <>
            {/* KPI Summary Row */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-5 no-print">
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
                <p className="text-[11px] font-semibold text-slate-500 uppercase">Selected District</p>
                <p className="text-lg font-extrabold text-slate-800 mt-0.5">{district}</p>
                <p className="text-xs text-emerald-700">Andhra Pradesh ({districts.length} districts)</p>
              </div>
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
                <p className="text-[11px] font-semibold text-slate-500 uppercase">AI Models Active</p>
                <p className="text-sm font-extrabold text-indigo-700 mt-1 flex items-center gap-1">
                  <Cpu className="w-4 h-4" /> LGBM + RF + GBR + Ridge
                </p>
                <p className="text-xs text-slate-500">Ensemble MAE: {recData?.model_metrics?.ensemble_mae || '0.96'} q/acre</p>
              </div>
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
                <p className="text-[11px] font-semibold text-slate-500 uppercase">Top Recommended Crop</p>
                <p className="text-lg font-extrabold text-emerald-700 capitalize mt-0.5">
                  {topCrop ? `${topCrop.crop} (₹${topCrop.expected_profit.toLocaleString()})` : 'Run Forecast'}
                </p>
                <p className="text-xs text-slate-500">{topCrop ? `Risk: ${topCrop.risk_level}` : 'Click Calculate below'}</p>
              </div>
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
                <p className="text-[11px] font-semibold text-slate-500 uppercase">Live Weather (Open-Meteo)</p>
                <p className="text-lg font-extrabold text-sky-700 mt-0.5">{weather ? `${weather.temp_c}°C` : '...'}</p>
                <p className="text-xs text-slate-500">{weather ? `7d Rain: ${weather.forecast_7d_rain_mm}mm | ${weather.humidity_pct}% RH` : 'Loading...'}</p>
              </div>
            </div>

            {/* Navigation Tabs */}
            <div className="flex flex-wrap gap-2 mb-5 no-print">
              <button onClick={() => setTab('recommend')} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'recommend' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <TrendingUp className="w-4 h-4" /> {t.tabRecommend}
              </button>
              <button onClick={() => { setTab('disease'); loadDiseaseCases() }} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'disease' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <Leaf className="w-4 h-4" /> {t.tabDisease}
              </button>
              <button onClick={() => setTab('csv')} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'csv' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <Upload className="w-4 h-4" /> {t.tabCsv}
              </button>
              <button onClick={() => { setTab('history'); loadHistory() }} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'history' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <History className="w-4 h-4" /> History & Feedback
              </button>
              <button onClick={() => setTab('ask')} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'ask' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <MessageSquare className="w-4 h-4" /> {t.tabAsk}
              </button>
              {(user.role === 'agronomist' || user.role === 'admin') && (
                <button onClick={() => setTab('expert')} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'expert' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                  <UserCheck className="w-4 h-4" /> {t.tabExpert} ({expertQueue.disease_cases.length + expertQueue.questions.length})
                </button>
              )}
              {user.role === 'admin' && (
                <button onClick={() => { setTab('admin'); loadAdmin() }} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'admin' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                  <ShieldCheck className="w-4 h-4" /> {t.tabAdmin}
                </button>
              )}
            </div>

            {/* TAB 1: PROFIT, ALL AI MODELS & WHAT-IF */}
            {tab === 'recommend' && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
                <div className="lg:col-span-5 space-y-4 no-print">
                  <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
                    <DistrictMap districts={districts} selectedDistrict={district} onSelect={setDistrict} />
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.district}</label>
                        <select value={district} onChange={(e) => setDistrict(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2">
                          {districts.map((d) => <option key={d.district} value={d.district}>{d.district}</option>)}
                        </select>
                      </div>
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.acres}</label>
                        <input type="number" step="0.5" value={acres} onChange={(e) => setAcres(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2" />
                      </div>
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.soilPh}</label>
                        <input type="number" step="0.1" value={soilPh} onChange={(e) => setSoilPh(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2" />
                      </div>
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.rainMm}</label>
                        <input type="number" value={rainMm} onChange={(e) => setRainMm(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2" />
                      </div>
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.waterSource}</label>
                        <select value={waterSource} onChange={(e) => setWaterSource(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2">
                          <option value="rainfed">Rainfed</option>
                          <option value="borewell">Borewell</option>
                          <option value="canal">Canal</option>
                          <option value="drip">Drip</option>
                        </select>
                      </div>
                      <div>
                        <label className="text-xs font-medium text-slate-600">{t.season}</label>
                        <select value={season} onChange={(e) => setSeason(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2">
                          <option value="kharif">Kharif</option>
                          <option value="rabi">Rabi</option>
                          <option value="summer">Summer</option>
                        </select>
                      </div>
                    </div>
                    <button onClick={runRecommend} disabled={loadingRec} className="w-full py-3 rounded-xl bg-gradient-to-r from-emerald-700 to-teal-700 hover:from-emerald-800 hover:to-teal-800 text-white font-bold text-sm shadow-sm">
                      {loadingRec ? 'Running All 4 AI Models...' : t.recommendBtn}
                    </button>
                  </div>

                  {recData && (
                    <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
                      <div className="flex items-center gap-2 font-bold text-slate-800 text-sm">
                        <Sliders className="w-4 h-4 text-emerald-700" /> {t.whatIfTitle}
                      </div>
                      <div>
                        <div className="flex justify-between text-xs mb-1"><span>{t.rainChange}</span><span className="font-bold">{rainDelta > 0 ? `+${rainDelta}` : rainDelta}%</span></div>
                        <input type="range" min="-40" max="40" value={rainDelta} onChange={(e) => setRainDelta(Number(e.target.value))} className="w-full accent-emerald-700" />
                      </div>
                      <div>
                        <div className="flex justify-between text-xs mb-1"><span>{t.priceChange}</span><span className="font-bold">{priceDelta > 0 ? `+${priceDelta}` : priceDelta}%</span></div>
                        <input type="range" min="-40" max="40" value={priceDelta} onChange={(e) => setPriceDelta(Number(e.target.value))} className="w-full accent-emerald-700" />
                      </div>
                      <div>
                        <div className="flex justify-between text-xs mb-1"><span>{t.costChange}</span><span className="font-bold">{costDelta > 0 ? `+${costDelta}` : costDelta}%</span></div>
                        <input type="range" min="-30" max="30" value={costDelta} onChange={(e) => setCostDelta(Number(e.target.value))} className="w-full accent-emerald-700" />
                      </div>
                    </div>
                  )}
                </div>

                <div className="lg:col-span-7 space-y-4">
                  {!recData ? (
                    <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center text-slate-500 text-sm">
                      Select an Andhra Pradesh district on the map and click <b>{t.recommendBtn}</b> to run all 4 AI models (LightGBM, Random Forest, Gradient Boosting, Ridge) + Ensemble.
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2 bg-white p-3 rounded-xl border border-slate-200 text-xs">
                        <span>Ensemble: <b>{recData.model_version}</b> | Data Date: <b>{recData.data_date}</b></span>
                        <button onClick={() => window.print()} className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 font-semibold no-print">
                          <Printer className="w-3.5 h-3.5" /> {t.printBtn}
                        </button>
                      </div>

                      <ProfitComparisonChart crops={recData.ranked_crops} />

                      {/* Side-by-Side Comparison Matrix */}
                      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm overflow-x-auto">
                        <h3 className="font-bold text-sm text-slate-800 mb-2">Crop Comparison Matrix</h3>
                        <table className="w-full text-xs text-left border-collapse">
                          <thead>
                            <tr className="border-b border-slate-200 text-slate-500">
                              <th className="py-2">Crop</th>
                              <th>Yield (q/ac)</th>
                              <th>Price (₹/q)</th>
                              <th>Cost (₹/ac)</th>
                              <th>Expected Profit</th>
                              <th>Risk</th>
                            </tr>
                          </thead>
                          <tbody>
                            {recData.ranked_crops.map((c) => (
                              <tr key={c.crop} className="border-b border-slate-100">
                                <td className="py-2 font-bold capitalize">{c.crop}</td>
                                <td>{c.yield_q_per_acre}</td>
                                <td>₹{c.price_median.toLocaleString()}</td>
                                <td>₹{c.cost_per_acre.toLocaleString()}</td>
                                <td className="font-bold text-emerald-700">₹{c.expected_profit.toLocaleString()}</td>
                                <td>{c.risk_level}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      {recData.ranked_crops.map((c, idx) => (
                        <div key={c.crop} className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                            <div className="flex items-center gap-2">
                              <span className="w-7 h-7 rounded-full bg-emerald-100 text-emerald-800 font-bold flex items-center justify-center text-sm">#{idx + 1}</span>
                              <h3 className="text-lg font-bold capitalize">{c.crop}</h3>
                              <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${c.risk_level === 'Low' ? 'bg-emerald-100 text-emerald-800' : c.risk_level === 'Medium' ? 'bg-amber-100 text-amber-800' : 'bg-rose-100 text-rose-800'}`}>
                                {t.risk}: {c.risk_level} ({c.loss_probability_pct}% loss risk)
                              </span>
                            </div>
                            <button onClick={() => speakText(`${c.crop}. Expected profit rupees ${c.expected_profit}. ${c.reasons.join(' ')}`)} className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-semibold no-print">
                              <Volume2 className="w-3.5 h-3.5" /> {t.listenBtn}
                            </button>
                          </div>

                          <div className="grid grid-cols-3 gap-2 mb-3 text-center">
                            <div className="bg-rose-50 rounded-xl p-2"><p className="text-[11px] text-rose-700">{t.worstCase}</p><p className="font-bold text-rose-900">₹{c.worst_profit.toLocaleString()}</p></div>
                            <div className="bg-emerald-50 rounded-xl p-2 border border-emerald-200"><p className="text-[11px] text-emerald-700">{t.expectedProfit}</p><p className="font-bold text-lg text-emerald-900">₹{c.expected_profit.toLocaleString()}</p></div>
                            <div className="bg-sky-50 rounded-xl p-2"><p className="text-[11px] text-sky-700">{t.bestCase}</p><p className="font-bold text-sky-900">₹{c.best_profit.toLocaleString()}</p></div>
                          </div>

                          {/* All AI Models Breakdown */}
                          {c.model_predictions && Object.keys(c.model_predictions).length > 0 && (
                            <div className="bg-indigo-50/70 border border-indigo-200/70 rounded-xl p-2.5 mb-2.5 text-[11px]">
                              <p className="font-bold text-indigo-900 mb-1">All AI Models Yield Forecast (quintals/acre):</p>
                              <div className="flex flex-wrap gap-2">
                                {Object.entries(c.model_predictions).map(([m, val]) => (
                                  <span key={m} className={`px-2 py-0.5 rounded-md ${m === 'ensemble' ? 'bg-indigo-700 text-white font-bold' : 'bg-white text-indigo-900 border border-indigo-200'}`}>
                                    {m}: {val} q/ac
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}

                          <div className="text-xs text-slate-600 space-y-2">
                            <div>
                              <p className="font-semibold text-slate-800">{t.whyCrop}</p>
                              {c.reasons.map((r, i) => <p key={i}>• {r}</p>)}
                            </div>
                            {c.fertilizer_plan?.length > 0 && (
                              <div className="bg-amber-50/70 border border-amber-200/70 rounded-xl p-2.5">
                                <p className="font-semibold text-amber-900 mb-1">{t.fertilizerTitle}</p>
                                {c.fertilizer_plan.map((f, i) => <p key={i} className="text-amber-900">• {f}</p>)}
                              </div>
                            )}
                            {c.care_steps?.length > 0 && (
                              <div className="bg-emerald-50/70 border border-emerald-200/70 rounded-xl p-2.5">
                                <p className="font-semibold text-emerald-900 mb-1">{t.careTitle}</p>
                                {c.care_steps.map((s, i) => <p key={i} className="text-emerald-900">• {s}</p>)}
                              </div>
                            )}
                            <p className="text-[11px] text-slate-400 pt-1">Source: {c.data_source}</p>
                          </div>
                        </div>
                      ))}

                      {recData.excluded_crops.length > 0 && (
                        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-xs">
                          <p className="font-bold text-amber-900 mb-1">Filtered Out (Unsuitable)</p>
                          {recData.excluded_crops.map((ex) => (
                            <p key={ex.crop} className="text-amber-800">• <b className="capitalize">{ex.crop}</b>: {ex.reason}</p>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            )}

            {/* TAB 2: LEAF SCREENING & CARE */}
            {tab === 'disease' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <form onSubmit={runDiseaseScreen} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                  <h2 className="font-bold text-lg">{t.tabDisease}</h2>
                  <select value={diseaseCrop} onChange={(e) => setDiseaseCrop(e.target.value)} className="w-full border border-slate-300 rounded-xl p-2.5 text-sm">
                    <option value="paddy">Paddy (Rice)</option>
                    <option value="cotton">Cotton</option>
                    <option value="maize">Maize</option>
                    <option value="groundnut">Groundnut</option>
                    <option value="chilli">Chilli</option>
                  </select>
                  <input type="file" accept="image/*" onChange={(e) => { const f = e.target.files?.[0] || null; setDiseaseFile(f); setDiseasePreview(f ? URL.createObjectURL(f) : '') }} className="w-full text-sm" />
                  {diseasePreview && <img src={diseasePreview} alt="Leaf preview" className="h-44 w-full object-cover rounded-xl border border-slate-200" />}
                  {diseaseErr && <p className="text-xs text-rose-600 font-medium">{diseaseErr}</p>}
                  <button type="submit" className="w-full py-3 rounded-xl bg-emerald-700 text-white font-semibold text-sm">{t.screenBtn}</button>
                  {diseaseResult && (
                    <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs space-y-2">
                      <div className="flex justify-between items-center">
                        <p className="font-bold text-emerald-900">{diseaseResult.predicted_label}</p>
                        <button type="button" onClick={() => speakText(`${diseaseResult.predicted_label}. Fertilizer to use: ${diseaseResult.fertilizer_to_use?.join(' ')}. How to take care: ${diseaseResult.how_to_take_care?.join(' ')}`)} className="flex items-center gap-1 px-2 py-1 rounded-lg bg-white text-emerald-800 font-semibold">
                          <Volume2 className="w-3.5 h-3.5" /> {t.listenBtn}
                        </button>
                      </div>
                      <p><b>Health Breakdown:</b> Green {diseaseResult.green_pct}% | Yellow {diseaseResult.yellow_pct}% | Brown {diseaseResult.brown_pct}%</p>
                      {diseaseResult.fertilizer_to_use?.length > 0 && (
                        <div className="bg-amber-50 border border-amber-200 rounded-lg p-2.5">
                          <p className="font-bold text-amber-900 mb-1">{t.fertilizerTitle}</p>
                          {diseaseResult.fertilizer_to_use.map((f, i) => <p key={i}>• {f}</p>)}
                        </div>
                      )}
                      {diseaseResult.how_to_take_care?.length > 0 && (
                        <div className="bg-white border border-emerald-200 rounded-lg p-2.5">
                          <p className="font-bold text-emerald-900 mb-1">{t.careTitle}</p>
                          {diseaseResult.how_to_take_care.map((s, i) => <p key={i}>• {s}</p>)}
                        </div>
                      )}
                      <p className="text-slate-600">{diseaseResult.note}</p>
                    </div>
                  )}
                </form>
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h3 className="font-bold text-sm">My Leaf Screening Cases</h3>
                  {diseaseCases.map((c) => (
                    <div key={c.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1">
                      <div className="flex justify-between font-semibold"><span className="capitalize">{c.crop} (Case #{c.id})</span><span>{c.status}</span></div>
                      <p>Prediction: {c.predicted_label} ({(c.confidence * 100).toFixed(0)}%)</p>
                      {c.expert_reply && <p className="text-emerald-800 bg-emerald-50 p-2 rounded-lg mt-1"><b>Agronomist Reply:</b> {c.expert_reply}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 3: UPLOAD CROP CSV */}
            {tab === 'csv' && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <h2 className="font-bold text-lg">{t.tabCsv}</h2>
                <p className="text-xs text-slate-600">Upload any Andhra Pradesh crop, soil, yield, or mandi price CSV file to inspect rows, validate columns, and stage data for model training.</p>
                <form onSubmit={uploadCsv} className="flex flex-wrap items-center gap-3">
                  <input type="file" accept=".csv" onChange={(e) => setCsvFile(e.target.files?.[0] || null)} className="text-sm" />
                  <button type="submit" className="px-5 py-2.5 rounded-xl bg-emerald-700 text-white font-semibold text-sm">Upload & Validate CSV</button>
                </form>
                {csvErr && <p className="text-xs text-rose-600 font-medium">{csvErr}</p>}
                {csvResult && (
                  <div className="space-y-3">
                    <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs">
                      <p className="font-bold text-emerald-900">{csvResult.message}</p>
                      <p className="text-slate-600 mt-0.5">Columns: {csvResult.columns.join(', ')}</p>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left border-collapse">
                        <thead><tr className="border-b border-slate-200 text-slate-500">{csvResult.columns.map((col) => <th key={col} className="py-2 pr-3">{col}</th>)}</tr></thead>
                        <tbody>{csvResult.preview.map((row, idx) => <tr key={idx} className="border-b border-slate-100">{csvResult.columns.map((col) => <td key={col} className="py-1.5 pr-3">{String(row[col])}</td>)}</tr>)}</tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 4: HISTORY & FEEDBACK */}
            {tab === 'history' && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <h2 className="font-bold text-lg flex items-center gap-2"><Star className="w-5 h-5 text-amber-500" /> Prediction History & Farmer Feedback</h2>
                {fbSaved && <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-semibold">{fbSaved}</div>}
                {predHistory.length === 0 ? (
                  <p className="text-xs text-slate-500">No predictions saved yet. Run a crop recommendation first.</p>
                ) : (
                  <div className="space-y-3">
                    {predHistory.map((p) => (
                      <div key={p.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-wrap items-center justify-between gap-3 text-xs">
                        <div>
                          <p className="font-bold text-sm capitalize">#{p.id} — {p.district} | Top: {p.top_crop}</p>
                          <p className="text-slate-600">Expected: ₹{p.expected_profit.toLocaleString()} (Range: ₹{p.worst_profit.toLocaleString()} to ₹{p.best_profit.toLocaleString()}) | Risk: {p.risk_level}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <select value={fbRating} onChange={(e) => setFbRating(e.target.value)} className="border border-slate-300 rounded-lg p-1.5">
                            <option value="5">5 ★</option><option value="4">4 ★</option><option value="3">3 ★</option><option value="2">2 ★</option><option value="1">1 ★</option>
                          </select>
                          <input type="number" step="0.5" placeholder="Actual q/ac" value={fbYield} onChange={(e) => setFbYield(e.target.value)} className="w-24 border border-slate-300 rounded-lg p-1.5" />
                          <button onClick={() => submitFeedback(p.id)} className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">Save</button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* TAB 5: ASK ADVISOR */}
            {tab === 'ask' && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <h2 className="font-bold text-lg">{t.tabAsk}</h2>
                <form onSubmit={askAdvisor} className="flex gap-2">
                  <input value={questionText} onChange={(e) => setQuestionText(e.target.value)} placeholder={t.askPlaceholder} className="flex-1 border border-slate-300 rounded-xl px-3 py-2.5 text-sm" />
                  <button type="button" onClick={startVoiceInput} className="px-3 rounded-xl bg-slate-100 hover:bg-slate-200"><Mic className="w-4 h-4" /></button>
                  <button type="submit" className="px-5 rounded-xl bg-emerald-700 text-white font-semibold text-sm">{t.askBtn}</button>
                </form>
                {qaResult && (
                  <div className={`p-4 rounded-xl border text-sm ${qaResult.escalated ? 'bg-amber-50 border-amber-200' : 'bg-emerald-50 border-emerald-200'}`}>
                    <p>{qaResult.answer}</p>
                    {qaResult.source && <p className="text-xs text-slate-500 mt-1">Source: {qaResult.source}</p>}
                  </div>
                )}
                <div className="space-y-2">
                  {qaHistory.map((q) => (
                    <div key={q.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                      <p className="font-semibold">Q: {q.question_text}</p>
                      <p className="mt-1">A: {q.answer_text}</p>
                      {q.expert_reply && <p className="mt-1 text-emerald-800"><b>Expert Reply:</b> {q.expert_reply}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 6: AGRONOMIST QUEUE */}
            {tab === 'expert' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h3 className="font-bold">Pending Leaf Disease Cases (Real-Time)</h3>
                  {expertQueue.disease_cases.map((c) => (
                    <div key={c.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
                      <p className="font-bold capitalize">Case #{c.id} — {c.crop} ({(c.confidence * 100).toFixed(0)}%)</p>
                      <input placeholder="Diagnosis & treatment advice..." value={expertReplyText[`disease-${c.id}`] || ''} onChange={(e) => setExpertReplyText({ ...expertReplyText, [`disease-${c.id}`]: e.target.value })} className="w-full border border-slate-300 rounded-lg p-2" />
                      <button onClick={() => sendExpertReply('disease', c.id)} className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">Send Reply & Notify Farmer</button>
                    </div>
                  ))}
                </div>
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h3 className="font-bold">Escalated Farmer Questions (Real-Time)</h3>
                  {expertQueue.questions.map((q) => (
                    <div key={q.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
                      <p className="font-bold">#{q.id} ({q.language}): {q.question_text}</p>
                      <input placeholder="Verified answer..." value={expertReplyText[`question-${q.id}`] || ''} onChange={(e) => setExpertReplyText({ ...expertReplyText, [`question-${q.id}`]: e.target.value })} className="w-full border border-slate-300 rounded-lg p-2" />
                      <button onClick={() => sendExpertReply('question', q.id)} className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">Send Reply & Notify Farmer</button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 7: ADMIN & MODELS */}
            {tab === 'admin' && adminOverview && (
              <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-bold text-lg flex items-center gap-2"><Activity className="w-5 h-5 text-emerald-700" /> AI Model Versions & Metrics</h2>
                  <button onClick={triggerRetrain} className="px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold">Retrain All AI Models</button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left border-collapse">
                    <thead><tr className="border-b border-slate-200 text-slate-500"><th className="py-2">Version</th><th>Model</th><th>MAE</th><th>RMSE</th><th>Baseline MAE</th><th>Status</th></tr></thead>
                    <tbody>
                      {adminOverview.model_versions.map((m) => (
                        <tr key={m.id} className="border-b border-slate-100">
                          <td className="py-2 font-mono">{m.version_tag}</td><td>{m.model_type}</td><td>{m.mae}</td><td>{m.rmse}</td><td>{m.baseline_mae}</td><td>{m.is_active ? 'Active' : 'Archived'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}
