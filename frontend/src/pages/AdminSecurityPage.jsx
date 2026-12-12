import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import IncidentDetailModal from '../components/admin/IncidentDetailModal'
import { getIncidentSeverityLabel, getRoleLabel, getSecurityEventLabel, getServiceLabel } from '../utils/statusLabels'

const mockSecurityData = {
  header: {
    lastUpdated: '25/11/2026 · 10:30 (UTC+7)',
  },
  topCards: {
    activeSessions: 1348,
    loginSuccessRate: 94.6,
    avgLatencyMs: 184,
    criticalErrors: 3,
  },
  sessionAndLogin: {
    authenticatedCount: 1024,
    anonymousCount: 324,
    breakdown: [
      { type: 'LOGIN_SUCCESS', label: 'Đăng nhập thành công', count: 9840, percent: 94.6, color: 'bg-cview-primary' },
      { type: 'LOGIN_FAILED', label: 'Đăng nhập thất bại', count: 480, percent: 4.6, color: 'bg-amber-500' },
      { type: 'ACCOUNT_LOCKED', label: 'Tài khoản bị khóa', count: 80, percent: 0.8, color: 'bg-cview-accent' },
    ],
  },
  apiLatency: {
    avgMs: 184,
    p95Ms: 420,
    timeline: [
      { time: '12h', ms: 140 },
      { time: '15h', ms: 156 },
      { time: '18h', ms: 164 },
      { time: '21h', ms: 180 },
      { time: '00h', ms: 220 },
      { time: '03h', ms: 198 },
      { time: '06h', ms: 230 },
      { time: '09h', ms: 184 },
    ],
  },
  suspiciousIps: [
    { ip: '198.51.100.24', failedCount: 64, lastAttempt: '5 phút trước', blocked: false },
    { ip: '203.0.113.18', failedCount: 38, lastAttempt: '18 phút trước', blocked: false },
    { ip: '192.0.2.42', failedCount: 27, lastAttempt: '42 phút trước', blocked: false },
  ],
  endpointLatencies: [
    { method: 'GET', path: '/jobs/search', ms: 156 },
    { method: 'POST', path: '/cv/analyze', ms: 420 },
    { method: 'POST', path: '/auth/login', ms: 118 },
    { method: 'PATCH', path: '/jobs/{id}/moderation', ms: 186 },
  ],
  serviceErrors: [
    { service: 'AUTH_SERVICE', warning: 18, error: 6, critical: 0 },
    { service: 'CV_PARSER', warning: 20, error: 9, critical: 1 },
    { service: 'MATCHING_ENGINE', warning: 15, error: 7, critical: 2 },
    { service: 'JOB_MODERATION', warning: 8, error: 2, critical: 0 },
  ],
  incidentLogs: [
    {
      id: 'INC-9021',
      traceId: 'tr-8f92a1c4-match',
      time: '10:24',
      date: '25/11',
      severity: 'CRITICAL',
      service: 'MATCHING_ENGINE',
      errorCode: 'MATCH_TIMEOUT',
      message: 'Tác vụ ghép cặp vượt giới hạn thời gian xử lý.',
      resolved: false,
      stackTrace: `TimeoutError: Scoring pipeline exceeded 5000ms threshold
  at SemanticRanker.computeSimilarity (app/services/matching/ranker.py:142)
  at HybridPipeline.rankCandidates (app/services/matching/pipeline.py:89)
  at async Post /cv/analyze (app/api/v1/endpoints/matching.py:54)`,
    },
    {
      id: 'INC-9020',
      traceId: 'tr-3b71e9d0-parse',
      time: '10:19',
      date: '25/11',
      severity: 'ERROR',
      service: 'CV_PARSER',
      errorCode: 'CV_PARSE_FAILED',
      message: 'Không thể trích xuất văn bản từ CV được tải lên.',
      resolved: false,
      stackTrace: `PDFSyntaxError: Encrypted or corrupted PDF stream (EOF marker not found)
  at PyMuPDFExtractor.extractText (app/services/parser/pdf_reader.py:67)
  at CVParserWorker.processUpload (app/workers/cv_worker.py:112)`,
    },
    {
      id: 'INC-9019',
      traceId: 'tr-1c40d2a8-auth',
      time: '10:14',
      date: '25/11',
      severity: 'WARNING',
      service: 'AUTH_SERVICE',
      errorCode: 'RATE_LIMIT_WARN',
      message: 'Phát hiện nhiều lần đăng nhập thất bại từ cùng IP.',
      resolved: false,
      stackTrace: `RateLimitWarning: IP 198.51.100.24 reached 20 failed login attempts in 10m window
  at LoginRateLimiter.checkAttempt (app/core/security/rate_limit.py:45)
  at AuthController.login (app/api/v1/endpoints/auth.py:78)`,
    },
    {
      id: 'INC-9018',
      traceId: 'tr-9a55f0b2-pool',
      time: '09:52',
      date: '25/11',
      severity: 'CRITICAL',
      service: 'MATCHING_ENGINE',
      errorCode: 'MATCH_POOL_EXHAUSTED',
      message: 'Hàng đợi tác vụ ghép cặp vượt ngưỡng tài nguyên.',
      resolved: false,
      stackTrace: `ResourceExhaustedError: Worker pool queue size (256/256) full
  at InferencePool.acquire (app/services/matching/pool.py:34)
  at async BatchMatcher.run (app/services/matching/batch.py:101)`,
    },
    {
      id: 'INC-9017',
      traceId: 'tr-6e12c8f9-mem',
      time: '08:43',
      date: '25/11',
      severity: 'CRITICAL',
      service: 'CV_PARSER',
      errorCode: 'CV_MEMORY_LIMIT',
      message: 'Tiến trình phân tích CV vượt giới hạn bộ nhớ.',
      resolved: false,
      stackTrace: `MemoryError: OCR fallback allocated 1.8GB exceeding 1.5GB container limit
  at TesseractFallback.runOCR (app/services/parser/ocr.py:93)
  at CVParserWorker.processUpload (app/workers/cv_worker.py:128)`,
    },
  ],
}

