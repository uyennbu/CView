import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import IncidentDetailModal from '../components/admin/IncidentDetailModal'
import AdminPageHeader from '../components/admin/AdminPageHeader'
import { exportWorkbookToExcel } from '../utils/excelExport'
import { getIncidentSeverityLabel, getRoleLabel, getSecurityEventLabel, getServiceLabel } from '../utils/statusLabels'

const emptySecurityData = {
  header: { lastUpdated: '' },
  topCards: {
    activeSessions: 0,
    loginSuccessRate: 0,
    avgLatencyMs: 0,
    criticalErrors: 0,
  },
  sessionAndLogin: {
    authenticatedCount: 0,
    anonymousCount: 0,
    breakdown: [],
  },
  apiLatency: { avgMs: 0, p95Ms: 0, timeline: [] },
  suspiciousIps: [],
  endpointLatencies: [],
  serviceErrors: [],
  incidentLogs: [],
  activityLogs: [],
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
      lastUpdated: header.lastUpdated ?? '',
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
    activityLogs: rows(source.activityLogs).map((item, index) => ({
      id: String(item.id ?? `activity-${index + 1}`),
      time: String(item.time ?? '—'),
      date: String(item.date ?? '—'),
      username: String(item.username ?? 'Hệ thống'),
      actionType: String(item.actionType ?? '—'),
      targetEntity: String(item.targetEntity ?? '—'),
      targetId: String(item.targetId ?? '—'),
      method: String(item.method ?? '—'),
      path: String(item.path ?? '—'),
      statusCode: item.statusCode !== null && item.statusCode !== undefined ? toFiniteNumber(item.statusCode) : null,
      durationMs: item.durationMs !== null && item.durationMs !== undefined ? toFiniteNumber(item.durationMs) : null,
    })),
  }
}

