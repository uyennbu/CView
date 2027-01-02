import { useState, useCallback, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { apiRequest } from '../services/api'
import { getAdminModerationStats } from '../services/adminService'
import { useAuth } from '../context/AuthContext'
import JobQuickViewModal from '../components/admin/JobQuickViewModal'
import RejectJobModal from '../components/admin/RejectJobModal'
import AdminPageHeader from '../components/admin/AdminPageHeader'
import { exportWorkbookToExcel } from '../utils/excelExport'
import { getJobStatusLabel, getRoleLabel } from '../utils/statusLabels'

function getJobDomains(job) {
  if (!job || typeof job !== 'object') return []
  if (Array.isArray(job.domains)) {
    return job.domains
      .filter((domain) => domain && typeof domain === 'object')
      .map((domain) => domain.domain_name)
      .filter((domain) => typeof domain === 'string' && domain)
  }
  return typeof job.domain === 'string' && job.domain ? [job.domain] : []
}

function getJobCreatedAt(job) {
  const timestamp = typeof job?.created_at === 'string' ? new Date(job.created_at).getTime() : Number.NaN
  return Number.isNaN(timestamp) ? null : timestamp
}

function isJobOverdue(job, now) {
  if (!job || typeof job !== 'object') return false
  if (typeof job.isOverdue === 'boolean') return job.isOverdue
  const createdAt = getJobCreatedAt(job)
  return createdAt !== null && now - createdAt > 24 * 60 * 60 * 1000
}

function getJobSalary(job) {
  if (!job || typeof job !== 'object') return 'Thỏa thuận'
  if (job?.salary !== null && job?.salary !== undefined && job.salary !== '') return job.salary
  if (job.is_salary_negotiable) return 'Thỏa thuận'
  const salaryMin = Number(job.salary_min)
  const salaryMax = Number(job.salary_max)
  if (Number.isFinite(salaryMin) && Number.isFinite(salaryMax) && salaryMin > 0 && salaryMax > 0) {
    return `${(salaryMin / 1000000).toFixed(0)}–${(salaryMax / 1000000).toFixed(0)} triệu`
  }
  return 'Thỏa thuận'
}

export default function AdminModerationPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')

  const [jobsList, setJobsList] = useState([])
  const [totalPending, setTotalPending] = useState(0)
  const [moderationStats, setModerationStats] = useState(null)
  const [loadingList, setLoadingList] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [submittingJobId, setSubmittingJobId] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)

  // States bộ lọc
  const [searchTerm, setSearchTerm] = useState('')
  const [slaFilter, setSlaFilter] = useState('ALL')
  const [domainFilter, setDomainFilter] = useState('ALL')
  const [sortOrder, setSortOrder] = useState('OLDEST')
  const [dateRange, setDateRange] = useState('30')
  const [dateRangeAnchor, setDateRangeAnchor] = useState(0)

  // States Modal
  const [viewingJob, setViewingJob] = useState(null)
  const [rejectTarget, setRejectTarget] = useState(null)
  const [toastMessage, setToastMessage] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const pageSize = 10

  const dateRangeCutoff = dateRange === 'ALL' || dateRangeAnchor === 0
    ? null
    : dateRangeAnchor - Number(dateRange) * 24 * 60 * 60 * 1000
  const dateFilteredJobs = jobsList.filter((job) => {
    const createdAt = getJobCreatedAt(job)
    return dateRangeCutoff === null || createdAt === null || createdAt >= dateRangeCutoff
  })
  const overdueCount = dateFilteredJobs.filter((job) => isJobOverdue(job, dateRangeAnchor)).length
  const filteredJobs = dateFilteredJobs
    .filter((job) => {
      const searchValue = `${job.position || job.title || ''} ${job.company || job.company_name || ''}`.toLocaleLowerCase()
      const matchesSearch = searchValue.includes(searchTerm.trim().toLocaleLowerCase())
      const matchesSla = slaFilter !== 'OVERDUE' || isJobOverdue(job, dateRangeAnchor)
      const matchesDomain = domainFilter === 'ALL' || getJobDomains(job).includes(domainFilter)
      return matchesSearch && matchesSla && matchesDomain
    })
    .sort((first, second) => {
      const firstCreatedAt = getJobCreatedAt(first) ?? 0
      const secondCreatedAt = getJobCreatedAt(second) ?? 0
      return sortOrder === 'NEWEST'
        ? secondCreatedAt - firstCreatedAt
        : firstCreatedAt - secondCreatedAt
    })
  const availableDomains = [...new Set(jobsList.flatMap(getJobDomains))].sort((a, b) => a.localeCompare(b, 'vi'))
  const totalModerationPages = Math.max(1, Math.ceil(filteredJobs.length / pageSize))
  const safeModerationPage = Math.max(1, Math.min(currentPage, totalModerationPages))
  const paginatedJobs = filteredJobs.slice(
    (safeModerationPage - 1) * pageSize,
    safeModerationPage * pageSize
  )
  const validRejectReasons = Array.isArray(moderationStats?.rejectReasons)
    ? moderationStats.rejectReasons.filter((item) => item && typeof item === 'object')
    : []

  // Tải danh sách và thống kê từ API
  const fetchPendingJobs = useCallback(async () => {
    if (!isAdmin) return
    setLoadingList(true)
    setErrorMessage('')
    setDateRangeAnchor(Date.now())
    const daysParam = dateRange === 'ALL' ? null : Number(dateRange)
    const [queueRes, statsRes] = await Promise.allSettled([
      apiRequest('/jobs/moderation/pending?page=1&limit=100'),
      getAdminModerationStats({ days: daysParam }),
    ])

    const errors = []

    if (queueRes.status === 'fulfilled' && Array.isArray(queueRes.value?.items)) {
      let items = queueRes.value.items.filter((item) => item && typeof item === 'object' && !Array.isArray(item))
      const total = queueRes.value.total == null ? Number.NaN : Number(queueRes.value.total)
      if (Number.isFinite(total) && total > 100) {
        const extraPages = Math.ceil(total / 100)
        const moreResults = await Promise.allSettled(
          Array.from({ length: extraPages - 1 }, (_, i) =>
            apiRequest(`/jobs/moderation/pending?page=${i + 2}&limit=100`)
          )
        )
        const moreItems = moreResults.flatMap((r) =>
          r.status === 'fulfilled' && Array.isArray(r.value?.items)
            ? r.value.items.filter((item) => item && typeof item === 'object' && !Array.isArray(item))
            : []
        )
        const nonGlobalFailedPages = moreResults.filter(
          (r) =>
            r.status === 'rejected' &&
            !r.reason?.isSessionExpired &&
            !r.reason?.isServerError
        )
        if (nonGlobalFailedPages.length > 0) {
          errors.push(`Không thể tải đầy đủ ${nonGlobalFailedPages.length} trang tin chờ duyệt tiếp theo.`)
        }
        items = [...items, ...moreItems]
      }
      setJobsList(items)
      setTotalPending(Number.isFinite(total) && total >= 0 ? total : items.length)
      setLastUpdated(new Date())
    } else {
      setJobsList([])
      setTotalPending(0)
      setLastUpdated(null)
      if (queueRes.status === 'rejected') {
        if (!queueRes.reason?.isSessionExpired && !queueRes.reason?.isServerError) {
          errors.push(queueRes.reason?.message || 'Không thể tải danh sách tin chờ duyệt từ máy chủ.')
        }
      } else {
        errors.push('Dữ liệu tin chờ duyệt không hợp lệ.')
      }
    }

    if (statsRes.status === 'fulfilled' && statsRes.value) {
      setModerationStats(statsRes.value)
    } else {
      setModerationStats(null)
      if (
        statsRes.status === 'rejected' &&
        !statsRes.reason?.isSessionExpired &&
        !statsRes.reason?.isServerError
      ) {
        errors.push(statsRes.reason?.message || 'Không thể tải thống kê kiểm duyệt.')
      }
    }

    if (errors.length > 0) {
      setErrorMessage(errors.join(' '))
    }

    setLoadingList(false)
  }, [isAdmin, dateRange])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchPendingJobs()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchPendingJobs])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  const handleExport = () => {
    const queueRows = [
      ['Mã tin', 'Vị trí', 'Công ty', 'Lĩnh vực', 'Mức lương', 'Ngày gửi', 'Trạng thái chờ'],
      ...filteredJobs.map((job) => [
        job.id ?? job.job_id,
        job.position || job.title,
        job.company || job.company_name,
        getJobDomains(job).join(', '),
        getJobSalary(job),
        job.created_at ? new Date(job.created_at).toLocaleString('vi-VN') : job.timeSent,
        isJobOverdue(job, dateRangeAnchor) ? 'Chờ quá 24h' : 'Chờ duyệt',
      ]),
    ]
    const summaryRows = [
      ['Chỉ số kiểm duyệt', 'Giá trị'],
      ['Tổng tin chờ duyệt hiện tại', totalPending],
      ['Số tin theo khoảng thời gian đã chọn', dateFilteredJobs.length],
      ['Số tin khớp bộ lọc hiện tại', filteredJobs.length],
      ['Số tin chờ quá 24h', overdueCount],
    ]
    exportWorkbookToExcel(
      [
        { name: 'Tin chờ duyệt', rows: queueRows },
        { name: 'Tổng quan kiểm duyệt', rows: summaryRows },
      ],
      'cview-moderation-queue.xlsx'
    )
    setToastMessage('Đã xuất danh sách kiểm duyệt ra file Excel (.xlsx).')
  }

  // Xử lý Duyệt tin
  const handleApprove = async (jobId) => {
    if (loadingList || submittingJobId !== null || jobId == null) return false
    setSubmittingJobId(jobId)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${jobId}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({ approval_status: 'APPROVED' }),
      })
      setToastMessage('Đã duyệt bài đăng tuyển dụng thành công!')
      await fetchPendingJobs()
      return true
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMessage(err?.message || 'Không thể duyệt bài đăng. Vui lòng thử lại.')
      }
      return false
    } finally {
      setSubmittingJobId(null)
    }
  }

  // Xử lý Từ chối tin
  const handleRejectSubmit = async (jobId, rejectionReason) => {
    if (!rejectTarget || jobId == null) return
    if (loadingList || submittingJobId !== null) return
    const targetId = jobId
    const finalReason = typeof rejectionReason === 'string' ? rejectionReason.trim() : ''
    if (!finalReason) {
      setErrorMessage('Vui lòng chọn hoặc nhập lý do từ chối.')
      return
    }

    setSubmittingJobId(targetId)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${targetId}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({
          approval_status: 'REJECTED',
          rejection_reason: finalReason,
        }),
      })
      setToastMessage('Đã từ chối tin tuyển dụng!')
      setRejectTarget(null)
      await fetchPendingJobs()
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMessage(err?.message || 'Không thể từ chối bài đăng. Vui lòng thử lại.')
      }
    } finally {
      setSubmittingJobId(null)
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
          <h1 className="text-2xl font-extrabold text-cview-dark">Khu vực {getRoleLabel('ADMIN')}</h1>
          <p className="mt-2 text-sm text-cview-dark/65">
            {isAuthenticated
              ? 'Tài khoản hiện tại không có quyền truy cập khu vực quản trị.'
              : `Vui lòng đăng nhập bằng tài khoản có vai trò ${getRoleLabel('ADMIN')} để truy cập trang kiểm duyệt.`}
          </p>
          {!isAuthenticated && (
            <div className="mt-6 flex justify-center">
              <Link to="/login" className="rounded-xl bg-cview-primary px-5 py-2.5 text-sm font-bold !text-white transition hover:bg-cview-primary/90">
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
        <div role="status" className="fixed right-4 top-4 z-50 rounded-xl bg-cview-primary px-5 py-3 text-sm font-bold text-white shadow-lg sm:right-6 sm:top-6">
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
            <Link to="/admin/dashboard" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:items-center lg:py-3">
              Tổng quan
            </Link>
            <Link to="/admin/moderation" aria-current="page" className="shrink-0 rounded-xl bg-cview-primary px-4 py-2.5 text-sm font-bold !text-white lg:flex lg:w-full lg:items-center lg:py-3">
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

          {overdueCount > 0 && (
            <div className="mt-5 hidden rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 lg:mt-8 lg:block">
              <div className="text-xs font-bold text-cview-accent">{overdueCount} tin chờ quá 24 giờ</div>
              <div className="mt-1 text-[11px] text-cview-dark/65">Chờ hơn 24 giờ, cần ưu tiên kiểm duyệt.</div>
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
            section="Kiểm duyệt tin"
            lastUpdated={lastUpdated}
            onRefresh={fetchPendingJobs}
            loading={loadingList}
            username={user?.username}
          />

          {/* Title & Actions */}
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">Kiểm duyệt tin</h2>
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Khoảng thời gian thống kê"
                value={dateRange}
                onChange={(event) => {
                  setDateRange(event.target.value)
                  setDateRangeAnchor(Date.now())
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-white px-4 py-2.5 text-xs font-bold text-cview-dark"
              >
                <option value="7">7 ngày gần nhất</option>
                <option value="30">30 ngày gần nhất</option>
                <option value="90">90 ngày gần nhất</option>
                <option value="ALL">Toàn thời gian</option>
              </select>
              <button
                type="button"
                onClick={handleExport}
                disabled={filteredJobs.length === 0}
                className="rounded-xl bg-cview-dark px-4 py-2.5 text-xs font-bold text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                Xuất danh sách
              </button>
            </div>
          </div>
          {errorMessage && !rejectTarget && !viewingJob && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {/* 1. KHỐI 4 STAT CARDS TRÊN CÙNG */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tin {getJobStatusLabel('PENDING').toLowerCase()}</div>
              <div className="text-3xl font-extrabold text-cview-dark">
                {Number(moderationStats?.topCards?.pending ?? totalPending).toLocaleString('vi-VN')}
              </div>
            </div>
            <div className="rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-accent">Chờ quá 24 giờ</div>
              <div className="text-3xl font-extrabold text-cview-accent">
                {Number(moderationStats?.topCards?.overdueSla ?? overdueCount).toLocaleString('vi-VN')}
              </div>
              <div className="mt-1 text-[10px] text-cview-dark/50">Trong {dateFilteredJobs.length} tin đang lọc</div>
            </div>
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/40 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đã duyệt trong kỳ</div>
              <div className="text-3xl font-extrabold text-cview-primary">
                {moderationStats?.topCards
                  ? Number(moderationStats.topCards.approvedCount ?? 0).toLocaleString('vi-VN')
                  : '—'}
              </div>
              <div className="mt-1 text-[10px] text-cview-dark/50">
                {dateRange === 'ALL' ? 'Toàn thời gian' : `${dateRange} ngày gần nhất`}
              </div>
            </div>
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Từ chối trong kỳ</div>
              <div className="text-3xl font-extrabold text-cview-dark">
                {moderationStats?.topCards
                  ? Number(moderationStats.topCards.rejectedCount ?? 0).toLocaleString('vi-VN')
                  : '—'}
              </div>
              <div className="mt-1 text-[10px] text-cview-dark/50">
                {dateRange === 'ALL' ? 'Toàn thời gian' : `${dateRange} ngày gần nhất`}
              </div>
            </div>
          </div>

          {/* 2. KHỐI BIỂU ĐỒ GIỮA (QUYẾT ĐỊNH & TOP LÝ DO TỪ CHỐI) */}
          <div className="mb-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Thẻ Quyết định kiểm duyệt trong kỳ */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-1 text-base font-extrabold text-cview-dark">Quyết định kiểm duyệt</h3>
              {moderationStats?.decisionSummary ? (
                <>
                  <p className="mb-6 text-xs text-cview-dark/50">
                    {dateRange === 'ALL' ? 'Toàn thời gian' : `${dateRange} ngày gần nhất`} · {Number(moderationStats.decisionSummary.total ?? 0).toLocaleString('vi-VN')} tin đã có quyết định
                  </p>
                  <div className="mb-4 flex items-baseline justify-between">
                    <div>
                      <span className="text-3xl font-extrabold text-cview-primary">
                        {moderationStats.decisionSummary.approvedPercent ?? 0}%
                      </span>
                      <div className="text-xs font-semibold text-cview-dark/60">
                        {moderationStats.decisionSummary.approvedCount ?? 0} tin {getJobStatusLabel('APPROVED').toLowerCase()}
                      </div>
                    </div>
                    <div className="text-right">
                      <span className="text-3xl font-extrabold text-cview-accent">
                        {moderationStats.decisionSummary.rejectedPercent ?? 0}%
                      </span>
                      <div className="text-xs font-semibold text-cview-dark/60">
                        {moderationStats.decisionSummary.rejectedCount ?? 0} tin {getJobStatusLabel('REJECTED').toLowerCase()}
                      </div>
                    </div>
                  </div>
                  <div
                    role="img"
                    aria-label={`${moderationStats.decisionSummary.approvedPercent ?? 0}% đã duyệt, ${moderationStats.decisionSummary.rejectedPercent ?? 0}% bị từ chối`}
                    className="flex h-4 w-full overflow-hidden rounded-full bg-cview-dark/10"
                  >
                    <div
                      className="h-full bg-cview-primary transition-all duration-500"
                      style={{ width: `${moderationStats.decisionSummary.approvedPercent ?? 0}%` }}
                    />
                    <div
                      className="h-full bg-cview-accent/60 transition-all duration-500"
                      style={{ width: `${moderationStats.decisionSummary.rejectedPercent ?? 0}%` }}
                    />
                  </div>
                </>
              ) : (
                <p className="mt-6 rounded-xl bg-cview-background p-4 text-sm text-cview-dark/60">
                  Chưa có dữ liệu quyết định kiểm duyệt.
                </p>
              )}
            </div>

            {/* Thẻ Top lý do từ chối */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-1 text-base font-extrabold text-cview-dark">Top lý do từ chối</h3>
              {validRejectReasons.length > 0 ? (
                <div className="mt-4 space-y-3">
                  {validRejectReasons.map((item, index) => (
                    <div key={item.label ?? index}>
                      <div className="mb-1 flex justify-between text-xs">
                        <span className="font-semibold text-cview-dark/80">{item.label ?? '—'}</span>
                        <span className="font-bold text-cview-dark/50">
                          {item.count ?? 0} tin ({item.percent ?? 0}%)
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-cview-dark/10">
                        <div className="h-full bg-cview-primary/40" style={{ width: `${item.percent ?? 0}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-4 rounded-xl bg-cview-background p-4 text-sm text-cview-dark/60">
                  Chưa có tin tuyển dụng bị từ chối trong khoảng thời gian này.
                </p>
              )}
            </div>
          </div>

          {/* 3. DANH SÁCH TIN CHỜ DUYỆT */}
          <section className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Danh sách tin chờ duyệt</h3>

            {/* Thanh Bộ lọc & Tìm kiếm */}
            <div className="mb-5 flex flex-wrap items-center gap-3">
              <input
                type="text"
                aria-label="Tìm theo vị trí hoặc công ty"
                placeholder="Tìm vị trí / công ty..."
                value={searchTerm}
                onChange={(e) => {
                  setSearchTerm(e.target.value)
                  setCurrentPage(1)
                }}
                className="min-w-[200px] flex-1 rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />
              <span className="rounded-xl bg-cview-mint/50 px-3 py-2 text-xs font-bold text-cview-primary">
                Trạng thái: {getJobStatusLabel('PENDING')}
              </span>
              <select
                aria-label="Lọc theo thời gian chờ"
                value={slaFilter}
                onChange={(e) => {
                  setSlaFilter(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="ALL">Thời gian chờ: Tất cả</option>
                <option value="OVERDUE">Chờ quá 24 giờ</option>
              </select>
              <select
                aria-label="Lọc theo lĩnh vực"
                value={domainFilter}
                onChange={(event) => {
                  setDomainFilter(event.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="ALL">Lĩnh vực: Tất cả</option>
                {availableDomains.map((domain) => (
                  <option key={domain} value={domain}>{domain}</option>
                ))}
              </select>
              <select
                aria-label="Sắp xếp tin chờ duyệt"
                value={sortOrder}
                onChange={(event) => {
                  setSortOrder(event.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="OLDEST">Chờ lâu nhất</option>
                <option value="NEWEST">Mới gửi gần đây</option>
              </select>
            </div>

            {/* Bảng danh sách bài đăng */}
            <p className="mb-3 text-xs text-cview-dark/50">
              Hiển thị {filteredJobs.length} tin phù hợp trong {dateFilteredJobs.length} tin thuộc khoảng thời gian đã chọn.
              {totalPending > jobsList.length && ` Đã tải ${jobsList.length} / ${totalPending} tin.`}
            </p>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[750px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/60">
                    <th className="py-3 px-3">Vị trí / Mã tin</th>
                    <th className="py-3 px-3">Công ty / Xác thực MST</th>
                    <th className="py-3 px-3">Mức lương</th>
                    <th className="py-3 px-3">Thời gian gửi duyệt</th>
                    <th className="py-3 px-3 text-center">Xử lý</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {loadingList ? (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-cview-dark/50">Đang tải danh sách...</td>
                    </tr>
                  ) : paginatedJobs.length > 0 ? (
                    paginatedJobs.map((job, index) => {
                      const jobId = job.id ?? job.job_id
                      const rowKey = jobId ?? `pending-${index}`
                      const overdue = isJobOverdue(job, dateRangeAnchor)
                      const salary = getJobSalary(job)
                      return (
                        <tr key={rowKey} className="transition-colors hover:bg-cview-mint/20">
                          <td className="py-3.5 px-3">
                            <div className="font-bold text-cview-dark">{job.position || job.title}</div>
                            <div className="text-[10px] text-cview-dark/45">{jobId ?? '—'}</div>
                          </td>
                          <td className="py-3.5 px-3">
                            <div className="font-semibold">{job.company || job.company_name || 'Doanh nghiệp'}</div>
                            <div className={`text-[10px] ${job.verified === true || job.company_verified === true ? 'font-semibold text-cview-primary' : 'text-amber-700'}`}>
                              {job.verified === true || job.company_verified === true
                                ? '✓ MST đã xác thực'
                                : job.verified === false || job.company_verified === false
                                  ? 'MST chưa xác thực'
                                  : 'Chưa có dữ liệu xác thực'}
                            </div>
                          </td>
                          <td className="py-3.5 px-3 font-medium">{salary}</td>
                          <td className="py-3.5 px-3">
                            <div>{job.timeSent || (job.created_at ? new Date(job.created_at).toLocaleDateString('vi-VN') : '—')}</div>
                            <div className={`text-[10px] font-bold ${overdue ? 'text-cview-accent' : 'text-cview-dark/45'}`}>
                              {overdue ? 'Chờ quá 24 giờ' : 'Chờ duyệt'}
                            </div>
                          </td>
                          <td className="py-3.5 px-3">
                            <div className="flex items-center justify-center gap-2">
                              {/* Xem nhanh JD */}
                              <button
                                type="button"
                                onClick={() => setViewingJob(job)}
                                className="rounded-lg bg-cview-background px-2.5 py-1.5 text-[11px] font-semibold text-cview-dark/70 hover:bg-cview-dark/10"
                              >
                                Xem nhanh JD
                              </button>
                              {/* Nút Duyệt */}
                              <button
                                type="button"
                                disabled={loadingList || submittingJobId !== null || jobId == null}
                                onClick={() => handleApprove(jobId)}
                                className="rounded-lg bg-cview-mint px-3 py-1.5 text-[11px] font-bold text-cview-primary hover:bg-cview-primary/15 disabled:cursor-not-allowed disabled:opacity-50"
                              >
                                {submittingJobId === jobId ? 'Đang xử lý...' : '✓ Duyệt'}
                              </button>
                              {/* Nút Từ chối */}
                              <button
                                type="button"
                                disabled={loadingList || submittingJobId !== null || jobId == null}
                                onClick={() => {
                                  setRejectTarget(job)
                                  setErrorMessage('')
                                }}
                                className="rounded-lg bg-cview-accent/10 px-3 py-1.5 text-[11px] font-bold text-cview-accent hover:bg-cview-accent/20 disabled:cursor-not-allowed disabled:opacity-50"
                              >
                                ✕ Từ chối + lý do
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })
                  ) : (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-cview-dark/50">Không có bài đăng nào cần duyệt.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {filteredJobs.length > pageSize && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-cview-dark/10 pt-3 text-xs text-cview-dark/65">
                <span>
                  Trang {safeModerationPage} / {totalModerationPages} · Tổng {filteredJobs.length} tin
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={safeModerationPage <= 1}
                    onClick={() => setCurrentPage(Math.max(1, safeModerationPage - 1))}
                    className="rounded-lg border border-cview-dark/15 px-3 py-1 font-semibold hover:bg-cview-background disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    Trước
                  </button>
                  <button
                    type="button"
                    disabled={safeModerationPage >= totalModerationPages}
                    onClick={() => setCurrentPage(Math.min(totalModerationPages, safeModerationPage + 1))}
                    className="rounded-lg border border-cview-dark/15 px-3 py-1 font-semibold hover:bg-cview-background disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}

          </section>

        </div>
      </main>

      {viewingJob && (
        <JobQuickViewModal
          job={viewingJob}
          onClose={() => {
            setViewingJob(null)
            setErrorMessage('')
          }}
          onApprove={handleApprove}
          onOpenReject={(job) => {
            setViewingJob(null)
            setRejectTarget(job)
            setErrorMessage('')
          }}
          submittingId={submittingJobId}
          errorMessage={errorMessage}
        />
      )}
      {rejectTarget && (
        <RejectJobModal
          key={rejectTarget.id ?? rejectTarget.job_id}
          job={rejectTarget}
          onClose={() => {
            setRejectTarget(null)
            setErrorMessage('')
          }}
          onSubmit={handleRejectSubmit}
          submittingId={submittingJobId}
          errorMessage={errorMessage}
        />
      )}

    </div>
  )
}