function toCsvCell(value) {
  const text = String(value ?? '')
  const safeText = /^[=+\-@\t\r]/.test(text) ? `'${text}` : text
  return `"${safeText.replace(/"/g, '""')}"`
}

function isRecord(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function toFiniteNumber(value) {
  const number = Number(value)
  return Number.isFinite(number) ? number : 0
}

function normalizeSecurityData(data) {
  const source = isRecord(data) ? data : {}
  const header = isRecord(source.header) ? source.header : {}
  const topCards = isRecord(source.topCards) ? source.topCards : {}
  const sessionAndLogin = isRecord(source.sessionAndLogin) ? source.sessionAndLogin : {}
  const apiLatency = isRecord(source.apiLatency) ? source.apiLatency : {}

  const rows = (value) => (Array.isArray(value) ? value.filter(isRecord) : [])

  return {
    header: {
      lastUpdated: header.lastUpdated ?? mockSecurityData.header.lastUpdated,
    },
    topCards: {
      activeSessions: toFiniteNumber(topCards.activeSessions),
      loginSuccessRate: toFiniteNumber(topCards.loginSuccessRate),
      avgLatencyMs: toFiniteNumber(topCards.avgLatencyMs),
      criticalErrors: toFiniteNumber(topCards.criticalErrors),
    },
    sessionAndLogin: {
      authenticatedCount: toFiniteNumber(sessionAndLogin.authenticatedCount),
      anonymousCount: toFiniteNumber(sessionAndLogin.anonymousCount),
      breakdown: rows(sessionAndLogin.breakdown).map((item, index) => ({
        type: String(item.type ?? `EVENT_${index + 1}`),
        label: String(item.label ?? 'Sự kiện đăng nhập'),
        count: toFiniteNumber(item.count),
        percent: toFiniteNumber(item.percent),
        color: item.color ?? 'bg-cview-dark/20',
      })),
    },
    apiLatency: {
      avgMs: toFiniteNumber(apiLatency.avgMs),
      p95Ms: toFiniteNumber(apiLatency.p95Ms),
      timeline: rows(apiLatency.timeline).map((item, index) => ({
        time: String(item.time ?? `Mốc ${index + 1}`),
        ms: toFiniteNumber(item.ms),
      })),
    },
    suspiciousIps: rows(source.suspiciousIps).map((item, index) => ({
      ip: String(item.ip ?? `unknown-${index + 1}`),
      failedCount: toFiniteNumber(item.failedCount),
      lastAttempt: String(item.lastAttempt ?? '—'),
      blocked: Boolean(item.blocked),
    })),
    endpointLatencies: rows(source.endpointLatencies).map((item, index) => ({
      method: String(item.method ?? '—'),
      path: String(item.path ?? `endpoint-${index + 1}`),
      ms: toFiniteNumber(item.ms),
    })),
    serviceErrors: rows(source.serviceErrors).map((item, index) => ({
      service: String(item.service ?? `SERVICE_${index + 1}`),
      warning: toFiniteNumber(item.warning),
      error: toFiniteNumber(item.error),
      critical: toFiniteNumber(item.critical),
    })),
    incidentLogs: rows(source.incidentLogs).map((item, index) => ({
      ...item,
      id: String(item.id ?? `incident-${index + 1}`),
      traceId: String(item.traceId ?? ''),
      time: String(item.time ?? '—'),
      date: String(item.date ?? '—'),
      severity: String(item.severity ?? 'UNKNOWN'),
      service: String(item.service ?? '—'),
      errorCode: String(item.errorCode ?? '—'),
      message: String(item.message ?? ''),
      resolved: Boolean(item.resolved),
      stackTrace: String(item.stackTrace ?? ''),
    })),
  }
}

export default function AdminSecurityPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')
  // const isAdmin = true

  const [securityData, setSecurityData] = useState(mockSecurityData)
  const [isUsingMockData, setIsUsingMockData] = useState(true)
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [lastUpdated, setLastUpdated] = useState(null)

  // States bộ lọc Nhật ký sự cố
  const [serviceFilter, setServiceFilter] = useState('ALL')
  const [severityFilter, setSeverityFilter] = useState('ALL')
  const [searchQuery, setSearchQuery] = useState('')
  const [sortOrder, setSortOrder] = useState('NEWEST')

  // State Modal Stack Trace
  const [selectedIncident, setSelectedIncident] = useState(null)

  const fetchSecurityMetrics = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const res = await apiRequest('/admin/security/overview')
      if (isRecord(res) && isRecord(res.topCards)) {
        setSecurityData(normalizeSecurityData(res))
        setIsUsingMockData(false)
        setLastUpdated(new Date())
      } else {
        throw new Error('Dữ liệu giám sát không hợp lệ.')
      }
    } catch {
      setSecurityData(mockSecurityData)
      setIsUsingMockData(true)
      setLastUpdated(null)
      setErrorMessage('Không thể kết nối máy chủ giám sát. Đang hiển thị dữ liệu mẫu.')
    } finally {
      setLoadingData(false)
    }
  }, [isAdmin])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchSecurityMetrics()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchSecurityMetrics])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  // Chặn / Mở chặn IP bất thường
  const handleToggleBlockIp = (targetIp) => {
    setSecurityData((prev) => ({
      ...prev,
      suspiciousIps: (Array.isArray(prev.suspiciousIps) ? prev.suspiciousIps : []).map((item) =>
        item.ip === targetIp ? { ...item, blocked: !item.blocked } : item
      ),
    }))
    setToastMessage(`Đã mô phỏng chặn IP ${targetIp}; thay đổi chỉ áp dụng trên dữ liệu mẫu.`)
  }

  // Đánh dấu đã xử lý sự cố
  const handleResolveIncident = (incidentId) => {
    setSecurityData((prev) => ({
      ...prev,
      incidentLogs: (Array.isArray(prev.incidentLogs) ? prev.incidentLogs : []).map((log) =>
        log.id === incidentId ? { ...log, resolved: true } : log
      ),
    }))
    setSelectedIncident(null)
    setToastMessage(`Đã mô phỏng xử lý sự cố ${incidentId}; thay đổi chỉ áp dụng trên dữ liệu mẫu.`)
  }

  const handleExport = () => {
    const rows = [
      ['Loại dữ liệu', 'Trường', 'Giá trị'],
      ...(Array.isArray(securityData.suspiciousIps) ? securityData.suspiciousIps : []).map((item) => [
        'IP bất thường',
        item.ip,
        `${item.failedCount} lần thất bại; lần cuối ${item.lastAttempt}; ${item.blocked ? 'đã chặn' : 'chưa chặn'}`,
      ]),
      ...filteredIncidents.map((item) => [
        'Sự cố',
        `${item.id} · ${item.errorCode}`,
        `${item.severity} · ${item.service} · ${item.time} ${item.date} · ${item.message}`,
      ]),
    ]
    const csv = `\uFEFF${rows.map((row) => row.map(toCsvCell).join(',')).join('\r\n')}`
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'cview-security-report.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 0)
    setToastMessage(isUsingMockData
      ? 'Đã xuất báo cáo CSV từ dữ liệu mẫu và bộ lọc hiện tại.'
      : 'Đã xuất báo cáo CSV với dữ liệu và bộ lọc hiện tại.')
  }

  // Tính tổng bảng lỗi theo phân hệ
  const errorTotals = useMemo(() => {
    return securityData.serviceErrors.reduce(
      (acc, row) => ({
        warning: acc.warning + row.warning,
        error: acc.error + row.error,
        critical: acc.critical + row.critical,
      }),
      { warning: 0, error: 0, critical: 0 }
    )
  }, [securityData.serviceErrors])

  // Lọc và sắp xếp nhật ký sự cố
  const query = searchQuery.trim().toLowerCase()
  const matchingIncidents = (Array.isArray(securityData.incidentLogs) ? securityData.incidentLogs : []).filter((item) => {
    const matchService = serviceFilter === 'ALL' || item.service === serviceFilter
    const matchSeverity = severityFilter === 'ALL' || item.severity === severityFilter
    const matchSearch =
      !query ||
      String(item.errorCode ?? '').toLowerCase().includes(query) ||
      String(item.traceId ?? '').toLowerCase().includes(query) ||
      String(item.message ?? '').toLowerCase().includes(query)
    return matchService && matchSeverity && matchSearch
  })
  const filteredIncidents = sortOrder === 'OLDEST'
    ? [...matchingIncidents].reverse()
    : matchingIncidents

  // Tính tọa độ biểu đồ đường SVG cho Latency
  const chartGeometry = useMemo(() => {
    const points = Array.isArray(securityData.apiLatency?.timeline)
      ? securityData.apiLatency.timeline.filter(isRecord)
      : []
    const width = 520
    const height = 160
    const padX = 28
    const padY = 24
    const maxVal = 300

    const coords = points.map((pt, idx) => {
      const x = padX + (idx * (width - padX * 2)) / Math.max(points.length - 1, 1)
      const y = height - padY - (pt.ms / maxVal) * (height - padY * 2)
      return { ...pt, x, y }
    })

    const polylinePoints = coords.map((c) => `${c.x},${c.y}`).join(' ')
    return { width, height, coords, polylinePoints }
  }, [securityData.apiLatency.timeline])

  if (loading) {
    return (
      <main className="mx-auto max-w-[1160px] px-6 py-16 text-center text-sm text-cview-dark/60">
        Đang kiểm tra quyền truy cập...
      </main>
    )
  }

  if (!isAdmin) {
    return (
      <main className="mx-auto max-w-[720px] px-6 py-12">
        <div className="rounded-3xl border border-cview-dark/10 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-extrabold text-cview-dark">Khu vực {getRoleLabel('ADMIN')}</h1>
          <p className="mt-2 text-sm text-cview-dark/65">
            {isAuthenticated
              ? 'Tài khoản hiện tại không có quyền truy cập khu vực quản trị.'
              : `Vui lòng đăng nhập bằng tài khoản có vai trò ${getRoleLabel('ADMIN')} để truy cập trang an ninh & hệ thống.`}
          </p>
          {!isAuthenticated && (
            <div className="mt-6 flex justify-center">
              <Link
                to="/login"
                className="rounded-xl bg-cview-primary px-5 py-2.5 text-sm font-bold !text-white transition hover:bg-cview-primary/90"
              >
                Đi tới trang Đăng nhập
              </Link>
            </div>
          )}
        </div>
      </main>
    )
  }

  return (
    <div className="min-h-screen bg-transparent font-sans text-cview-dark">
      {/* Toast thông báo */}
      {toastMessage && (
        <div role="status" className="fixed right-6 top-6 z-50 rounded-xl bg-cview-primary px-5 py-3 text-sm font-bold text-white shadow-lg">
          {toastMessage}
        </div>
      )}

      {/* SIDEBAR BÊN TRÁI */}
      <aside className="border-b border-cview-dark/10 bg-white px-5 py-4 lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-64 lg:flex-col lg:justify-between lg:overflow-y-auto lg:border-b-0 lg:border-r lg:px-6 lg:py-7">
        <div>
          <div className="mb-5 flex items-center justify-between lg:mb-9 lg:block">
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-cview-dark">CView.</h1>
              <span className="text-[11px] font-bold tracking-[0.16em] text-cview-primary">KHU VỰC QUẢN TRỊ</span>
            </div>
            <span className="rounded-full bg-cview-mint px-3 py-1 text-xs font-bold text-cview-primary lg:hidden">Quản trị</span>
          </div>

          <nav aria-label="Điều hướng quản trị" className="flex gap-2 overflow-x-auto lg:block lg:space-y-1">
            <Link
              to="/admin/dashboard"
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              Tổng quan
            </Link>
            <Link
              to="/admin/moderation"
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              Kiểm duyệt tin
            </Link>
            
            <Link
              to="/admin/candidates"
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              Ứng viên
            </Link>

            <Link
              to="/admin/recruiters"
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              Nhà tuyển dụng
            </Link>

            <Link
              to="/admin/security"
              aria-current="page"
              className="shrink-0 rounded-xl bg-cview-primary px-4 py-2.5 text-sm font-bold !text-white lg:flex lg:w-full lg:items-center lg:py-3"
            >
              An ninh & Hệ thống
            </Link>
          </nav>

          <div className="mt-5 hidden rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 lg:mt-8 lg:block">
            <div className="text-xs font-bold text-cview-accent">12 tin quá hạn SLA</div>
            <div className="mt-1 text-[11px] text-cview-dark/65">Chờ hơn 24 giờ, cần ưu tiên kiểm duyệt.</div>
          </div>
        </div>

        <div className="hidden text-xs text-cview-dark/50 lg:block">
          <p className="mb-1 font-bold tracking-wide text-cview-dark/65">PHẠM VI QUẢN TRỊ</p>
          <p>Toàn hệ thống</p>
          <p>Múi giờ: UTC+7</p>
        </div>
      </aside>

      {/* NỘI DUNG CHÍNH */}
      <main className="min-w-0 px-4 py-6 sm:px-6 lg:ml-64 lg:px-8 lg:py-8">
        <div className="mx-auto max-w-[1440px]">
          {/* Header */}
          <header className="mb-7 flex flex-col gap-4 border-b border-cview-dark/10 pb-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.12em] text-cview-primary">
                Quản trị CView <span className="text-cview-dark/40">/ An ninh & Hệ thống</span>
              </div>
              <div className="mt-1 text-xs text-cview-dark/50">
                {lastUpdated
                  ? `Tải dữ liệu lúc ${lastUpdated.toLocaleString('vi-VN')}`
                  : `Cập nhật mẫu: ${securityData.header.lastUpdated}`}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-cview-dark/10 bg-white px-4 py-2 text-xs font-semibold text-cview-dark/70">
                Toàn hệ thống
              </span>
              <span className="rounded-full bg-cview-mint px-4 py-2 text-xs font-bold text-cview-primary">
                {user?.username || 'Quản trị viên'}
              </span>
            </div>
          </header>

          {/* Title & Actions */}
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">An ninh & Hệ thống</h2>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={fetchSecurityMetrics}
                disabled={loadingData}
                className="rounded-xl border border-cview-dark/10 bg-white px-4 py-2.5 text-xs font-bold text-cview-dark transition hover:border-cview-primary/30 hover:bg-cview-mint/40 disabled:opacity-60"
              >
                {loadingData ? 'Đang làm mới...' : 'Làm mới dữ liệu'}
              </button>
              <button
                type="button"
                onClick={handleExport}
                className="rounded-xl bg-cview-dark px-4 py-2.5 text-xs font-bold text-white transition hover:bg-cview-dark/90"
              >
                Xuất báo cáo
              </button>
            </div>
          </div>

          {/* Banner trạng thái dữ liệu */}
          {errorMessage && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {isUsingMockData && (
            <div className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm font-semibold text-amber-900">
              Dữ liệu mẫu — thao tác chặn IP và xử lý sự cố chỉ mô phỏng trên trang này, không thay đổi hệ thống thật.
            </div>
          )}

          {/* 1. KHỐI 4 STAT CARDS TRÊN CÙNG */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Phiên đang hoạt động</div>
              <div className="text-3xl font-extrabold text-cview-dark">
                {Number(securityData.topCards.activeSessions).toLocaleString('vi-VN')}
              </div>
            </div>

            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đăng nhập thành công</div>
              <div className="text-3xl font-extrabold text-cview-dark">
                {securityData.topCards.loginSuccessRate.toString().replace('.', ',')}%
              </div>
            </div>

            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Độ trễ API trung bình</div>
              <div className="text-3xl font-extrabold text-cview-dark">{securityData.topCards.avgLatencyMs} ms</div>
            </div>

            <div className="rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-accent">Lỗi {getIncidentSeverityLabel('CRITICAL').toLowerCase()}</div>
              <div className="text-3xl font-extrabold text-cview-accent">
                {String(securityData.topCards.criticalErrors).padStart(2, '0')}
              </div>
            </div>
          </div>

          {/* 2. KHỐI GIỮA: PHIÊN HOẠT ĐỘNG & THỜI GIAN PHẢN HỒI API */}
          <div className="mb-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Thẻ Phiên hoạt động & đăng nhập */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Phiên hoạt động & đăng nhập</h3>

              <div className="mb-3 grid grid-cols-2 gap-4 rounded-2xl bg-cview-background p-4">
                <div>
                  <div className="text-2xl font-extrabold text-cview-dark">
                    {securityData.sessionAndLogin.authenticatedCount.toLocaleString('vi-VN')}
                  </div>
                  <div className="mt-0.5 text-xs font-medium text-cview-dark/60">Đã đăng nhập</div>
                </div>
                <div>
                  <div className="text-2xl font-extrabold text-cview-dark">
                    {securityData.sessionAndLogin.anonymousCount.toLocaleString('vi-VN')}
                  </div>
                  <div className="mt-0.5 text-xs font-medium text-cview-dark/60">Ẩn danh</div>
                </div>
              </div>

              <p className="mb-4 text-[11px] text-cview-dark/55">
                Chỉ tính các phiên còn hiệu lực (bao gồm phiên khách truy cập ẩn danh).
              </p>

              {/* Stacked Progress Bar */}
              <div className="mb-5 flex h-3 w-full overflow-hidden rounded-full bg-cview-dark/10">
                {securityData.sessionAndLogin.breakdown.map((item) => (
                  <div
                    key={item.type}
                    className={`h-full ${item.color}`}
                    style={{ width: `${item.percent}%` }}
                    title={`${getSecurityEventLabel(item.type)}: ${item.percent}%`}
                  />
                ))}
              </div>

              {/* Chi tiết sự kiện đăng nhập */}
              <div className="space-y-2.5 text-xs">
                {securityData.sessionAndLogin.breakdown.map((item) => (
                  <div key={item.type} className="grid grid-cols-3 items-center">
                    <span
                      className={`font-mono font-bold ${
                        item.type === 'LOGIN_SUCCESS'
                          ? 'text-cview-primary'
                          : item.type === 'LOGIN_FAILED'
                            ? 'text-amber-700'
                            : 'text-cview-accent'
                      }`}
                    >
                      {getSecurityEventLabel(item.type)}
                    </span>
                    <span className="text-right font-extrabold text-cview-dark">
                      {item.count.toLocaleString('vi-VN')}
                    </span>
                    <span className="text-right font-bold text-cview-dark/60">
                      {item.percent.toString().replace('.', ',')}%
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Thẻ Thời gian phản hồi API (Biểu đồ đường SVG) */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-2 text-lg font-extrabold text-cview-dark">Thời gian phản hồi API</h3>
              <div className="mb-4 flex items-baseline gap-2">
                <span className="text-2xl font-extrabold text-cview-primary">
                  {securityData.apiLatency.avgMs} ms
                </span>
                <span className="text-sm font-bold text-cview-dark/40">·</span>
                <span className="text-xl font-extrabold text-cview-primary">
                  P95 {securityData.apiLatency.p95Ms} ms
                </span>
              </div>

              <div className="w-full overflow-x-auto">
                <svg
                  viewBox={`0 0 ${chartGeometry.width} ${chartGeometry.height + 24}`}
                  className="h-48 w-full min-w-[380px]"
                  role="img"
                  aria-label="Biểu đồ thời gian phản hồi API trong 24 giờ"
                >
                  {/* Đường lưới ngang */}
                  {[0, 100, 200, 300].map((tick) => {
                    const y =
                      chartGeometry.height -
                      24 -
                      (tick / 300) * (chartGeometry.height - 48)
                    return (
                      <g key={tick}>
                        <line
                          x1={28}
                          y1={y}
                          x2={chartGeometry.width - 28}
                          y2={y}
                          stroke="currentColor"
                          className="text-cview-dark/10"
                          strokeWidth="1"
                        />
                        <text
                          x={20}
                          y={y + 3}
                          textAnchor="end"
                          className="fill-cview-dark/45 text-[9px] font-medium"
                        >
                          {tick}
                        </text>
                      </g>
                    )
                  })}

                  {/* Đường nối dữ liệu */}
                  <polyline
                    fill="none"
                    stroke="currentColor"
                    className="text-cview-primary"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={chartGeometry.polylinePoints}
                  />

                  {/* Các điểm dữ liệu & nhãn */}
                  {chartGeometry.coords.map((pt) => (
                    <g key={pt.time}>
                      <circle
                        cx={pt.x}
                        cy={pt.y}
                        r="4"
                        className="fill-cview-primary stroke-white"
                        strokeWidth="1.5"
                      />
                      <text
                        x={pt.x}
                        y={pt.y - 8}
                        textAnchor="middle"
                        className="fill-cview-dark text-[9px] font-bold"
                      >
                        {pt.ms}
                      </text>
                      <text
                        x={pt.x}
                        y={chartGeometry.height + 10}
                        textAnchor="middle"
                        className="fill-cview-dark/50 text-[9px] font-medium"
                      >
                        {pt.time}
                      </text>
                    </g>
                  ))}
                </svg>
              </div>
            </div>
          </div>

          {/* 3. KHỐI ĐĂNG NHẬP BẤT THƯỜNG & ĐỘ TRỄ THEO ĐƯỜNG DẪN API */}
          <div className="mb-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Đăng nhập bất thường */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-lg font-extrabold text-cview-dark">Đăng nhập bất thường</h3>
                <span className="text-[11px] font-semibold text-cview-dark/50">≥ 20 lần thất bại / IP</span>
              </div>

              <div className="space-y-3">
                {securityData.suspiciousIps.map((item) => (
                  <div
                    key={item.ip}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-cview-accent/15 bg-cview-accent/5 px-4 py-3 text-xs"
                  >
                    <div>
                      <span className="font-mono font-bold text-cview-dark">{item.ip}</span>
                      <span className="ml-2 text-[11px] text-cview-dark/50">· {item.lastAttempt}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-bold text-cview-accent">{item.failedCount} lần thất bại</span>
                      <button
                        type="button"
                        onClick={() => handleToggleBlockIp(item.ip)}
                        disabled={!isUsingMockData}
                        title={isUsingMockData ? 'Chỉ mô phỏng trên dữ liệu mẫu' : 'API chặn IP chưa được tích hợp'}
                        className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition disabled:cursor-not-allowed disabled:opacity-50 ${
                          item.blocked
                            ? 'bg-cview-dark text-white'
                            : 'bg-white text-cview-accent border border-cview-accent/25 hover:bg-cview-accent hover:text-white'
                        }`}
                      >
                        {item.blocked ? 'Mô phỏng: đã chặn' : 'Mô phỏng chặn IP'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Độ trễ theo đường dẫn API */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Độ trễ theo đường dẫn API</h3>
              <div className="space-y-3">
                {securityData.endpointLatencies.map((ep) => (
                  <div
                    key={`${ep.method}-${ep.path}`}
                    className="flex items-center justify-between rounded-xl bg-cview-background px-4 py-3 text-xs"
                  >
                    <div className="font-mono font-semibold text-cview-dark">
                      <span className="mr-2 font-bold text-cview-primary">{ep.method}</span>
                      <span>{ep.path}</span>
                    </div>
                    <span
                      className={`font-bold ${
                        ep.ms >= 400 ? 'text-amber-700' : 'text-cview-primary'
                      }`}
                    >
                      {ep.ms} ms
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* 4. BẢNG MỨC ĐỘ LỖI THEO PHÂN HỆ */}
          <section className="mb-6 rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Mức độ lỗi theo phân hệ</h3>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[600px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-4">Phân hệ / dịch vụ</th>
                    <th className="py-3 px-4">Cảnh báo</th>
                    <th className="py-3 px-4">Lỗi</th>
                    <th className="py-3 px-4 text-cview-accent">Nghiêm trọng</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {securityData.serviceErrors.map((row) => (
                    <tr key={row.service} className="transition-colors hover:bg-cview-mint/20">
                      <td className="py-3.5 px-4 font-mono font-bold text-cview-dark">{getServiceLabel(row.service)}</td>
                      <td className="py-3.5 px-4 font-semibold text-cview-dark">{row.warning}</td>
                      <td className="py-3.5 px-4 font-semibold text-cview-dark">{row.error}</td>
                      <td
                        className={`py-3.5 px-4 font-bold ${
                          row.critical > 0 ? 'text-cview-accent' : 'text-cview-dark/50'
                        }`}
                      >
                        {row.critical}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="bg-cview-mint/45 font-extrabold text-cview-dark">
                    <td className="rounded-l-xl py-3 px-4">Tổng</td>
                    <td className="py-3 px-4">{errorTotals.warning}</td>
                    <td className="py-3 px-4">{errorTotals.error}</td>
                    <td className="rounded-r-xl py-3 px-4 text-cview-accent">{errorTotals.critical}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </section>

          {/* 5. BẢNG NHẬT KÝ SỰ CỐ MỚI NHẤT */}
          <section className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Nhật ký sự cố mới nhất</h3>

            {/* Thanh bộ lọc sự cố */}
            <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <select
                aria-label="Lọc theo phân hệ"
                value={serviceFilter}
                onChange={(e) => setServiceFilter(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Phân hệ: Tất cả</option>
                <option value="AUTH_SERVICE">{getServiceLabel('AUTH_SERVICE')}</option>
                <option value="CV_PARSER">{getServiceLabel('CV_PARSER')}</option>
                <option value="MATCHING_ENGINE">{getServiceLabel('MATCHING_ENGINE')}</option>
                <option value="JOB_MODERATION">{getServiceLabel('JOB_MODERATION')}</option>
              </select>

              <select
                aria-label="Lọc theo mức độ"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Mức độ: Tất cả</option>
                <option value="CRITICAL">{getIncidentSeverityLabel('CRITICAL')}</option>
                <option value="ERROR">{getIncidentSeverityLabel('ERROR')}</option>
                <option value="WARNING">{getIncidentSeverityLabel('WARNING')}</option>
              </select>

              <input
                type="text"
                aria-label="Tìm trong nhật ký sự cố"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm mã lỗi / mã theo dõi..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />

              <select
                aria-label="Sắp xếp nhật ký sự cố"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="NEWEST">Mới nhất trước</option>
                <option value="OLDEST">Cũ nhất trước</option>
              </select>
            </div>

            {/* Bảng log sự cố */}
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-3">Thời gian</th>
                    <th className="py-3 px-3">Mức độ</th>
                    <th className="py-3 px-3">Phân hệ</th>
                    <th className="py-3 px-3">Mã lỗi</th>
                    <th className="py-3 px-3">Thông báo</th>
                    <th className="py-3 px-3 text-center">Chi tiết</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {filteredIncidents.length > 0 ? (
                    filteredIncidents.map((item) => (
                      <tr
                        key={item.id}
                        className={`transition-colors ${
                          item.resolved
                            ? 'bg-cview-background/50 opacity-60'
                            : item.severity === 'CRITICAL'
                              ? 'bg-cview-accent/5 hover:bg-cview-accent/10'
                              : 'hover:bg-cview-mint/20'
                        }`}
                      >
                        <td className="py-3.5 px-3 font-medium text-cview-dark/75">
                          <div>{item.time}</div>
                          <div className="text-[11px] text-cview-dark/45">{item.date}</div>
                        </td>
                        <td className="py-3.5 px-3">
                          <span
                            className={`font-extrabold ${
                              item.severity === 'CRITICAL' || item.severity === 'ERROR'
                                ? 'text-cview-accent'
                                : 'text-amber-700'
                            }`}
                          >
                            {getIncidentSeverityLabel(item.severity)}
                          </span>
                        </td>
                        <td className="py-3.5 px-3 font-mono font-semibold text-cview-dark">
                          {getServiceLabel(item.service)}
                        </td>
                        <td className="py-3.5 px-3 font-mono font-semibold text-cview-dark/80">
                          {item.errorCode}
                        </td>
                        <td className="py-3.5 px-3 text-cview-dark/80">
                          <span>{item.message}</span>
                          {item.resolved && (
                            <span className="ml-2 rounded-full bg-cview-mint px-2 py-0.5 text-[10px] font-bold text-cview-primary">
                              {isUsingMockData ? 'Đã mô phỏng' : 'Đã xử lý'}
                            </span>
                          )}
                        </td>
                        <td className="py-3.5 px-3 text-center">
                          <button
                            type="button"
                            onClick={() => setSelectedIncident(item)}
                            className="rounded-full bg-cview-mint/70 px-3.5 py-1.5 text-[11px] font-bold text-cview-primary transition hover:bg-cview-primary hover:text-white"
                          >
                            Xem dấu vết lỗi →
                          </button>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-cview-dark/50">
                        Không tìm thấy sự cố nào khớp với bộ lọc hiện tại.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>

      <IncidentDetailModal
        incident={selectedIncident}
        onClose={() => setSelectedIncident(null)}
        onResolve={isUsingMockData ? handleResolveIncident : undefined}
        isUsingMockData={isUsingMockData}
      />
    </div>
  )
}