import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getAdminStatistics,
  getPendingModerationJobs,
  moderateJobPost,
} from '../services/adminService'
import RejectJobModal from '../components/admin/RejectJobModal'
import AdminPageHeader from '../components/admin/AdminPageHeader'
import { getIncidentSeverityLabel, getJobStatusLabel, getRoleLabel } from '../utils/statusLabels'

function AccountGrowthChart({ series }) {
  const safeSeries = Array.isArray(series)
    ? series.filter((item) => item && typeof item === 'object')
    : []

  if (safeSeries.length === 0) {
    return (
      <div className="mb-4 flex h-36 items-center justify-center rounded-xl border border-dashed border-cview-dark/15 bg-cview-mint/20 text-xs text-cview-dark/50">
        Chưa có dữ liệu tăng trưởng trong khoảng thời gian này
      </div>
    )
  }

  const chartW = 460
  const chartH = 132
  const padL = 18
  const padR = 18
  const padT = 18
  const padB = 24
  const plotW = chartW - padL - padR
  const plotH = chartH - padT - padB
  const maxVal = Math.max(
    1,
    ...safeSeries.map((d) => Number(d.candidates || 0) + Number(d.recruiters || 0))
  )
  const barStep = plotW / safeSeries.length
  const barW = Math.max(10, Math.min(34, barStep * 0.48))
  const minLabelSpacing = 40
  const labelStep = Math.max(1, Math.ceil(minLabelSpacing / Math.max(1, barStep)))
  const lastIdx = safeSeries.length - 1

  const formatShortDate = (isoDate) => {
    if (typeof isoDate !== 'string' || !isoDate.includes('-')) return String(isoDate ?? '')
    const parts = isoDate.split('-')
    if (parts.length < 3) return isoDate
    return `${parts[2]}/${parts[1]}`
  }

  return (
    <div className="mb-4 rounded-xl border border-cview-dark/10 bg-cview-mint/20 p-3">
      <svg
        viewBox={`0 0 ${chartW} ${chartH}`}
        className="h-36 w-full overflow-visible"
        role="img"
        aria-label="Biểu đồ tăng trưởng tài khoản theo ngày"
      >
        <line
          x1={padL}
          y1={padT + plotH}
          x2={chartW - padR}
          y2={padT + plotH}
          stroke="#D1D5DB"
          strokeWidth="1"
        />
        {safeSeries.map((pt, idx) => {
          const cand = Number(pt.candidates || 0)
          const rec = Number(pt.recruiters || 0)
          const total = cand + rec
          const totalH = (total / maxVal) * plotH
          const candH = total > 0 ? (cand / total) * totalH : 0
          const recH = total > 0 ? totalH - candH : 0
          const x = padL + idx * barStep + (barStep - barW) / 2
          const candY = padT + plotH - candH
          const recY = candY - recH
          const dateLabel = formatShortDate(pt.date)
          const showLabel =
            idx === lastIdx ||
            (idx % labelStep === 0 && (lastIdx - idx) * barStep >= minLabelSpacing)

          return (
            <g key={pt.date || idx}>
              <title>{`${dateLabel}: ${cand} ứng viên, ${rec} nhà tuyển dụng`}</title>
              {cand > 0 && (
                <rect
                  x={x}
                  y={candY}
                  width={barW}
                  height={Math.max(3, candH)}
                  rx={rec > 0 ? 0 : 3}
                  fill="#1C4D2D"
                />
              )}
              {rec > 0 && (
                <rect
                  x={x}
                  y={recY}
                  width={barW}
                  height={Math.max(3, recH)}
                  rx="3"
                  fill="#EAB308"
                />
              )}
              {total > 0 && (
                <text
                  x={x + barW / 2}
                  y={padT + plotH - totalH - 4}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="700"
                  fill="#1A241E"
                >
                  {total}
                </text>
              )}
              {showLabel && (
                <text
                  x={x + barW / 2}
                  y={chartH - 6}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#6B7280"
                >
                  {dateLabel}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function TrendBadge({ diff = 0, changePct = 0 }) {
  const numDiff = Number(diff || 0)
  const numPct = Number(changePct || 0)
  if (numDiff > 0) {
    return (
      <span
        title="So với 30 ngày trước"
        className="inline-flex items-center gap-0.5 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-700"
      >
        ↑ +{Math.abs(numPct).toFixed(1)}%
      </span>
    )
  }
  if (numDiff < 0) {
    return (
      <span
        title="So với 30 ngày trước"
        className="inline-flex items-center gap-0.5 rounded-full bg-red-50 px-2 py-0.5 text-[11px] font-bold text-red-700"
      >
        ↓ -{Math.abs(numPct).toFixed(1)}%
      </span>
    )
  }
  return (
    <span
      title="So với 30 ngày trước"
      className="inline-flex items-center gap-0.5 rounded-full bg-gray-100 px-2 py-0.5 text-[11px] font-semibold text-gray-600"
    >
      → 0.0%
    </span>
  )
}

export default function AdminDashboardPage() {
  const location = useLocation()
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')

  const [summary, setSummary] = useState(null)
  const [pendingJobs, setPendingJobs] = useState([])
  const [totalPending, setTotalPending] = useState(0)
  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [totalPages, setTotalPages] = useState(1)
  const [skillPage, setSkillPage] = useState(1)
  const [suspiciousPage, setSuspiciousPage] = useState(1)
  const [incidentPage, setIncidentPage] = useState(1)
  const sectionPageSize = 5
  const [lastUpdated, setLastUpdated] = useState('')
  const [slaAnchorMs, setSlaAnchorMs] = useState(() => Date.now())
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [rejectTarget, setRejectTarget] = useState(null)
  const [submittingId, setSubmittingId] = useState(null)

  const fetchDashboard = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    setSlaAnchorMs(Date.now())
    const [statsResult, jobsResult] = await Promise.allSettled([
      getAdminStatistics(),
      getPendingModerationJobs(page, limit),
    ])

    const errors = []

    if (statsResult.status === 'fulfilled') {
      const payload = statsResult.value?.summary ?? statsResult.value ?? null
      setSummary(payload)
      setLastUpdated(new Date().toLocaleString('vi-VN'))
    } else {
      if (!statsResult.reason?.isSessionExpired && !statsResult.reason?.isServerError) {
        errors.push(statsResult.reason?.message || 'Không thể tải số liệu thống kê tổng quan.')
      }
    }

    if (jobsResult.status === 'fulfilled') {
      const res = jobsResult.value
      const items = Array.isArray(res?.items)
        ? res.items.filter((item) => item && typeof item === 'object' && !Array.isArray(item))
        : []
      const total = res?.total == null ? items.length : Number(res.total)
      const safeTotal = Number.isFinite(total) && total >= 0 ? total : items.length
      setPendingJobs(items)
      setTotalPending(safeTotal)
      setTotalPages(Math.max(1, Number(res?.total_pages) || Math.ceil(safeTotal / limit) || 1))
    } else {
      setPendingJobs([])
      setTotalPending(0)
      setTotalPages(1)
      errors.push(jobsResult.reason?.message || 'Không thể tải danh sách tin chờ duyệt.')
    }

    if (errors.length > 0) {
      setErrorMessage(errors.join(' '))
    }

    setLoadingData(false)
  }, [isAdmin, page, limit])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchDashboard()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchDashboard])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  useEffect(() => {
    if (!location.hash) return undefined
    const targetId = decodeURIComponent(location.hash.slice(1))
    const timer = setTimeout(() => {
      document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth' })
    }, 0)
    return () => clearTimeout(timer)
  }, [location.hash])

  const handleApprove = async (jobId) => {
    setSubmittingId(jobId)
    setErrorMessage('')
    try {
      await moderateJobPost(jobId, { approval_status: 'APPROVED' })
      setToastMessage('Đã duyệt tin tuyển dụng thành công!')
      await fetchDashboard()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể duyệt tin tuyển dụng. Vui lòng thử lại.')
    } finally {
      setSubmittingId(null)
    }
  }

  const handleRejectSubmit = async (jobId, rejectionReason) => {
    const reason = typeof rejectionReason === 'string' ? rejectionReason.trim() : ''
    if (!rejectTarget || !jobId || !reason) return
    setSubmittingId(jobId)
    setErrorMessage('')
    try {
      await moderateJobPost(jobId, {
        approval_status: 'REJECTED',
        rejection_reason: reason,
      })
      setToastMessage('Đã từ chối tin tuyển dụng!')
      setRejectTarget(null)
      await fetchDashboard()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể từ chối tin tuyển dụng. Vui lòng thử lại.')
    } finally {
      setSubmittingId(null)
    }
  }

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
          <h1 className="text-2xl font-extrabold text-cview-dark">
            Khu vực {getRoleLabel('ADMIN')}
          </h1>
          <p className="mt-2 text-sm text-cview-dark/65">
            {isAuthenticated
              ? 'Tài khoản hiện tại không có quyền truy cập khu vực quản trị.'
              : `Vui lòng đăng nhập bằng tài khoản có vai trò ${getRoleLabel('ADMIN')} để truy cập trang kiểm duyệt.`}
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

  const kpis = summary?.kpis || {}
  const overdueCount = summary?.sla_alert?.overdue_pending_jobs ?? 0
  const slaHours = summary?.sla_alert?.sla_threshold_hours ?? 24
  const usersKpi = kpis.users || {}
  const cvKpi = kpis.cv_analysis_30d || {}
  const jobSearchesKpi = kpis.job_searches_30d || {}
  const healthKpi = kpis.system_health_24h || {}
  const matchingQuality = summary?.matching_quality || {}
  const growth = summary?.account_growth || {}
  const skillGaps = summary?.skill_gaps || []
  const suspiciousLogins = summary?.anomalous_logins_24h || []
  const incidents = summary?.recent_incidents_24h || {}
  const incidentSummary = incidents.summary || {}
  const incidentItems = incidents.items || []
  const totalNewAccounts = (growth.total_new_candidates || 0) + (growth.total_new_recruiters || 0)

  return (
    <div className="min-h-screen bg-transparent font-sans text-cview-dark">
      {toastMessage && (
        <div role="status" className="fixed right-4 top-4 z-50 rounded-xl bg-cview-primary px-5 py-3 text-sm font-bold text-white shadow-lg sm:right-6 sm:top-6">
          {toastMessage}
        </div>
      )}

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
            <a href="#overview" aria-current="page" className="shrink-0 rounded-xl bg-cview-primary px-4 py-2.5 text-sm font-bold !text-white lg:flex lg:items-center lg:py-3">
              Tổng quan
            </a>
            <Link to="/admin/moderation" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3">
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

            <Link to="/admin/security" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3">
              An ninh & Hệ thống
            </Link>
          </nav>

          <div className="mt-5 hidden rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 lg:mt-8 lg:block">
            <div className="text-xs font-bold text-cview-accent">{overdueCount} tin chờ quá {slaHours} giờ</div>
            <div className="mt-1 text-[11px] text-cview-dark/65">Chờ hơn {slaHours} giờ, cần ưu tiên kiểm duyệt.</div>
          </div>
        </div>

        <div className="hidden text-xs text-cview-dark/50 lg:block">
          <p className="mb-1 font-bold tracking-wide text-cview-dark/65">PHẠM VI QUẢN TRỊ</p>
          <p>Toàn hệ thống</p>
          <p>Múi giờ: UTC+7</p>
        </div>
      </aside>

      <main id="overview" className="min-w-0 px-4 py-6 sm:px-6 lg:ml-64 lg:px-8 lg:py-8">
        <div className="mx-auto max-w-[1440px]">
          <AdminPageHeader
            section="Tổng quan"
            lastUpdated={lastUpdated}
            onRefresh={fetchDashboard}
            loading={loadingData}
            username={user?.username}
          />

          <div className="mb-6">
            <p className="mb-1 text-sm font-semibold text-cview-primary">Xin chào, {user?.username || 'Quản trị viên'}</p>
            <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">Tổng quan</h2>
          </div>

          {errorMessage && !rejectTarget && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          <div className="mb-6 flex flex-col gap-3 rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 sm:flex-row sm:items-center sm:justify-between">
            <span className="text-sm font-bold text-cview-dark">
              {overdueCount} tin tuyển dụng đang chờ hơn {slaHours} giờ
            </span>
            <a href="#moderation" className="w-fit rounded-xl bg-cview-accent px-4 py-2 text-xs font-bold text-white transition hover:bg-cview-accent/90">
              Xử lý tin chờ duyệt →
            </a>
          </div>

          <div className="mb-6 grid grid-cols-1 gap-4 lg:grid-cols-12">
            {/* Nhóm 1: Tin đang chờ duyệt */}
            <div className="flex flex-col justify-between rounded-2xl border border-cview-accent/20 bg-white p-5 shadow-sm lg:col-span-3">
              <div>
                <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tin đang chờ duyệt</div>
                <div className="text-3xl font-extrabold text-cview-dark">
                  {Number(kpis.pending_jobs?.total ?? totalPending ?? 0).toLocaleString('vi-VN')} tin
                </div>
              </div>
              <div className="mt-4 border-t border-cview-dark/5 pt-3 text-xs font-bold text-cview-accent">
                {Number(kpis.pending_jobs?.overdue_24h ?? overdueCount).toLocaleString('vi-VN')} tin quá {slaHours} giờ
              </div>
            </div>

            {/* Nhóm 2: Tài khoản, phân tích CV & tìm kiếm 30 ngày */}
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/35 p-5 shadow-sm lg:col-span-6">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 sm:divide-x sm:divide-cview-dark/10">
                <div className="sm:pr-3">
                  <div className="text-xs font-semibold text-cview-dark/60">Số tài khoản</div>
                  <div className="mt-1 text-2xl font-extrabold text-cview-dark">
                    {Number(usersKpi.total_active_accounts ?? 0).toLocaleString('vi-VN')}
                  </div>
                  <div className="mt-2 space-y-0.5 text-[11px] text-cview-dark/70">
                    <div>
                      <span className="font-bold text-cview-primary">
                        {Number(usersKpi.candidates_count ?? 0).toLocaleString('vi-VN')}
                      </span>{' '}
                      ứng viên
                    </div>
                    <div>
                      <span className="font-bold text-cview-primary">
                        {Number(usersKpi.recruiters_count ?? 0).toLocaleString('vi-VN')}
                      </span>{' '}
                      nhà tuyển dụng
                    </div>
                    <div>
                      <span className="font-bold text-cview-primary">
                        {Number(usersKpi.companies_count ?? 0).toLocaleString('vi-VN')}
                      </span>{' '}
                      doanh nghiệp
                    </div>
                  </div>
                </div>

                <div className="sm:px-3">
                  <div className="text-xs font-semibold text-cview-dark/60">Phân tích CV (30 ngày)</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="text-2xl font-extrabold text-cview-dark">
                      {Number(cvKpi.total_analyses ?? 0).toLocaleString('vi-VN')}
                    </span>
                    <TrendBadge diff={cvKpi.diff} changePct={cvKpi.change_pct} />
                  </div>
                  <div className="mt-2 text-[11px] text-cview-dark/70">
                    <span className="font-bold text-cview-dark">
                      {Number(cvKpi.total_matched_pairs ?? 0).toLocaleString('vi-VN')}
                    </span>{' '}
                    cặp CV – Job đã phân tích
                  </div>
                  <div className="mt-0.5 text-[10px] text-cview-dark/50">So với 30 ngày trước</div>
                </div>

                <div className="sm:pl-3">
                  <div className="text-xs font-semibold text-cview-dark/60">Tìm kiếm việc làm (30 ngày)</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="text-2xl font-extrabold text-cview-dark">
                      {Number(jobSearchesKpi.total_searches ?? 0).toLocaleString('vi-VN')}
                    </span>
                    <TrendBadge diff={jobSearchesKpi.diff} changePct={jobSearchesKpi.change_pct} />
                  </div>
                  <div className="mt-2 text-[11px] text-cview-dark/70">Lượt tìm kiếm việc làm</div>
                  <div className="mt-0.5 text-[10px] text-cview-dark/50">So với 30 ngày trước</div>
                </div>
              </div>
            </div>

            {/* Nhóm 3: Sức khỏe hệ thống */}
            <div className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm lg:col-span-3">
              <div>
                <div className="mb-2 text-xs font-semibold text-cview-dark/60">Sức khỏe hệ thống · 24 giờ</div>
                <div className="text-3xl font-extrabold text-cview-dark">
                  {Number(healthKpi.avg_matching_latency_ms ?? 0).toLocaleString('vi-VN')} ms
                </div>
                <div className="mt-1 text-[11px] text-cview-dark/50">Thời gian API trung bình</div>
              </div>
              <div className="mt-4 border-t border-cview-dark/5 pt-3 text-xs font-bold text-cview-accent">
                {Number(healthKpi.critical_errors_count ?? 0)} lỗi {getIncidentSeverityLabel('CRITICAL').toLowerCase()}
              </div>
            </div>
          </div>

          <div className="mb-6 grid grid-cols-1 gap-5 xl:grid-cols-3">
            <section id="moderation" className="min-w-0 rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6 xl:col-span-2">
              <div>
                <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Tin chờ duyệt</h3>
                    <p className="text-xs text-cview-dark/50">{getJobStatusLabel('PENDING')} · {pendingJobs.length}/{Number(totalPending || 0).toLocaleString('vi-VN')} tin đang chờ</p>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <select
                      aria-label="Số tin mỗi trang"
                      value={limit}
                      onChange={(e) => {
                        setLimit(Number(e.target.value))
                        setPage(1)
                      }}
                      className="rounded-lg border border-cview-dark/10 bg-cview-background px-2.5 py-1.5 text-xs font-semibold text-cview-dark/75"
                    >
                      <option value={10}>10 tin / trang</option>
                      <option value={20}>20 tin / trang</option>
                      <option value={50}>50 tin / trang</option>
                    </select>
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full min-w-[700px] text-left text-xs">
                    <thead>
                      <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/55">
                        <th className="py-2.5 px-3">Vị trí</th>
                        <th className="py-2.5 px-3">Công ty / MST</th>
                        <th className="py-2.5 px-3">Mức lương</th>
                        <th className="py-2.5 px-3">Thời gian gửi</th>
                        <th className="py-2.5 px-3 text-center">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-cview-dark/5">
                      {pendingJobs.length > 0 ? pendingJobs.map((job) => {
                        const jobId = job.id ?? job.job_id ?? `pending-${pendingJobs.indexOf(job)}`
                        const isVerified = job.verified !== undefined ? Boolean(job.verified) : job.company_verified === true
                        const createdMs = job.created_at ? Date.parse(job.created_at) : Number.NaN
                        const isOverdue = job.isOverdue ?? (!Number.isNaN(createdMs) && slaAnchorMs - createdMs > 24 * 3600 * 1000)
                        const waitStatusText = isOverdue ? `Chờ quá ${slaHours} giờ` : 'Chờ duyệt'
                        return (
                          <tr key={jobId} className="transition-colors hover:bg-cview-mint/30">
                            <td className="py-3 px-3">
                              <div className="font-bold text-cview-dark">{job.position || job.title}</div>
                              <div className="text-[10px] text-cview-dark/45">{jobId}</div>
                            </td>
                            <td className="py-3 px-3">
                              <div className="font-semibold">{job.company || job.company_name || 'Doanh nghiệp'}</div>
                              <div className={`text-[10px] ${isVerified ? 'text-cview-primary' : 'text-amber-700'}`}>
                                {isVerified ? '✓ MST đã xác thực' : 'MST chưa xác thực'}
                              </div>
                            </td>
                            <td className="py-3 px-3 font-medium">
                              {job.salary ||
                                (job.is_salary_negotiable
                                  ? 'Thỏa thuận'
                                  : job.salary_min && job.salary_max
                                    ? `${(job.salary_min / 1000000).toFixed(0)} - ${(job.salary_max / 1000000).toFixed(0)} triệu`
                                    : 'Thỏa thuận')}
                            </td>
                            <td className="py-3 px-3">
                              <div>{job.timeSent || (job.created_at ? new Date(job.created_at).toLocaleDateString('vi-VN') : '—')}</div>
                              <div className={`text-[10px] font-bold ${isOverdue ? 'text-cview-accent' : 'text-cview-dark/45'}`}>
                                {waitStatusText}
                              </div>
                            </td>
                            <td className="py-3 px-3">
                              <div className="flex justify-center gap-2">
                                <button
                                  type="button"
                                  disabled={submittingId === jobId}
                                  onClick={() => handleApprove(jobId)}
                                  className="rounded-lg bg-cview-mint px-3 py-1.5 text-[11px] font-bold text-cview-primary transition hover:bg-cview-primary/15 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  Duyệt
                                </button>
                                <button
                                  type="button"
                                  disabled={submittingId === jobId}
                                  onClick={() => {
                                    setRejectTarget(job)
                                    setErrorMessage('')
                                  }}
                                  className="rounded-lg bg-cview-accent/10 px-3 py-1.5 text-[11px] font-bold text-cview-accent transition hover:bg-cview-accent/20 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  Từ chối
                                </button>
                              </div>
                            </td>
                          </tr>
                        )
                      }) : (
                        <tr>
                          <td colSpan={5} className="px-3 py-10 text-center text-sm text-cview-dark/55">
                            Không có tin tuyển dụng nào đang chờ duyệt.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
                {totalPages > 1 && (
                  <div className="mt-4 flex items-center justify-between text-xs text-cview-dark/65">
                    <span>Trang {page} / {totalPages}</span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={page <= 1 || loadingData}
                        onClick={() => setPage((p) => Math.max(1, p - 1))}
                        className="rounded-lg border border-cview-dark/15 px-3 py-1.5 font-semibold disabled:opacity-40"
                      >
                        Trước
                      </button>
                      <button
                        type="button"
                        disabled={page >= totalPages || loadingData}
                        onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                        className="rounded-lg border border-cview-dark/15 px-3 py-1.5 font-semibold disabled:opacity-40"
                      >
                        Sau
                      </button>
                    </div>
                  </div>
                )}
              </div>

            </section>

            <section id="matching" className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Chất lượng ghép cặp</h3>
                <p className="mb-6 text-xs text-cview-dark/50">
                  {Number(matchingQuality.total_pairs ?? 0).toLocaleString('vi-VN')} cặp CV – Job · 30 ngày
                </p>

                <div className="flex justify-center mb-6">
                  <div className="relative w-36 h-36 flex items-center justify-center">
                    <div className="flex h-32 w-32 items-center justify-center rounded-full border-[12px] border-cview-primary border-t-cview-yellow border-r-cview-accent/40">
                      <div className="text-center">
                        <span className="text-2xl font-extrabold text-cview-dark">
                          {Number(matchingQuality.avg_score ?? 0).toFixed(1)}
                        </span>
                        <div className="text-[10px] text-cview-dark/50">Điểm TB</div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  {(Array.isArray(matchingQuality.distribution)
                    ? matchingQuality.distribution.filter((cat) => cat && typeof cat === 'object')
                    : []).map((cat, index) => (
                      <div key={cat.bucket ?? cat.label ?? index} className="flex items-center justify-between">
                        <span className="text-cview-dark/65">{cat.label ?? '—'}</span>
                        <span className="rounded-full bg-cview-mint px-3 py-1 text-[11px] font-bold text-cview-primary">
                          {cat.percentage ?? 0}%
                        </span>
                      </div>
                    ))}
                </div>
              </div>

            </section>
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <section id="growth" className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Tăng trưởng tài khoản</h3>
              <p className="mb-4 text-xs text-cview-dark/50">
                {totalNewAccounts.toLocaleString('vi-VN')} tài khoản mới · 30 ngày gần nhất
              </p>

              <div className="flex gap-3 mb-4">
                <span className="flex-1 rounded-full bg-cview-mint px-4 py-1.5 text-center text-xs font-semibold text-cview-primary">
                  Ứng viên · {Number(growth.total_new_candidates ?? 0).toLocaleString('vi-VN')}
                </span>
                <span className="flex-1 rounded-full bg-cview-yellow px-4 py-1.5 text-center text-xs font-semibold text-cview-dark">
                  Nhà tuyển dụng · {Number(growth.total_new_recruiters ?? 0).toLocaleString('vi-VN')}
                </span>
              </div>

              <AccountGrowthChart series={growth.series} />

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-cview-dark/10 bg-cview-background p-3">
                  <div className="font-extrabold text-cview-dark">
                    {Number(growth.period_resumes_uploaded ?? 0).toLocaleString('vi-VN')} CV tải lên
                  </div>
                  <div className="text-[10px] text-cview-dark/50">Trong 30 ngày</div>
                </div>
                <div className="rounded-xl border border-cview-dark/10 bg-cview-background p-3">
                  <div className="font-extrabold text-cview-dark">
                    {Number(growth.period_new_job_posts ?? 0).toLocaleString('vi-VN')} tin đăng mới
                  </div>
                  <div className="text-[10px] text-cview-dark/50">Trong 30 ngày</div>
                </div>
              </div>
            </section>

            <section className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Khoảng trống kỹ năng</h3>
                <div className="mb-4 overflow-x-auto">
                  <table className="w-full min-w-[480px] text-left text-xs">
                    <thead>
                      <tr className="bg-cview-background text-cview-dark/55">
                        <th className="py-2 px-3">Kỹ năng</th>
                        <th className="py-2 px-3">Tin bắt buộc</th>
                        <th className="py-2 px-3">Tỷ lệ cặp thiếu kỹ năng</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-cview-dark/5">
                      {(() => {
                        const validSkillGaps = Array.isArray(skillGaps)
                          ? skillGaps.filter((item) => item && typeof item === 'object')
                          : []
                        const totalSkillPages = Math.max(1, Math.ceil(validSkillGaps.length / sectionPageSize))
                        const safeSkillPage = Math.min(skillPage, totalSkillPages)
                        const pagedSkills = validSkillGaps.slice(
                          (safeSkillPage - 1) * sectionPageSize,
                          safeSkillPage * sectionPageSize
                        )
                        return pagedSkills.length > 0 ? (
                          pagedSkills.map((item, index) => (
                            <tr key={item.skill_id ?? item.skill_name ?? index}>
                              <td className="py-2.5 px-3 font-bold text-cview-dark">{item.skill_name ?? '—'}</td>
                              <td className="py-2.5 px-3 text-cview-dark/60">{item.mandatory_jobs_count ?? 0} tin</td>
                              <td className="py-2.5 px-3">
                                <div className="mb-1 text-[11px] font-bold text-cview-accent">{item.missing_rate_pct ?? 0}% cặp còn thiếu</div>
                                <div className="h-1.5 w-full overflow-hidden rounded-full bg-cview-dark/10">
                                  <div className="h-full bg-cview-primary" style={{ width: `${item.missing_rate_pct ?? 0}%` }}></div>
                                </div>
                              </td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={3} className="py-6 text-center text-cview-dark/50">
                              Chưa có dữ liệu khoảng trống kỹ năng.
                            </td>
                          </tr>
                        )
                      })()}
                    </tbody>
                  </table>
                </div>
                {Array.isArray(skillGaps) && skillGaps.length > sectionPageSize && (
                  <div className="mt-2 flex items-center justify-between text-xs text-cview-dark/60">
                    <span>
                      Trang {Math.min(skillPage, Math.ceil(skillGaps.length / sectionPageSize))} / {Math.ceil(skillGaps.length / sectionPageSize)}
                    </span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={skillPage <= 1}
                        onClick={() => setSkillPage((p) => Math.max(1, p - 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Trước
                      </button>
                      <button
                        type="button"
                        disabled={skillPage >= Math.ceil(skillGaps.length / sectionPageSize)}
                        onClick={() => setSkillPage((p) => Math.min(Math.ceil(skillGaps.length / sectionPageSize), p + 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Sau
                      </button>
                    </div>
                  </div>
                )}
              </div>

            </section>

            <section id="security" className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Đăng nhập bất thường</h3>
                <p className="mb-4 text-xs text-cview-dark/50">24 giờ · Cảnh báo ≥5 lần thất bại / IP</p>

                <div className="space-y-2 mb-4">
                  {(() => {
                    const validSuspicious = Array.isArray(suspiciousLogins)
                      ? suspiciousLogins.filter((item) => item && typeof item === 'object')
                      : []
                    const totalSuspPages = Math.max(1, Math.ceil(validSuspicious.length / sectionPageSize))
                    const safeSuspPage = Math.min(suspiciousPage, totalSuspPages)
                    const pagedSusp = validSuspicious.slice(
                      (safeSuspPage - 1) * sectionPageSize,
                      safeSuspPage * sectionPageSize
                    )
                    return pagedSusp.length > 0 ? (
                      pagedSusp.map((item, index) => (
                        <div key={item.ip_address ?? index} className="flex items-center justify-between gap-2 rounded-xl border border-cview-dark/10 bg-cview-background p-3 text-xs">
                          <span className="font-mono font-semibold text-cview-dark">{item.ip_address ?? '—'}</span>
                          <span className="font-bold text-cview-accent">{item.failed_attempts ?? 0} lần thất bại</span>
                        </div>
                      ))
                    ) : (
                      <div className="rounded-xl border border-dashed border-cview-dark/15 p-4 text-center text-xs text-cview-dark/50">
                        Không phát hiện đăng nhập bất thường trong 24 giờ qua.
                      </div>
                    )
                  })()}
                </div>
                {Array.isArray(suspiciousLogins) && suspiciousLogins.length > sectionPageSize && (
                  <div className="mt-2 flex items-center justify-between text-xs text-cview-dark/60">
                    <span>
                      Trang {Math.min(suspiciousPage, Math.ceil(suspiciousLogins.length / sectionPageSize))} / {Math.ceil(suspiciousLogins.length / sectionPageSize)}
                    </span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={suspiciousPage <= 1}
                        onClick={() => setSuspiciousPage((p) => Math.max(1, p - 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Trước
                      </button>
                      <button
                        type="button"
                        disabled={suspiciousPage >= Math.ceil(suspiciousLogins.length / sectionPageSize)}
                        onClick={() => setSuspiciousPage((p) => Math.min(Math.ceil(suspiciousLogins.length / sectionPageSize), p + 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Sau
                      </button>
                    </div>
                  </div>
                )}
              </div>

            </section>

            <section className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Sự cố cần chú ý</h3>
                <p className="mb-4 text-xs text-cview-dark/50">
                  24 giờ · {incidentSummary.critical ?? 0} Critical · {incidentSummary.error ?? 0} Error · {incidentSummary.warning ?? 0} Warning
                </p>

                <div className="space-y-2 mb-4">
                  {(() => {
                    const validIncidents = Array.isArray(incidentItems)
                      ? incidentItems.filter((item) => item && typeof item === 'object')
                      : []
                    const totalIncPages = Math.max(1, Math.ceil(validIncidents.length / sectionPageSize))
                    const safeIncPage = Math.min(incidentPage, totalIncPages)
                    const pagedInc = validIncidents.slice(
                      (safeIncPage - 1) * sectionPageSize,
                      safeIncPage * sectionPageSize
                    )
                    return pagedInc.length > 0 ? (
                      pagedInc.map((item, index) => (
                        <div key={item.error_id ?? `${item.time ?? index}-${item.error_code ?? ''}`} className="flex items-center justify-between gap-3 rounded-xl border border-cview-dark/10 bg-cview-background p-3 text-xs">
                          <div className="flex gap-3 items-center">
                            <span className="text-[11px] text-cview-dark/45">{item.time ?? '—'}</span>
                            <div>
                              <div className="font-bold text-cview-dark">{item.service_name ?? '—'}</div>
                              <div className="font-mono text-[10px] text-cview-accent">{item.error_code ?? '—'}</div>
                            </div>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="rounded-xl border border-dashed border-cview-dark/15 p-4 text-center text-xs text-cview-dark/50">
                        Không có sự cố nào trong 24 giờ qua.
                      </div>
                    )
                  })()}
                </div>
                {Array.isArray(incidentItems) && incidentItems.length > sectionPageSize && (
                  <div className="mt-2 flex items-center justify-between text-xs text-cview-dark/60">
                    <span>
                      Trang {Math.min(incidentPage, Math.ceil(incidentItems.length / sectionPageSize))} / {Math.ceil(incidentItems.length / sectionPageSize)}
                    </span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={incidentPage <= 1}
                        onClick={() => setIncidentPage((p) => Math.max(1, p - 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Trước
                      </button>
                      <button
                        type="button"
                        disabled={incidentPage >= Math.ceil(incidentItems.length / sectionPageSize)}
                        onClick={() => setIncidentPage((p) => Math.min(Math.ceil(incidentItems.length / sectionPageSize), p + 1))}
                        className="rounded-lg border border-cview-dark/15 px-2.5 py-1 font-semibold hover:bg-cview-background disabled:opacity-45"
                      >
                        Sau
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </section>
          </div>
        </div>
      </main>

      {rejectTarget && (
        <RejectJobModal
          key={rejectTarget.job_id || rejectTarget.job_post_id}
          job={rejectTarget}
          onClose={() => {
            setRejectTarget(null)
            setErrorMessage('')
          }}
          onSubmit={handleRejectSubmit}
          submittingId={submittingId}
          errorMessage={errorMessage}
        />
      )}
    </div>
  )
}