export default function AdminSecurityPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')

  const [securityData, setSecurityData] = useState(emptySecurityData)
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [lastUpdated, setLastUpdated] = useState(null)

  // States bộ lọc Nhật ký sự cố
  const [serviceFilter, setServiceFilter] = useState('ALL')
  const [severityFilter, setSeverityFilter] = useState('ALL')
  const [searchQuery, setSearchQuery] = useState('')
  const [sortOrder, setSortOrder] = useState('NEWEST')
  const [incidentPage, setIncidentPage] = useState(1)
  const incidentPageSize = 10

  // States bộ lọc & phân trang Log hệ thống
  const [activityActionFilter, setActivityActionFilter] = useState('ALL')
  const [activitySearch, setActivitySearch] = useState('')
  const [activityPage, setActivityPage] = useState(1)
  const activityPageSize = 10

  // States sắp xếp & phân trang Độ trễ theo đường dẫn API
  const [endpointSortOrder, setEndpointSortOrder] = useState('DESC')
  const [endpointPage, setEndpointPage] = useState(1)
  const endpointPageSize = 5

  // State Modal Stack Trace
  const [selectedIncident, setSelectedIncident] = useState(null)

  const fetchSecurityMetrics = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const res = await apiRequest('/statistics/admin/security')
      if (isRecord(res) && isRecord(res.topCards)) {
        setSecurityData(normalizeSecurityData(res))
        setLastUpdated(new Date())
      } else {
        throw new Error('Dữ liệu giám sát không hợp lệ.')
      }
    } catch (err) {
      setSecurityData(emptySecurityData)
      setLastUpdated(null)
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMessage(err?.message || 'Không thể kết nối máy chủ giám sát.')
      }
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

  const incidentTotalPages = Math.max(1, Math.ceil(filteredIncidents.length / incidentPageSize))
  const safeIncidentPage = Math.max(1, Math.min(incidentPage, incidentTotalPages))
  const paginatedIncidents = filteredIncidents.slice(
    (safeIncidentPage - 1) * incidentPageSize,
    safeIncidentPage * incidentPageSize
  )

  const filteredActivities = useMemo(() => {
    const q = activitySearch.trim().toLowerCase()
    return (Array.isArray(securityData.activityLogs) ? securityData.activityLogs : []).filter((item) => {
      const matchAction = activityActionFilter === 'ALL' || item.actionType === activityActionFilter
      const matchQuery =
        !q ||
        String(item.username ?? '').toLowerCase().includes(q) ||
        String(item.path ?? '').toLowerCase().includes(q) ||
        String(item.actionType ?? '').toLowerCase().includes(q) ||
        String(item.targetId ?? '').toLowerCase().includes(q)
      return matchAction && matchQuery
    })
  }, [securityData.activityLogs, activityActionFilter, activitySearch])

  const activityTotalPages = Math.max(1, Math.ceil(filteredActivities.length / activityPageSize))
  const safeActivityPage = Math.max(1, Math.min(activityPage, activityTotalPages))
  const paginatedActivities = filteredActivities.slice(
    (safeActivityPage - 1) * activityPageSize,
    safeActivityPage * activityPageSize
  )

  const handleExport = () => {
    const overviewRows = [
      ['Chỉ số', 'Giá trị'],
      ['Phiên hoạt động', securityData.topCards.activeSessions],
      ['Tỷ lệ đăng nhập thành công (%)', securityData.topCards.loginSuccessRate],
      ['Độ trễ API trung bình (ms)', securityData.topCards.avgLatencyMs],
      ['Số lỗi nghiêm trọng', securityData.topCards.criticalErrors],
    ]

    const latencyRows = [
      ['Phương thức', 'Đường dẫn API', 'Độ trễ trung bình (ms)'],
      ...(Array.isArray(securityData.endpointLatencies) ? securityData.endpointLatencies : []).map((item) => [
        item.method,
        item.path,
        item.ms,
      ]),
    ]

    const serviceErrorRows = [
      ['Phân hệ / dịch vụ', 'Cảnh báo', 'Lỗi', 'Nghiêm trọng'],
      ...(Array.isArray(securityData.serviceErrors) ? securityData.serviceErrors : []).map((row) => [
        getServiceLabel(row.service),
        row.warning,
        row.error,
        row.critical,
      ]),
    ]

    const incidentRows = [
      ['Mã sự cố', 'Ngày', 'Giờ', 'Mức độ', 'Phân hệ', 'Mã lỗi', 'Nội dung'],
      ...filteredIncidents.map((item) => [
        item.id,
        item.date,
        item.time,
        getIncidentSeverityLabel(item.severity),
        getServiceLabel(item.service),
        item.errorCode,
        item.message,
      ]),
    ]

    const activityRows = [
      ['Ngày', 'Giờ', 'Tài khoản', 'Hành động', 'Đối tượng', 'Mã đối tượng', 'Phương thức', 'Đường dẫn API', 'Trạng thái HTTP', 'Độ trễ (ms)'],
      ...filteredActivities.map((item) => [
        item.date,
        item.time,
        item.username,
        item.actionType,
        item.targetEntity,
        item.targetId,
        item.method,
        item.path,
        item.statusCode ?? '',
        item.durationMs ?? '',
      ]),
    ]

    const suspiciousIpRows = [
      ['Địa chỉ IP', 'Số lần thất bại', 'Lần thử cuối', 'Trạng thái'],
      ...(Array.isArray(securityData.suspiciousIps) ? securityData.suspiciousIps : []).map((item) => [
        item.ip,
        item.failedCount,
        item.lastAttempt,
        item.blocked ? 'Đã chặn' : 'Chưa chặn',
      ]),
    ]

    exportWorkbookToExcel(
      [
        { name: 'Tổng quan', rows: overviewRows },
        { name: 'Độ trễ API', rows: latencyRows },
        { name: 'Lỗi theo phân hệ', rows: serviceErrorRows },
        { name: 'Sự cố hệ thống', rows: incidentRows },
        { name: 'Nhật ký hoạt động', rows: activityRows },
        { name: 'IP bất thường', rows: suspiciousIpRows },
      ],
      'cview-security-report.xlsx'
    )
    setToastMessage('Đã xuất báo cáo Excel (.xlsx) với đầy đủ các sheet dữ liệu.')
  }

  const sortedEndpointLatencies = useMemo(() => {
    const items = Array.isArray(securityData.endpointLatencies) ? [...securityData.endpointLatencies] : []
    items.sort((a, b) => (endpointSortOrder === 'ASC' ? a.ms - b.ms : b.ms - a.ms))
    return items
  }, [securityData.endpointLatencies, endpointSortOrder])

  const endpointTotalPages = Math.max(1, Math.ceil(sortedEndpointLatencies.length / endpointPageSize))
  const safeEndpointPage = Math.max(1, Math.min(endpointPage, endpointTotalPages))
  const paginatedEndpointLatencies = sortedEndpointLatencies.slice(
    (safeEndpointPage - 1) * endpointPageSize,
    safeEndpointPage * endpointPageSize
  )

  // Tính tọa độ biểu đồ đường SVG cho Latency
  const chartGeometry = useMemo(() => {
    const points = Array.isArray(securityData.apiLatency?.timeline)
      ? securityData.apiLatency.timeline.filter(isRecord)
      : []
    const width = 520
    const height = 160
    const padX = 44
    const padY = 24
    const rawMax = Math.max(300, ...points.map((pt) => Number(pt.ms || 0)))
    const maxVal =
      rawMax <= 500
        ? Math.ceil(rawMax / 100) * 100
        : Math.ceil(rawMax / 1000) * 1000
    const yTicks = [
      0,
      Math.round(maxVal / 3),
      Math.round((maxVal * 2) / 3),
      maxVal,
    ]

    const coords = points.map((pt, idx) => {
      const val = Number(pt.ms || 0)
      const x =
        points.length === 1
          ? width / 2
          : padX + (idx * (width - padX * 2)) / (points.length - 1)
      const y = height - padY - (val / maxVal) * (height - padY * 2)
      return { ...pt, ms: val, x, y }
    })

    const polylinePoints = coords.map((c) => `${c.x},${c.y}`).join(' ')
    return { width, height, padX, padY, maxVal, yTicks, coords, polylinePoints }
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

          {securityData.topCards.criticalErrors > 0 && (
            <div className="mt-5 hidden rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 lg:mt-8 lg:block">
              <div className="text-xs font-bold text-cview-accent">
                {securityData.topCards.criticalErrors} lỗi nghiêm trọng
              </div>
              <div className="mt-1 text-[11px] text-cview-dark/65">
                Phát hiện trong 30 ngày gần đây, cần kiểm tra nhật ký sự cố.
              </div>
            </div>
          )}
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
          <AdminPageHeader
            section="An ninh & Hệ thống"
            lastUpdated={lastUpdated}
            onRefresh={fetchSecurityMetrics}
            loading={loadingData}
            username={user?.username}
          />

          {/* Title & Actions */}
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">An ninh & Hệ thống</h2>
            <div className="flex flex-wrap gap-2">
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
                {Number(securityData.topCards.criticalErrors).toLocaleString('vi-VN')}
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
                      className={`font-mono font-bold ${item.type === 'LOGIN_SUCCESS'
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

              {chartGeometry.coords.length > 0 ? (
                <div className="w-full overflow-x-auto">
                  <svg
                    viewBox={`0 0 ${chartGeometry.width} ${chartGeometry.height + 24}`}
                    className="h-48 w-full min-w-[380px]"
                    role="img"
                    aria-label="Biểu đồ thời gian phản hồi API trong 30 ngày"
                  >
                    {/* Đường lưới ngang */}
                    {chartGeometry.yTicks.map((tick) => {
                      const y =
                        chartGeometry.height -
                        chartGeometry.padY -
                        (tick / chartGeometry.maxVal) * (chartGeometry.height - chartGeometry.padY * 2)
                      return (
                        <g key={tick}>
                          <line
                            x1={chartGeometry.padX}
                            y1={y}
                            x2={chartGeometry.width - 16}
                            y2={y}
                            stroke="currentColor"
                            className="text-cview-dark/10"
                            strokeWidth="1"
                          />
                          <text
                            x={chartGeometry.padX - 8}
                            y={y + 3}
                            textAnchor="end"
                            className="fill-cview-dark/45 text-[9px] font-medium"
                          >
                            {tick.toLocaleString('vi-VN')}
                          </text>
                        </g>
                      )
                    })}

                    {/* Đường nối dữ liệu */}
                    {chartGeometry.coords.length > 1 && (
                      <polyline
                        fill="none"
                        stroke="currentColor"
                        className="text-cview-primary"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        points={chartGeometry.polylinePoints}
                      />
                    )}

                    {/* Các điểm dữ liệu & nhãn */}
                    {chartGeometry.coords.map((pt, idx) => (
                      <g key={`${pt.time}-${idx}`}>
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
              ) : (
                <div className="flex h-44 items-center justify-center rounded-xl border border-dashed border-cview-dark/15 text-xs text-cview-dark/50">
                  Chưa có dữ liệu thời gian phản hồi trong 30 ngày qua.
                </div>
              )}
            </div>
          </div>

          {/* 3. KHỐI ĐĂNG NHẬP BẤT THƯỜNG & ĐỘ TRỄ THEO ĐƯỜNG DẪN API */}
          <div className="mb-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Đăng nhập bất thường */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-lg font-extrabold text-cview-dark">Đăng nhập bất thường</h3>
                <span className="text-[11px] font-semibold text-cview-dark/50">≥ 3 lần thất bại / IP</span>
              </div>

              <div className="space-y-3">
                {securityData.suspiciousIps.length > 0 ? (
                  securityData.suspiciousIps.map((item) => (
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
                        {item.blocked && (
                          <span className="rounded-lg bg-cview-dark px-2.5 py-1 text-[11px] font-bold text-white">
                            Đã chặn
                          </span>
                        )}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-xl border border-dashed border-cview-dark/15 p-5 text-center text-xs text-cview-dark/50">
                    Không ghi nhận IP đăng nhập thất bại bất thường trong 24 giờ qua.
                  </div>
                )}
              </div>
            </div>

            {/* Độ trễ theo đường dẫn API */}
            <div className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <div>
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-lg font-extrabold text-cview-dark">
                    Độ trễ theo đường dẫn API ({sortedEndpointLatencies.length})
                  </h3>
                  <select
                    aria-label="Sắp xếp theo độ trễ API"
                    value={endpointSortOrder}
                    onChange={(e) => {
                      setEndpointSortOrder(e.target.value)
                      setEndpointPage(1)
                    }}
                    className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-1.5 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
                  >
                    <option value="DESC">Độ trễ: Cao → Thấp</option>
                    <option value="ASC">Độ trễ: Thấp → Cao</option>
                  </select>
                </div>
                <div className="space-y-3">
                  {paginatedEndpointLatencies.length > 0 ? (
                    paginatedEndpointLatencies.map((ep, idx) => (
                      <div
                        key={`${ep.method}-${ep.path}-${idx}`}
                        className="flex items-center justify-between rounded-xl bg-cview-background px-4 py-3 text-xs"
                      >
                        <div className="font-mono font-semibold text-cview-dark">
                          <span className="mr-2 font-bold text-cview-primary">{ep.method}</span>
                          <span>{ep.path}</span>
                        </div>
                        <span
                          className={`font-bold whitespace-nowrap ${ep.ms >= 400 ? 'text-amber-700' : 'text-cview-primary'
                            }`}
                        >
                          {ep.ms} ms
                        </span>
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-dashed border-cview-dark/15 p-5 text-center text-xs text-cview-dark/50">
                      Chưa có dữ liệu độ trễ API.
                    </div>
                  )}
                </div>
              </div>

              {sortedEndpointLatencies.length > endpointPageSize && (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-cview-dark/10 pt-3 text-xs text-cview-dark/65">
                  <span>
                    Trang {safeEndpointPage} / {endpointTotalPages}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setEndpointPage(Math.max(1, safeEndpointPage - 1))}
                      disabled={safeEndpointPage <= 1}
                      className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                    >
                      Trước
                    </button>
                    <button
                      type="button"
                      onClick={() => setEndpointPage(Math.min(endpointTotalPages, safeEndpointPage + 1))}
                      disabled={safeEndpointPage >= endpointTotalPages}
                      className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                    >
                      Sau
                    </button>
                  </div>
                </div>
              )}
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
                  {securityData.serviceErrors.length > 0 ? (
                    securityData.serviceErrors.map((row) => (
                      <tr key={row.service} className="transition-colors hover:bg-cview-mint/20">
                        <td className="py-3.5 px-4 font-mono font-bold text-cview-dark">{getServiceLabel(row.service)}</td>
                        <td className="py-3.5 px-4 font-semibold text-cview-dark">{row.warning}</td>
                        <td className="py-3.5 px-4 font-semibold text-cview-dark">{row.error}</td>
                        <td
                          className={`py-3.5 px-4 font-bold ${row.critical > 0 ? 'text-cview-accent' : 'text-cview-dark/50'
                            }`}
                        >
                          {row.critical}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-cview-dark/50">
                        Chưa ghi nhận lỗi hệ thống nào trong 30 ngày gần đây.
                      </td>
                    </tr>
                  )}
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
                onChange={(e) => {
                  setServiceFilter(e.target.value)
                  setIncidentPage(1)
                }}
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
                onChange={(e) => {
                  setSeverityFilter(e.target.value)
                  setIncidentPage(1)
                }}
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
                onChange={(e) => {
                  setSearchQuery(e.target.value)
                  setIncidentPage(1)
                }}
                placeholder="Tìm mã lỗi / mã theo dõi..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />

              <select
                aria-label="Sắp xếp nhật ký sự cố"
                value={sortOrder}
                onChange={(e) => {
                  setSortOrder(e.target.value)
                  setIncidentPage(1)
                }}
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
                  {paginatedIncidents.length > 0 ? (
                    paginatedIncidents.map((item) => (
                      <tr
                        key={item.id}
                        className={`transition-colors ${item.resolved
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
                            className={`font-extrabold ${item.severity === 'CRITICAL' || item.severity === 'ERROR'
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
                              Đã xử lý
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

            {/* Phân trang bảng sự cố */}
            {filteredIncidents.length > 0 && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-cview-dark/10 pt-4 text-xs text-cview-dark/65">
                <span>
                  Hiển thị {(safeIncidentPage - 1) * incidentPageSize + 1}–
                  {Math.min(safeIncidentPage * incidentPageSize, filteredIncidents.length)} / {filteredIncidents.length} sự cố
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setIncidentPage(Math.max(1, safeIncidentPage - 1))}
                    disabled={safeIncidentPage <= 1}
                    className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                  >
                    Trước
                  </button>
                  <span className="font-bold text-cview-dark">
                    Trang {safeIncidentPage} / {incidentTotalPages}
                  </span>
                  <button
                    type="button"
                    onClick={() => setIncidentPage(Math.min(incidentTotalPages, safeIncidentPage + 1))}
                    disabled={safeIncidentPage >= incidentTotalPages}
                    className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </section>

          {/* 6. BẢNG LOG HOẠT ĐỘNG HỆ THỐNG */}
          <section className="mt-6 rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-extrabold text-cview-dark">Nhật ký hoạt động hệ thống</h3>
                <p className="text-xs text-cview-dark/50">
                  Lịch sử thao tác API và hành vi người dùng được ghi nhận tự động
                </p>
              </div>
            </div>

            <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <select
                aria-label="Lọc theo hành động hệ thống"
                value={activityActionFilter}
                onChange={(e) => {
                  setActivityActionFilter(e.target.value)
                  setActivityPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Hành động: Tất cả</option>
                <option value="SEARCH_JOB">Tìm kiếm việc làm (SEARCH_JOB)</option>
                <option value="VIEW_JOB">Xem chi tiết việc làm (VIEW_JOB)</option>
                <option value="SAVE_JOB">Lưu việc làm (SAVE_JOB)</option>
                <option value="APPLY_JOB">Ứng tuyển (APPLY_JOB)</option>
                <option value="UPLOAD_RESUME">Tải lên CV (UPLOAD_RESUME)</option>
                <option value="ANALYZE_CV">Phân tích CV (ANALYZE_CV)</option>
                <option value="CREATE_JOB_POST">Đăng tin tuyển dụng (CREATE_JOB_POST)</option>
                <option value="APPROVE_JOB_POST">Kiểm duyệt tin (APPROVE_JOB_POST)</option>
              </select>

              <input
                type="text"
                aria-label="Tìm trong log hệ thống"
                value={activitySearch}
                onChange={(e) => {
                  setActivitySearch(e.target.value)
                  setActivityPage(1)
                }}
                placeholder="Tìm tài khoản, đường dẫn API, mã đối tượng..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-3">Thời gian</th>
                    <th className="py-3 px-3">Tài khoản</th>
                    <th className="py-3 px-3">Hành động</th>
                    <th className="py-3 px-3">Đối tượng</th>
                    <th className="py-3 px-3">Đường dẫn API</th>
                    <th className="py-3 px-3 text-right">Độ trễ / Trạng thái</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {paginatedActivities.length > 0 ? (
                    paginatedActivities.map((item) => (
                      <tr key={item.id} className="transition-colors hover:bg-cview-mint/20">
                        <td className="py-3 px-3 font-medium text-cview-dark/75 whitespace-nowrap">
                          <div>{item.time}</div>
                          <div className="text-[11px] text-cview-dark/45">{item.date}</div>
                        </td>
                        <td className="py-3 px-3 font-semibold text-cview-dark">
                          {item.username}
                        </td>
                        <td className="py-3 px-3">
                          <span className="inline-block whitespace-nowrap rounded-full bg-cview-mint px-2.5 py-0.5 text-[11px] font-bold text-cview-primary">
                            {item.actionType}
                          </span>
                        </td>
                        <td className="py-3 px-3 text-cview-dark/75">
                          <div className="font-semibold">{item.targetEntity}</div>
                          {item.targetId && item.targetId !== '—' && (
                            <div className="font-mono text-[10px] text-cview-dark/45 truncate max-w-[160px]" title={item.targetId}>
                              {item.targetId}
                            </div>
                          )}
                        </td>
                        <td className="py-3 px-3 font-mono text-[11px] text-cview-dark/80">
                          <span className="mr-1.5 font-bold text-cview-primary">{item.method}</span>
                          <span>{item.path}</span>
                        </td>
                        <td className="py-3 px-3 text-right whitespace-nowrap">
                          {item.durationMs !== null && (
                            <span className="font-bold text-cview-dark">{Math.round(item.durationMs)} ms</span>
                          )}
                          {item.statusCode !== null && (
                            <span className="ml-2 rounded-md bg-gray-100 px-1.5 py-0.5 text-[10px] font-bold text-gray-700">
                              {item.statusCode}
                            </span>
                          )}
                          {item.durationMs === null && item.statusCode === null && '—'}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-cview-dark/50">
                        Chưa ghi nhận nhật ký hoạt động nào khớp với bộ lọc.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {filteredActivities.length > 0 && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-cview-dark/10 pt-4 text-xs text-cview-dark/65">
                <span>
                  Hiển thị {(safeActivityPage - 1) * activityPageSize + 1}–
                  {Math.min(safeActivityPage * activityPageSize, filteredActivities.length)} / {filteredActivities.length} bản ghi
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setActivityPage(Math.max(1, safeActivityPage - 1))}
                    disabled={safeActivityPage <= 1}
                    className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                  >
                    Trước
                  </button>
                  <span className="font-bold text-cview-dark">
                    Trang {safeActivityPage} / {activityTotalPages}
                  </span>
                  <button
                    type="button"
                    onClick={() => setActivityPage(Math.min(activityTotalPages, safeActivityPage + 1))}
                    disabled={safeActivityPage >= activityTotalPages}
                    className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </section>
        </div>
      </main>

      <IncidentDetailModal
        incident={selectedIncident}
        onClose={() => setSelectedIncident(null)}
      />
    </div>
  )
}