import { useEffect, useState, useCallback } from 'react'
import {
  Activity,
  AlertTriangle,
  Bell,
  BookOpen,
  Camera,
  CloudRain,
  Cpu,
  Download,
  History,
  Leaf,
  Mail,
  MapPin,
  MessageSquare,
  Mic,
  PhoneCall,
  Plus,
  Printer,
  Send,
  ShieldCheck,
  Sliders,
  Sprout,
  Star,
  Sun,
  Trash2,
  TrendingUp,
  Upload,
  User,
  UserCheck,
  Volume2,
  Wind,
  Wrench,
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

  // Auth: Sign In vs Register
  const [authMode, setAuthMode] = useState('login')
  const [loginPhone, setLoginPhone] = useState(DEMO_ACCOUNTS.farmer.phone)
  const [loginPass, setLoginPass] = useState(DEMO_ACCOUNTS.farmer.password)
  const [regName, setRegName] = useState('')
  const [regPhone, setRegPhone] = useState('')
  const [regRole, setRegRole] = useState('farmer')
  const [regEmail, setRegEmail] = useState('')
  const [regOtp, setRegOtp] = useState('')
  const [regChallengeId, setRegChallengeId] = useState('')
  const [regOtpInfo, setRegOtpInfo] = useState('')
  const [regSelfie, setRegSelfie] = useState(null)
  const [regSelfiePreview, setRegSelfiePreview] = useState('')
  const [regPass, setRegPass] = useState('')
  const [regConfirmPass, setRegConfirmPass] = useState('')
  const [regLang, setRegLang] = useState('te')
  const [regConsent, setRegConsent] = useState(true)
  const [authErr, setAuthErr] = useState('')
  const [otpChallenge, setOtpChallenge] = useState(null) // { challenge_id, masked_email, message }
  const [otpCode, setOtpCode] = useState('')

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

  // Profile & My Farms
  const [profileName, setProfileName] = useState(user?.name || '')
  const [profileLang, setProfileLang] = useState(user?.language || 'en')
  const [profileMsg, setProfileMsg] = useState('')
  const [myFarms, setMyFarms] = useState([])
  const [newFarmName, setNewFarmName] = useState('My Delta Plot')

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

  // Farmer Tools, Daylight, Schemes & PDF Email
  const [daylight, setDaylight] = useState(null)
  const [apSchemes, setApSchemes] = useState(null)
  const [calcCrop, setCalcCrop] = useState('paddy')
  const [calcAcres, setCalcAcres] = useState(2.5)
  const [calcResult, setCalcResult] = useState(null)
  const [pdfEmail, setPdfEmail] = useState('')
  const [pdfStatus, setPdfStatus] = useState('')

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
  const [expertNotes, setExpertNotes] = useState([])
  const [noteForm, setNoteForm] = useState({ crop: 'paddy', topic: '', language: 'en', content: '', source_name: 'ANGRAU Advisory', approved: true })
  const [adminOverview, setAdminOverview] = useState(null)
  const [alertTitle, setAlertTitle] = useState('')
  const [alertMsg, setAlertMsg] = useState('')
  const [alertStatus, setAlertStatus] = useState('')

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

    fetch(`${API}/realtime/ap-schemes`)
      .then((r) => r.json())
      .then(setApSchemes)
      .catch(() => {})
  }, [])

  useEffect(() => {
    fetch(`${API}/realtime/weather/${encodeURIComponent(district)}`)
      .then((r) => r.json())
      .then(setWeather)
      .catch(() => {})

    fetch(`${API}/realtime/daylight/${encodeURIComponent(district)}`)
      .then((r) => r.json())
      .then(setDaylight)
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
    setProfileName(user.name)
    setProfileLang(user.language || 'en')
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
      fetch(`${API}/expert/notes`, { headers: authHeaders() })
        .then((r) => (r.ok ? r.json() : []))
        .then((d) => Array.isArray(d) && setExpertNotes(d))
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
      if (data.otp_required) {
        setOtpChallenge({
          challenge_id: data.challenge_id,
          masked_email: data.masked_email,
          message: data.message,
        })
        setOtpCode('')
        return
      }
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
      setToken(data.access_token)
      setUser(data.user)
      setLang(data.user.language || 'en')
      if (data.user.role === 'agronomist') setTab('expert')
      else if (data.user.role === 'admin') setTab('admin')
      else setTab('recommend')
    } catch {
      setAuthErr('Cannot reach API server')
    }
  }

  async function verifyAdminOtp(e) {
    e.preventDefault()
    setAuthErr('')
    if (!/^\d{6}$/.test(otpCode.trim())) {
      setAuthErr('Enter the 6-digit OTP sent to your admin email.')
      return
    }
    try {
      const res = await fetch(`${API}/auth/admin/verify-otp`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ challenge_id: otpChallenge.challenge_id, otp: otpCode.trim() }),
      })
      const data = await res.json()
      if (!res.ok) {
        setAuthErr(data.detail || 'Invalid or expired OTP')
        return
      }
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
      setToken(data.access_token)
      setUser(data.user)
      setOtpChallenge(null)
      setTab('admin')
    } catch {
      setAuthErr('Cannot reach API server')
    }
  }

  async function sendRegOtp() {
    setAuthErr('')
    setRegOtpInfo('')
    if (!regEmail.includes('@')) {
      setAuthErr('Enter a valid email address first.')
      return
    }
    const res = await fetch(`${API}/auth/send-email-otp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: regEmail.trim(), role: regRole, name: regName.trim() || 'User' }),
    })
    const data = await res.json()
    if (!res.ok) setAuthErr(data.detail || 'Could not send OTP')
    else {
      setRegChallengeId(data.challenge_id)
      setRegOtpInfo(data.message)
    }
  }

  async function doRegister(e) {
    e.preventDefault()
    setAuthErr('')
    if (regName.trim().length < 2) {
      setAuthErr('Please enter your full name (at least 2 characters).')
      return
    }
    const cleanPhone = regPhone.replace(/\D/g, '')
    if (!/^[6-9]\d{9}$/.test(cleanPhone)) {
      setAuthErr('Enter a valid 10-digit mobile number starting with 6, 7, 8, or 9.')
      return
    }
    if (regPass.length < 6 || !/[A-Za-z]/.test(regPass) || !/\d/.test(regPass)) {
      setAuthErr('Password must be at least 6 characters with at least 1 letter and 1 number.')
      return
    }
    if (regPass !== regConfirmPass) {
      setAuthErr('Passwords do not match.')
      return
    }
    if ((regRole === 'admin' || regRole === 'agronomist') && (!regEmail.includes('@') || !regChallengeId || !/^\d{6}$/.test(regOtp))) {
      setAuthErr(`${regRole.toUpperCase()} registration requires Email + 6-digit Email OTP. Click Send OTP first.`)
      return
    }
    if (regRole === 'farmer' && !regSelfie) {
      setAuthErr('Farmer registration requires a Selfie photo (only selfie/portrait accepted).')
      return
    }
    if (!regConsent) {
      setAuthErr('Please accept the consent checkbox to create an account.')
      return
    }
    try {
      const fd = new FormData()
      fd.append('name', regName.trim())
      fd.append('phone', cleanPhone)
      fd.append('password', regPass)
      fd.append('role', regRole)
      fd.append('language', regLang)
      fd.append('email', regEmail.trim())
      fd.append('otp', regOtp.trim())
      fd.append('challenge_id', regChallengeId)
      fd.append('consent_accepted', String(regConsent))
      if (regSelfie) fd.append('selfie', regSelfie)

      const res = await fetch(`${API}/auth/register-with-selfie`, {
        method: 'POST',
        body: fd,
      })
      const data = await res.json()
      if (!res.ok) {
        const msg = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(', ') : data.detail
        setAuthErr(msg || 'Registration failed')
        return
      }
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
      setToken(data.access_token)
      setUser(data.user)
      setLang(data.user.language || 'en')
      setTab(data.user.role === 'admin' ? 'admin' : data.user.role === 'agronomist' ? 'expert' : 'profile')
    } catch {
      setAuthErr('Cannot reach API server')
    }
  }

  function logout() {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setToken('')
    setUser(null)
    setRecData(null)
  }

  async function updateProfile(e) {
    e.preventDefault()
    setProfileMsg('')
    const res = await fetch(`${API}/auth/me`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ name: profileName, language: profileLang }),
    })
    if (res.ok) {
      const updated = await res.json()
      setUser(updated)
      localStorage.setItem('user', JSON.stringify(updated))
      setLang(updated.language)
      setProfileMsg('Profile saved successfully!')
    }
  }

  function loadFarms() {
    if (!token) return
    fetch(`${API}/farms`, { headers: authHeaders() })
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => Array.isArray(d) && setMyFarms(d))
  }

  async function addFarm(e) {
    e.preventDefault()
    const res = await fetch(`${API}/farms`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({
        name: newFarmName,
        district,
        acres: Number(acres),
        soil_ph: Number(soilPh),
        water_source: waterSource,
        season,
      }),
    })
    if (res.ok) loadFarms()
  }

  async function deleteFarm(farmId) {
    await fetch(`${API}/farms/${farmId}`, { method: 'DELETE', headers: authHeaders() })
    loadFarms()
  }

  const [recErr, setRecErr] = useState('')

  async function runRecommend() {
    if (!token) return
    setRecErr('')
    if (Number(acres) <= 0 || Number(acres) > 1000) {
      setRecErr('Land size must be between 0.1 and 1000 acres.')
      return
    }
    if (Number(soilPh) < 4.0 || Number(soilPh) > 9.5) {
      setRecErr('Soil pH must be between 4.0 and 9.5.')
      return
    }
    if (Number(rainMm) < 200 || Number(rainMm) > 2000) {
      setRecErr('Expected season rainfall must be between 200 and 2000 mm.')
      return
    }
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

  async function downloadPdfReport() {
    const res = await fetch(`${API}/report/download-pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ district, acres: Number(acres), soil_ph: Number(soilPh), rain_mm: Number(rainMm), water_source: waterSource, season }),
    })
    if (res.ok) {
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `KrishiProfit_${district}_Report.pdf`
      a.click()
      URL.revokeObjectURL(url)
    }
  }

  async function emailPdfReport(e) {
    e.preventDefault()
    setPdfStatus('Sending PDF...')
    const res = await fetch(`${API}/report/email-pdf`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ email: pdfEmail, district, acres: Number(acres), soil_ph: Number(soilPh), rain_mm: Number(rainMm), water_source: waterSource, season }),
    })
    const data = await res.json()
    setPdfStatus(res.ok ? `Sent PDF to ${data.email}!` : (data.detail || 'Could not send email'))
  }

  async function runFertCalculator(e) {
    e.preventDefault()
    const res = await fetch(`${API}/tools/fertilizer-calculator`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ crop: calcCrop, acres: Number(calcAcres), soil_ph: Number(soilPh) }),
    })
    if (res.ok) setCalcResult(await res.json())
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

  async function createExpertNote(e) {
    e.preventDefault()
    const res = await fetch(`${API}/expert/notes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify(noteForm),
    })
    if (res.ok) {
      setNoteForm({ ...noteForm, topic: '', content: '' })
      fetch(`${API}/expert/notes`, { headers: authHeaders() })
        .then((r) => r.json())
        .then(setExpertNotes)
    }
  }

  async function approveNote(noteId) {
    await fetch(`${API}/expert/notes/${noteId}/approve`, { method: 'POST', headers: authHeaders() })
    fetch(`${API}/expert/notes`, { headers: authHeaders() })
      .then((r) => r.json())
      .then(setExpertNotes)
  }

  async function loadAdmin() {
    const r = await fetch(`${API}/admin/overview`, { headers: authHeaders() })
    if (r.ok) setAdminOverview(await r.json())
  }

  async function triggerRetrain() {
    await fetch(`${API}/admin/retrain`, { method: 'POST', headers: authHeaders() })
    loadAdmin()
  }

  async function activateModel(modelId) {
    await fetch(`${API}/admin/models/${modelId}/activate`, { method: 'POST', headers: authHeaders() })
    loadAdmin()
  }

  async function changeUserRole(userId, role) {
    await fetch(`${API}/admin/users/${userId}/role`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ role, is_active: true }),
    })
    loadAdmin()
  }

  async function sendBroadcastAlert(e) {
    e.preventDefault()
    setAlertStatus('')
    const res = await fetch(`${API}/admin/broadcast-alert`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ title: alertTitle, message: alertMsg, kind: 'alert' }),
    })
    if (res.ok) {
      const d = await res.json()
      setAlertStatus(`Alert sent live to ${d.recipients} farmers!`)
      setAlertTitle('')
      setAlertMsg('')
    }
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
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start mt-4">
            {/* Hero Welcome Showcase */}
            <div className="lg:col-span-7 space-y-4">
              <div className="bg-gradient-to-br from-emerald-900 via-emerald-800 to-teal-800 text-white rounded-3xl p-7 shadow-lg">
                <span className="px-3 py-1 rounded-full bg-emerald-700/80 border border-emerald-500/40 text-xs font-bold text-emerald-200">
                  🌾 Built for All 26 Districts of Andhra Pradesh
                </span>
                <h2 className="text-3xl font-extrabold mt-3 leading-tight">
                  Maximize Farm Profit, Minimize Risk with Real-Time AI
                </h2>
                <p className="text-sm text-emerald-100 mt-2 leading-relaxed">
                  Compare 5 AI/ML models (LightGBM, Random Forest, Gradient Boosting, Extra Trees & Ridge) for Paddy, Cotton, Maize, Groundnut & Chilli — with live AP mandi prices, Open-Meteo weather, leaf disease screening, fertilizer plans, and PDF email reports.
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5 text-center">
                  <div className="bg-white/10 rounded-2xl p-3"><p className="text-xl font-extrabold">26</p><p className="text-[11px] text-emerald-200">AP Districts</p></div>
                  <div className="bg-white/10 rounded-2xl p-3"><p className="text-xl font-extrabold">5 AI</p><p className="text-[11px] text-emerald-200">ML Models</p></div>
                  <div className="bg-white/10 rounded-2xl p-3"><p className="text-xl font-extrabold">4</p><p className="text-[11px] text-emerald-200">Languages</p></div>
                  <div className="bg-white/10 rounded-2xl p-3"><p className="text-xl font-extrabold">Live</p><p className="text-[11px] text-emerald-200">WebSockets</p></div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <h3 className="font-bold text-sm text-slate-800 flex items-center gap-1.5 mb-2"><Sun className="w-4 h-4 text-amber-500" /> Live Solar & Spray Window ({district})</h3>
                  {daylight ? (
                    <div className="text-xs text-slate-600 space-y-1">
                      <p>Day Length: <b>{daylight.day_length}</b></p>
                      <p className="text-emerald-800 font-medium">{daylight.best_spray_window}</p>
                    </div>
                  ) : <p className="text-xs text-slate-400">Loading solar schedule...</p>}
                </div>
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <h3 className="font-bold text-sm text-slate-800 flex items-center gap-1.5 mb-2"><PhoneCall className="w-4 h-4 text-emerald-700" /> AP Farmer Helplines</h3>
                  <div className="text-xs text-slate-600 space-y-1">
                    {apSchemes?.helplines?.map((h) => (
                      <p key={h.number}>• {h.name}: <b className="text-emerald-800">{h.number}</b></p>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Auth Card: Sign In / Create Account */}
            <div className="lg:col-span-5 bg-white rounded-3xl shadow-md border border-slate-200 overflow-hidden">
              <div className="bg-gradient-to-r from-emerald-900 via-emerald-800 to-teal-700 p-4 text-center text-white">
                <div className="inline-flex items-center justify-center w-11 h-11 rounded-2xl bg-white/15 border border-white/30 mb-1.5">
                  <Sprout className="w-6 h-6 text-emerald-200" />
                </div>
                <h2 className="text-base font-extrabold tracking-tight">{t.appTitle}</h2>
                <p className="text-[11px] text-emerald-200">Farmer Selfie • Admin & Agronomist Email OTP</p>
              </div>

              <div className="p-5">
              {otpChallenge ? (
                <form onSubmit={verifyAdminOtp} className="space-y-4">
                  <div className="p-3 rounded-2xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
                    <p className="font-bold flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-700" /> Admin 2FA Verification</p>
                    <p className="mt-1">{otpChallenge.message}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">6-Digit Email OTP *</label>
                    <input
                      required
                      maxLength={6}
                      value={otpCode}
                      onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ''))}
                      placeholder="Enter 6-digit OTP"
                      className="w-full mt-1 border border-slate-300 rounded-xl px-4 py-3 text-center text-xl font-mono tracking-[0.4em]"
                    />
                  </div>
                  {authErr && <p className="text-xs text-rose-600 font-semibold">{authErr}</p>}
                  <button type="submit" className="w-full py-3 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-sm">
                    Verify OTP & Enter Admin Console
                  </button>
                  <button type="button" onClick={() => { setOtpChallenge(null); setAuthErr('') }} className="w-full py-2 text-xs text-slate-500 hover:text-slate-700">
                    ← Back to Sign In
                  </button>
                </form>
              ) : (
                <>
                  <div className="flex gap-2 mb-5 bg-slate-100 p-1 rounded-2xl">
                    <button
                      type="button"
                      onClick={() => { setAuthMode('login'); setAuthErr('') }}
                      className={`flex-1 py-2 rounded-xl text-xs font-bold transition ${authMode === 'login' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600'}`}
                    >
                      Sign In
                    </button>
                    <button
                      type="button"
                      onClick={() => { setAuthMode('register'); setAuthErr('') }}
                      className={`flex-1 py-2 rounded-xl text-xs font-bold transition ${authMode === 'register' ? 'bg-white text-emerald-800 shadow-xs' : 'text-slate-600'}`}
                    >
                      Register (New Farmer)
                    </button>
                  </div>

            {authMode === 'login' ? (
              <>
                <p className="text-xs text-slate-500 mb-3">{t.demoSwitch}</p>
                <div className="flex gap-2 mb-4">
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
              </>
            ) : (
              <form onSubmit={doRegister} className="space-y-3">
                <div>
                  <label className="text-xs font-semibold text-slate-600">Account Role *</label>
                  <select value={regRole} onChange={(e) => { setRegRole(e.target.value); setAuthErr('') }} className="w-full mt-1 border border-slate-300 rounded-xl px-3 py-2 text-sm font-semibold">
                    <option value="farmer">Farmer (Selfie Required • No OTP)</option>
                    <option value="agronomist">Agronomist (Email OTP Required)</option>
                    <option value="admin">Admin (Email OTP Required)</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">Full Name *</label>
                  <input required value={regName} onChange={(e) => setRegName(e.target.value)} placeholder="e.g., Srinivas Rao" className="w-full mt-1 border border-slate-300 rounded-xl px-3.5 py-2 text-sm" />
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">10-Digit Mobile Number *</label>
                  <input required value={regPhone} onChange={(e) => setRegPhone(e.target.value)} placeholder="e.g., 9876543215" maxLength={10} className="w-full mt-1 border border-slate-300 rounded-xl px-3.5 py-2 text-sm" />
                </div>
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-2.5 space-y-2">
                  <label className="text-xs font-semibold text-slate-700">
                    Email {regRole === 'farmer' ? '(Optional for Farmer)' : `* (Required for ${regRole})`}
                  </label>
                  <div className="flex gap-2">
                    <input type="email" required={regRole !== 'farmer'} value={regEmail} onChange={(e) => setRegEmail(e.target.value)} placeholder="you@gmail.com" className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-xs bg-white" />
                    <button type="button" onClick={sendRegOtp} className="px-3 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold">Send OTP</button>
                  </div>
                  {regOtpInfo && <p className="text-[11px] text-emerald-800 font-medium">{regOtpInfo}</p>}
                  {(regRole !== 'farmer' || regChallengeId) && (
                    <input maxLength={6} value={regOtp} onChange={(e) => setRegOtp(e.target.value.replace(/\D/g, ''))} placeholder="Enter 6-digit Email OTP" className="w-full border border-slate-300 rounded-xl px-3 py-2 text-xs bg-white font-mono tracking-widest" />
                  )}
                </div>
                {regRole === 'farmer' && (
                  <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-2.5 space-y-2">
                    <label className="text-xs font-bold text-emerald-900 flex items-center gap-1.5">
                      <Camera className="w-4 h-4" /> Farmer Selfie Photo * (Only Selfie Accepted)
                    </label>
                    <input type="file" accept="image/*" capture="user" onChange={(e) => { const f = e.target.files?.[0] || null; setRegSelfie(f); setRegSelfiePreview(f ? URL.createObjectURL(f) : '') }} className="w-full text-xs" />
                    {regSelfiePreview && <img src={regSelfiePreview} alt="Farmer Selfie Preview" className="w-20 h-20 object-cover rounded-full border-2 border-emerald-600 mx-auto" />}
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Password *</label>
                    <input required type="password" value={regPass} onChange={(e) => setRegPass(e.target.value)} placeholder="Min 6 chars (A-z + 0-9)" className="w-full mt-1 border border-slate-300 rounded-xl px-3 py-2.5 text-sm" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Confirm Password *</label>
                    <input required type="password" value={regConfirmPass} onChange={(e) => setRegConfirmPass(e.target.value)} placeholder="Re-enter password" className="w-full mt-1 border border-slate-300 rounded-xl px-3 py-2.5 text-sm" />
                  </div>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-600">Preferred Language</label>
                  <select value={regLang} onChange={(e) => setRegLang(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm">
                    <option value="en">English</option>
                    <option value="te">తెలుగు (Telugu)</option>
                    <option value="hi">हिंदी (Hindi)</option>
                    <option value="kn">ಕನ್ನಡ (Kannada)</option>
                  </select>
                </div>
                <label className="flex items-start gap-2 text-xs text-slate-600">
                  <input type="checkbox" checked={regConsent} onChange={(e) => setRegConsent(e.target.checked)} className="mt-0.5" />
                  <span>I consent to store my farm details to receive crop profit, weather, and disease advisory.</span>
                </label>
                {authErr && <p className="text-xs text-rose-600 font-semibold bg-rose-50 border border-rose-200 rounded-xl p-2">{authErr}</p>}
                <button type="submit" className="w-full py-3 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-sm shadow-sm">
                  Create {regRole.charAt(0).toUpperCase() + regRole.slice(1)} Account
                </button>
              </form>
            )}
                </>
              )}
              </div>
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
                  <Cpu className="w-4 h-4" /> 5 Models + Ensemble
                </p>
                <p className="text-xs text-slate-500">LGBM, RF, GBR, ExtraTrees, Ridge</p>
              </div>
              <div className="bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
                <p className="text-[11px] font-semibold text-slate-500 uppercase">Top Recommended Crop</p>
                <p className="text-lg font-extrabold text-emerald-700 capitalize mt-0.5">
                  {topCrop ? `${topCrop.crop} (₹${topCrop.expected_profit.toLocaleString()})` : 'Run Forecast'}
                </p>
                <p className="text-xs text-slate-500">{topCrop ? `ROI: ${topCrop.roi_pct}% | Risk: ${topCrop.risk_level}` : 'Click Calculate below'}</p>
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
              <button onClick={() => setTab('tools')} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'tools' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <Wrench className="w-4 h-4" /> Farmer Tools & Schemes
              </button>
              <button onClick={() => { setTab('profile'); loadFarms() }} className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold shadow-xs transition ${tab === 'profile' ? 'bg-emerald-700 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}>
                <User className="w-4 h-4" /> Profile & Farms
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

            {/* TAB 1: PROFIT, ALL 5 AI MODELS & WHAT-IF */}
            {tab === 'recommend' && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
                <div className="lg:col-span-5 space-y-4 no-print">
                  {weather?.advisory_alerts?.length > 0 && (
                    <div className="bg-sky-50 border border-sky-200 rounded-2xl p-3 text-xs space-y-1">
                      <p className="font-bold text-sky-900 flex items-center gap-1"><AlertTriangle className="w-3.5 h-3.5" /> Live Weather Advisory ({district})</p>
                      {weather.advisory_alerts.map((a, i) => <p key={i} className="text-sky-800">• {a.text}</p>)}
                    </div>
                  )}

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
                    {recErr && <p className="text-xs text-rose-600 font-semibold bg-rose-50 border border-rose-200 rounded-xl p-2">{recErr}</p>}
                    <button onClick={runRecommend} disabled={loadingRec} className="w-full py-3 rounded-xl bg-gradient-to-r from-emerald-700 to-teal-700 hover:from-emerald-800 hover:to-teal-800 text-white font-bold text-sm shadow-sm">
                      {loadingRec ? 'Running All 5 AI Models...' : t.recommendBtn}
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
                      Select an Andhra Pradesh district on the map and click <b>{t.recommendBtn}</b> to run all 5 AI models (LightGBM, Random Forest, Gradient Boosting, Extra Trees, Ridge) + Weighted Ensemble.
                    </div>
                  ) : (
                    <>
                      <div className="bg-white p-3 rounded-xl border border-slate-200 text-xs space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span>Ensemble: <b>{recData.model_version}</b> | Data Date: <b>{recData.data_date}</b></span>
                          <div className="flex gap-2 no-print">
                            <button onClick={downloadPdfReport} className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">
                              <Download className="w-3.5 h-3.5" /> Download PDF
                            </button>
                            <button onClick={() => window.print()} className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 font-semibold">
                              <Printer className="w-3.5 h-3.5" /> {t.printBtn}
                            </button>
                          </div>
                        </div>
                        <form onSubmit={emailPdfReport} className="flex flex-wrap items-center gap-2 pt-1 border-t border-slate-100 no-print">
                          <Mail className="w-4 h-4 text-emerald-700" />
                          <input type="email" required value={pdfEmail} onChange={(e) => setPdfEmail(e.target.value)} placeholder="Send PDF report to email (e.g. farmer@gmail.com)" className="flex-1 min-w-[200px] border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs" />
                          <button type="submit" className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 font-semibold">Email PDF Report</button>
                          {pdfStatus && <span className="text-emerald-800 font-semibold">{pdfStatus}</span>}
                        </form>
                      </div>

                      <ProfitComparisonChart crops={recData.ranked_crops} />

                      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm overflow-x-auto">
                        <h3 className="font-bold text-sm text-slate-800 mb-2">Crop Comparison Matrix</h3>
                        <table className="w-full text-xs text-left border-collapse">
                          <thead>
                            <tr className="border-b border-slate-200 text-slate-500">
                              <th className="py-2">Crop</th>
                              <th>Yield</th>
                              <th>Breakeven</th>
                              <th>30d Price</th>
                              <th>Expected Profit</th>
                              <th>ROI</th>
                            </tr>
                          </thead>
                          <tbody>
                            {recData.ranked_crops.map((c) => (
                              <tr key={c.crop} className="border-b border-slate-100">
                                <td className="py-2 font-bold capitalize">{c.crop}</td>
                                <td>{c.yield_q_per_acre} q/ac</td>
                                <td>₹{c.breakeven_price.toLocaleString()}/q</td>
                                <td>₹{c.price_forecast_30d.toLocaleString()}/q</td>
                                <td className="font-bold text-emerald-700">₹{c.expected_profit.toLocaleString()}</td>
                                <td className="font-semibold">{c.roi_pct}%</td>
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

            {/* TAB 3B: FARMER TOOLS & AP SCHEMES */}
            {tab === 'tools' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                  <h2 className="font-bold text-lg flex items-center gap-2"><Wrench className="w-5 h-5 text-emerald-700" /> Exact Fertilizer, Seed & Water Calculator</h2>
                  <form onSubmit={runFertCalculator} className="grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <label className="font-semibold text-slate-600">Crop</label>
                      <select value={calcCrop} onChange={(e) => setCalcCrop(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2">
                        <option value="paddy">Paddy</option><option value="cotton">Cotton</option><option value="maize">Maize</option><option value="groundnut">Groundnut</option><option value="chilli">Chilli</option>
                      </select>
                    </div>
                    <div>
                      <label className="font-semibold text-slate-600">Acres</label>
                      <input type="number" step="0.5" value={calcAcres} onChange={(e) => setCalcAcres(e.target.value)} className="w-full mt-1 border border-slate-300 rounded-xl p-2" />
                    </div>
                    <button type="submit" className="col-span-2 py-2.5 rounded-xl bg-emerald-700 text-white font-semibold">Calculate Exact Dose</button>
                  </form>
                  {calcResult && (
                    <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs space-y-1.5">
                      <p className="font-bold text-emerald-900 capitalize">{calcResult.crop} ({calcResult.acres} acres)</p>
                      <p>• Urea: <b>{calcResult.urea_kg} kg</b> | DAP: <b>{calcResult.dap_kg} kg</b> | MOP: <b>{calcResult.mop_kg} kg</b></p>
                      <p>• Zinc: <b>{calcResult.zinc_kg} kg</b> | Gypsum: <b>{calcResult.gypsum_kg} kg</b> | Seed: <b>{calcResult.seed_kg} kg</b></p>
                      <p>• Irrigation: <b>{calcResult.irrigation_schedule}</b></p>
                      <p className="text-amber-900 font-medium">{calcResult.ph_note}</p>
                    </div>
                  )}
                </div>

                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h2 className="font-bold text-lg">Andhra Pradesh Farmer Schemes & Helplines</h2>
                  <div className="space-y-2 text-xs">
                    {apSchemes?.schemes?.map((s) => (
                      <div key={s.title} className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                        <p className="font-bold text-emerald-900">{s.title}</p>
                        <p className="text-slate-600">{s.benefit}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 4: PROFILE & MY FARMS */}
            {tab === 'profile' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <form onSubmit={updateProfile} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h2 className="font-bold text-lg flex items-center gap-2"><User className="w-5 h-5 text-emerald-700" /> Farmer Profile</h2>
                  <p className="text-xs text-slate-500">Phone: <b>{user.phone}</b> | Role: <b className="capitalize">{user.role}</b></p>
                  <input value={profileName} onChange={(e) => setProfileName(e.target.value)} placeholder="Full Name" className="w-full border border-slate-300 rounded-xl p-2.5 text-sm" />
                  <select value={profileLang} onChange={(e) => setProfileLang(e.target.value)} className="w-full border border-slate-300 rounded-xl p-2.5 text-sm">
                    <option value="en">English</option>
                    <option value="te">తెలుగు (Telugu)</option>
                    <option value="hi">हिंदी (Hindi)</option>
                    <option value="kn">ಕನ್ನಡ (Kannada)</option>
                  </select>
                  {profileMsg && <p className="text-xs text-emerald-700 font-semibold">{profileMsg}</p>}
                  <button type="submit" className="w-full py-2.5 rounded-xl bg-emerald-700 text-white font-semibold text-sm">Save Profile</button>
                </form>

                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <h2 className="font-bold text-lg flex items-center gap-2"><MapPin className="w-5 h-5 text-emerald-700" /> My Saved Farms</h2>
                  <form onSubmit={addFarm} className="flex gap-2">
                    <input value={newFarmName} onChange={(e) => setNewFarmName(e.target.value)} placeholder="Plot Name" className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-xs" />
                    <button type="submit" className="flex items-center gap-1 px-3 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold">
                      <Plus className="w-3.5 h-3.5" /> Save Current Farm ({district})
                    </button>
                  </form>
                  <div className="space-y-2">
                    {myFarms.map((f) => (
                      <div key={f.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between text-xs">
                        <div>
                          <p className="font-bold">{f.name} — {f.district}</p>
                          <p className="text-slate-600">{f.acres} acres | pH {f.soil_ph} | {f.water_source} | {f.season}</p>
                        </div>
                        <div className="flex gap-2">
                          <button onClick={() => { setDistrict(f.district); setAcres(f.acres); setSoilPh(f.soil_ph); setWaterSource(f.water_source); setSeason(f.season); setTab('recommend') }} className="px-2.5 py-1 rounded-lg bg-emerald-100 text-emerald-800 font-semibold">Use</button>
                          <button onClick={() => deleteFarm(f.id)} className="p-1.5 rounded-lg bg-rose-50 text-rose-700"><Trash2 className="w-3.5 h-3.5" /></button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: HISTORY & FEEDBACK */}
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

            {/* TAB 6: ASK ADVISOR */}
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

            {/* TAB 7: AGRONOMIST QUEUE & ADVISORY NOTES */}
            {tab === 'expert' && (
              <div className="space-y-5">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                  <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                    <h3 className="font-bold">Pending Leaf Disease Cases (Real-Time)</h3>
                    {expertQueue.disease_cases.length === 0 ? <p className="text-xs text-slate-500">No pending leaf cases.</p> : expertQueue.disease_cases.map((c) => (
                      <div key={c.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
                        <p className="font-bold capitalize">Case #{c.id} — {c.crop} ({(c.confidence * 100).toFixed(0)}%)</p>
                        <input placeholder="Diagnosis & treatment advice..." value={expertReplyText[`disease-${c.id}`] || ''} onChange={(e) => setExpertReplyText({ ...expertReplyText, [`disease-${c.id}`]: e.target.value })} className="w-full border border-slate-300 rounded-lg p-2" />
                        <button onClick={() => sendExpertReply('disease', c.id)} className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">Send Reply & Notify Farmer</button>
                      </div>
                    ))}
                  </div>
                  <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                    <h3 className="font-bold">Escalated Farmer Questions (Real-Time)</h3>
                    {expertQueue.questions.length === 0 ? <p className="text-xs text-slate-500">No escalated questions.</p> : expertQueue.questions.map((q) => (
                      <div key={q.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
                        <p className="font-bold">#{q.id} ({q.language}): {q.question_text}</p>
                        <input placeholder="Verified answer..." value={expertReplyText[`question-${q.id}`] || ''} onChange={(e) => setExpertReplyText({ ...expertReplyText, [`question-${q.id}`]: e.target.value })} className="w-full border border-slate-300 rounded-lg p-2" />
                        <button onClick={() => sendExpertReply('question', q.id)} className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-semibold">Send Reply & Notify Farmer</button>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Advisory Notes Manager */}
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                  <h3 className="font-bold flex items-center gap-2"><BookOpen className="w-4 h-4 text-emerald-700" /> Verified Advisory Notes Manager</h3>
                  <form onSubmit={createExpertNote} className="grid grid-cols-1 md:grid-cols-4 gap-2 text-xs">
                    <select value={noteForm.crop} onChange={(e) => setNoteForm({ ...noteForm, crop: e.target.value })} className="border border-slate-300 rounded-lg p-2">
                      <option value="paddy">Paddy</option><option value="cotton">Cotton</option><option value="maize">Maize</option><option value="groundnut">Groundnut</option><option value="chilli">Chilli</option>
                    </select>
                    <input required value={noteForm.topic} onChange={(e) => setNoteForm({ ...noteForm, topic: e.target.value })} placeholder="Topic" className="border border-slate-300 rounded-lg p-2" />
                    <select value={noteForm.language} onChange={(e) => setNoteForm({ ...noteForm, language: e.target.value })} className="border border-slate-300 rounded-lg p-2">
                      <option value="en">English</option><option value="te">Telugu</option><option value="hi">Hindi</option><option value="kn">Kannada</option>
                    </select>
                    <input required value={noteForm.source_name} onChange={(e) => setNoteForm({ ...noteForm, source_name: e.target.value })} placeholder="Source Name" className="border border-slate-300 rounded-lg p-2" />
                    <textarea required value={noteForm.content} onChange={(e) => setNoteForm({ ...noteForm, content: e.target.value })} placeholder="Verified advisory content..." className="md:col-span-3 border border-slate-300 rounded-lg p-2" />
                    <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-700 text-white font-semibold">Add & Publish Note</button>
                  </form>
                  <div className="space-y-2 max-h-56 overflow-y-auto">
                    {expertNotes.map((n) => (
                      <div key={n.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 flex justify-between items-center text-xs">
                        <div>
                          <span className="font-bold capitalize">{n.crop}</span> ({n.language}) — <b>{n.topic}</b>: {n.content}
                        </div>
                        {!n.approved ? (
                          <button onClick={() => approveNote(n.id)} className="px-2.5 py-1 rounded-lg bg-amber-100 text-amber-900 font-semibold">Approve</button>
                        ) : (
                          <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">Approved</span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 8: ADMIN CONSOLE */}
            {tab === 'admin' && adminOverview && (
              <div className="space-y-5">
                <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="font-bold text-lg flex items-center gap-2"><Activity className="w-5 h-5 text-emerald-700" /> AI Model Versions & Rollback</h2>
                    <button onClick={triggerRetrain} className="px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold">Retrain All 5 AI Models</button>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left border-collapse">
                      <thead><tr className="border-b border-slate-200 text-slate-500"><th className="py-2">Version</th><th>Model</th><th>MAE</th><th>RMSE</th><th>Baseline MAE</th><th>Action</th></tr></thead>
                      <tbody>
                        {adminOverview.model_versions.map((m) => (
                          <tr key={m.id} className="border-b border-slate-100">
                            <td className="py-2 font-mono">{m.version_tag}</td><td>{m.model_type}</td><td>{m.mae}</td><td>{m.rmse}</td><td>{m.baseline_mae}</td>
                            <td>
                              {m.is_active ? <span className="text-emerald-700 font-bold">Active</span> : (
                                <button onClick={() => activateModel(m.id)} className="px-2 py-1 rounded bg-slate-100 hover:bg-slate-200 font-semibold">Activate</button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                  <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                    <h3 className="font-bold text-sm">Users & Role Management ({adminOverview.users.length})</h3>
                    <div className="space-y-2 max-h-60 overflow-y-auto">
                      {adminOverview.users.map((u) => (
                        <div key={u.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between text-xs">
                          <div><p className="font-bold">{u.name}</p><p className="text-slate-500">{u.phone} ({u.language})</p></div>
                          <select value={u.role} onChange={(e) => changeUserRole(u.id, e.target.value)} className="border border-slate-300 rounded-lg p-1">
                            <option value="farmer">farmer</option><option value="agronomist">agronomist</option><option value="admin">admin</option>
                          </select>
                        </div>
                      ))}
                    </div>
                  </div>

                  <form onSubmit={sendBroadcastAlert} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                    <h3 className="font-bold text-sm flex items-center gap-2"><Send className="w-4 h-4 text-emerald-700" /> Broadcast Real-Time Alert to All Farmers</h3>
                    <input required value={alertTitle} onChange={(e) => setAlertTitle(e.target.value)} placeholder="Alert Title (e.g., Guntur Chilli Price Surge!)" className="w-full border border-slate-300 rounded-xl p-2 text-xs" />
                    <textarea required value={alertMsg} onChange={(e) => setAlertMsg(e.target.value)} placeholder="Message for farmers..." className="w-full border border-slate-300 rounded-xl p-2 text-xs" />
                    {alertStatus && <p className="text-xs text-emerald-700 font-semibold">{alertStatus}</p>}
                    <button type="submit" className="px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-semibold">Send Live WebSocket Alert</button>
                  </form>
                </div>
              </div>
            )}
          </>
        )}
      </main>
      <footer className="bg-white border-t border-slate-200 py-3 px-4 text-center text-xs text-slate-500 no-print">
        KrishiProfit AI — Andhra Pradesh Smart Crop Advisory | Built by <span className="font-semibold text-emerald-800">H. Kousar</span>
      </footer>
    </div>
  )
}
