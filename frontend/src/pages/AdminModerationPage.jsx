import { useState, useCallback, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { apiRequest } from '../services/api'
import { useAuth } from '../context/AuthContext'

// Dữ liệu giả lập cho trang Kiểm duyệt tin
const mockModerationStats = {
  header: { lastUpdated: '25/11/2026 - 10:30 (UTC+7)' },
  topCards: {
    pending: 48,
    overdueSla: 12,
    approvedMonth: 384,
    rejectedMonth: 96,
  },
  decisionMonth: {
    total: 480,
    approvedPercent: 80,
    approvedCount: 384,
    rejectedPercent: 20,
    rejectedCount: 96,
  },
  rejectReasons: [
    { label: 'Nội dung JD chưa rõ ràng', count: 36, percent: 37.5 },
    { label: 'Thông tin doanh nghiệp thiếu', count: 24, percent: 25.0 },
    { label: 'Mức lương không hợp lệ', count: 20, percent: 20.8 },
    { label: 'Nội dung trùng lặp / vi phạm', count: 16, percent: 16.7 },
  ],
  queueItems: [
    {
      id: 'FJ-1044',
      created_at: '2026-11-23T06:30:00+07:00',
      position: 'Sales Executive',
      company: 'Bình Minh',
      domain: 'Kinh doanh',
      verified: true,
      salary: '12–20 triệu',
      timeSent: '23/11 - 06:30',
      slaText: '52g · Quá SLA',
      isOverdue: true,
      description: 'Tìm kiếm khách hàng mới, tư vấn sản phẩm dịch vụ phần mềm doanh nghiệp...',
      requirements: 'Kinh nghiệm từ 1 năm Sales B2B, giao tiếp tốt, chịu được áp lực doanh số.',
    },
    {
      id: 'FJ-1046',
      created_at: '2026-11-23T16:20:00+07:00',
      position: 'Data Analyst',
      company: 'Lá Digital',
      domain: 'Công nghệ thông tin',
      verified: true,
      salary: '25–35 triệu',
      timeSent: '23/11 - 16:20',
      slaText: '42g 10p · Quá SLA',
      isOverdue: true,
      description: 'Phân tích dữ liệu hành vi người dùng, xây dựng Dashboard PowerBI/Metabase...',
      requirements: 'Thành thạo SQL, Python (Pandas), có tư duy tư duy phân tích tốt.',
    },
    {
      id: 'FJ-1048',
      created_at: '2026-11-24T07:10:00+07:00',
      position: 'Backend Engineer',
      company: 'Nếp Commerce',
      domain: 'Công nghệ thông tin',
      verified: true,
      salary: '32–45 triệu',
      timeSent: '24/11 - 07:10',
      slaText: '27g 20p · Quá SLA',
      isOverdue: true,
      description: 'Phát triển API FastAPI/PostgreSQL hệ thống E-commerce hiệu năng cao...',
      requirements: '3+ năm kinh nghiệm Python/NodeJS, làm chủ SQL, Docker, Redis.',
    },
    {
      id: 'FJ-031',
      created_at: '2026-11-24T15:00:00+07:00',
      position: 'UI/UX Designer',
      company: 'Mây Studio',
      domain: 'Thiết kế',
      verified: false,
      salary: '25–35 triệu',
      timeSent: '24/11 - 15:00',
      slaText: '19g 30p',
      isOverdue: false,
      description: 'Thiết kế Wireframe, Prototype ứng dụng Web/Mobile bằng Figma...',
      requirements: 'Có Portfolio dự án Web/App thực tế, am hiểu Design System.',
    },
  ],
}

function getJobDomains(job) {
  if (Array.isArray(job.domains)) {
    return job.domains.map((domain) => domain.domain_name).filter(Boolean)
  }
  return job.domain ? [job.domain] : []
}

function getJobCreatedAt(job) {
  const timestamp = job.created_at ? new Date(job.created_at).getTime() : Number.NaN
  return Number.isNaN(timestamp) ? null : timestamp
}

function isJobOverdue(job, now) {
  if (typeof job.isOverdue === 'boolean') return job.isOverdue
  const createdAt = getJobCreatedAt(job)
  return createdAt !== null && now - createdAt > 24 * 60 * 60 * 1000
}

function getJobSalary(job) {
  if (job.salary) return job.salary
  if (job.is_salary_negotiable) return 'Thỏa thuận'
  if (job.salary_min && job.salary_max) {
    return `${(job.salary_min / 1000000).toFixed(0)}–${(job.salary_max / 1000000).toFixed(0)} triệu`
  }
  return 'Thỏa thuận'
}

function toCsvCell(value) {
  const text = String(value ?? '')
  const safeText = /^[=+\-@\t\r]/.test(text) ? `'${text}` : text
  return `"${safeText.replace(/"/g, '""')}"`
}

export default function AdminModerationPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')

  const stats = mockModerationStats
  const [jobsList, setJobsList] = useState(mockModerationStats.queueItems)
  const [totalPending, setTotalPending] = useState(mockModerationStats.topCards.pending)
  const [isUsingMockData, setIsUsingMockData] = useState(true)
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
  const [selectedReasonOption, setSelectedReasonOption] = useState('')
  const [customRejectReason, setCustomRejectReason] = useState('')
  const [toastMessage, setToastMessage] = useState('')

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

  // Tải danh sách từ API
  const fetchPendingJobs = useCallback(async () => {
    if (!isAdmin) return
    setLoadingList(true)
    setErrorMessage('')
    setDateRangeAnchor(Date.now())
    try {
      const res = await apiRequest(`/jobs/moderation/pending?page=1&limit=100`)
      if (!Array.isArray(res?.items)) {
        throw new Error('Dữ liệu hàng đợi kiểm duyệt không hợp lệ.')
      }
      setJobsList(res.items)
      setTotalPending(res.total ?? res.items.length)
      setIsUsingMockData(false)
      setLastUpdated(new Date())
    } catch {
      setJobsList(mockModerationStats.queueItems)
      setTotalPending(mockModerationStats.topCards.pending)
      setIsUsingMockData(true)
      setLastUpdated(null)
      setErrorMessage('Không thể tải hàng đợi kiểm duyệt. Đang hiển thị dữ liệu mẫu; hãy kết nối lại để sử dụng thao tác kiểm duyệt.')
    } finally {
      setLoadingList(false)
    }
  }, [isAdmin])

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

  useEffect(() => {
    if ((!viewingJob && !rejectTarget) || submittingJobId !== null) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setViewingJob(null)
        setRejectTarget(null)
        setErrorMessage('')
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [viewingJob, rejectTarget, submittingJobId])

  const handleExport = () => {
    const headers = ['Mã tin', 'Vị trí', 'Công ty', 'Lĩnh vực', 'Mức lương', 'Ngày gửi', 'Trạng thái SLA']
    const rows = filteredJobs.map((job) => [
      job.id || job.job_id,
      job.position || job.title,
      job.company || job.company_name,
      getJobDomains(job).join(', '),
      getJobSalary(job),
      job.created_at ? new Date(job.created_at).toLocaleString('vi-VN') : job.timeSent,
      isJobOverdue(job, dateRangeAnchor) ? 'Quá SLA' : 'Trong hạn SLA',
    ])
    const csv = [headers, ...rows].map((row) => row.map(toCsvCell).join(',')).join('\r\n')
    const blob = new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' })
    const downloadUrl = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = 'cview-moderation-queue.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(downloadUrl), 0)
  }

  // Xử lý Duyệt tin
  const handleApprove = async (jobId) => {
    if (isUsingMockData || loadingList || submittingJobId) return
    setSubmittingJobId(jobId)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${jobId}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({ approval_status: 'APPROVED' }),
      })
      setToastMessage('Đã duyệt bài đăng tuyển dụng thành công!')
      await fetchPendingJobs()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể duyệt bài đăng. Vui lòng thử lại.')
    } finally {
      setSubmittingJobId(null)
    }
  }

  // Xử lý Từ chối tin
  const handleRejectSubmit = async (e) => {
    e.preventDefault()
    if (!rejectTarget) return
    if (isUsingMockData || loadingList || submittingJobId) return
    const targetId = rejectTarget.id || rejectTarget.job_id
    const finalReason = selectedReasonOption === 'Khác' 
      ? customRejectReason.trim() 
      : selectedReasonOption || customRejectReason.trim() || 'Nội dung chưa đạt yêu cầu.'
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
      setSelectedReasonOption('')
      setCustomRejectReason('')
      await fetchPendingJobs()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể từ chối bài đăng. Vui lòng thử lại.')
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
          <h1 className="text-2xl font-extrabold text-cview-dark">Khu vực Quản trị viên (Admin)</h1>
          <p className="mt-2 text-sm text-cview-dark/65">
            {isAuthenticated
              ? 'Tài khoản hiện tại không có quyền truy cập khu vực quản trị.'
              : 'Vui lòng đăng nhập bằng tài khoản có vai trò ADMIN để truy cập trang kiểm duyệt.'}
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
              <span className="text-[11px] font-bold tracking-[0.16em] text-cview-primary">ADMIN CONSOLE</span>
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
            <span aria-disabled="true" title="Chưa có trang quản lý riêng" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/50 lg:flex lg:w-full lg:items-center lg:py-3">
              Ứng viên
            </span>
            <span aria-disabled="true" title="Chưa có trang quản lý riêng" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/50 lg:flex lg:w-full lg:items-center lg:py-3">
              Nhà tuyển dụng
            </span>
            <Link to="/admin/dashboard#security" className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3">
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
                Quản trị CView <span className="text-cview-dark/40">/ Kiểm duyệt tin</span>
              </div>
              <div className="mt-1 text-xs text-cview-dark/50">
                {lastUpdated
                  ? `Tải dữ liệu lúc ${lastUpdated.toLocaleString('vi-VN')}`
                  : `Cập nhật mẫu: ${stats.header.lastUpdated}`}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-cview-dark/10 bg-white px-4 py-2 text-xs font-semibold text-cview-dark/70">Toàn hệ thống</span>
              <span className="rounded-full bg-cview-mint px-4 py-2 text-xs font-bold text-cview-primary">{user?.username || 'Quản trị viên'}</span>
            </div>
          </header>

          {/* Title & Actions */}
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">Kiểm duyệt tin</h2>
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Khoảng thời gian hàng đợi"
                value={dateRange}
                onChange={(event) => {
                  setDateRange(event.target.value)
                  setDateRangeAnchor(Date.now())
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
                onClick={fetchPendingJobs}
                disabled={loadingList}
                className="rounded-xl border border-cview-dark/10 bg-white px-4 py-2.5 text-xs font-bold text-cview-dark disabled:opacity-50"
              >
                {loadingList ? 'Đang tải...' : 'Làm mới'}
              </button>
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
          {errorMessage && !rejectTarget && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {isUsingMockData && (
            <div className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm font-semibold text-amber-900">
              Dữ liệu mẫu — thao tác kiểm duyệt chỉ khả dụng khi kết nối được API.
            </div>
          )}

          {/* 1. KHỐI 4 STAT CARDS TRÊN CÙNG */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tin PENDING</div>
              <div className="text-3xl font-extrabold text-cview-dark">{totalPending.toLocaleString('vi-VN')}</div>
            </div>
            <div className="rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-accent">Quá SLA trong danh sách</div>
              <div className="text-3xl font-extrabold text-cview-accent">{overdueCount}</div>
              {!isUsingMockData && (
                <div className="mt-1 text-[10px] text-cview-dark/50">Trong {dateFilteredJobs.length} tin đã tải</div>
              )}
            </div>
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/40 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đã duyệt trong tháng</div>
              <div className="text-3xl font-extrabold text-cview-primary">
                {isUsingMockData ? stats.topCards.approvedMonth : '—'}
              </div>
              {!isUsingMockData && <div className="mt-1 text-[10px] text-cview-dark/50">API chưa cung cấp thống kê lịch sử</div>}
            </div>
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Từ chối trong tháng</div>
              <div className="text-3xl font-extrabold text-cview-dark">
                {isUsingMockData ? stats.topCards.rejectedMonth : '—'}
              </div>
              {!isUsingMockData && <div className="mt-1 text-[10px] text-cview-dark/50">API chưa cung cấp thống kê lịch sử</div>}
            </div>
          </div>

          {/* 2. KHỐI BIỂU ĐỒ GIỮA (QUYẾT ĐỊNH & TOP LÝ DO TỪ CHỐI) */}
          <div className="mb-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
            
            {/* Thẻ Quyết định kiểm duyệt trong tháng */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-1 text-base font-extrabold text-cview-dark">Quyết định kiểm duyệt trong tháng</h3>
              {isUsingMockData ? (
                <>
                  <p className="mb-6 text-xs text-cview-dark/50">01–25/11/2026 · {stats.decisionMonth.total} tin đã có quyết định · dữ liệu mẫu</p>
                  <div className="mb-4 flex items-baseline justify-between">
                    <div>
                      <span className="text-3xl font-extrabold text-cview-primary">{stats.decisionMonth.approvedPercent}%</span>
                      <div className="text-xs font-semibold text-cview-dark/60">{stats.decisionMonth.approvedCount} tin APPROVED</div>
                    </div>
                    <div className="text-right">
                      <span className="text-3xl font-extrabold text-cview-accent">{stats.decisionMonth.rejectedPercent}%</span>
                      <div className="text-xs font-semibold text-cview-dark/60">{stats.decisionMonth.rejectedCount} tin REJECTED</div>
                    </div>
                  </div>
                  <div
                    role="img"
                    aria-label={`${stats.decisionMonth.approvedPercent}% đã duyệt, ${stats.decisionMonth.rejectedPercent}% bị từ chối`}
                    className="flex h-4 w-full overflow-hidden rounded-full bg-cview-dark/10"
                  >
                    <div className="h-full bg-cview-primary transition-all duration-500" style={{ width: `${stats.decisionMonth.approvedPercent}%` }}></div>
                    <div className="h-full bg-cview-accent/60 transition-all duration-500" style={{ width: `${stats.decisionMonth.rejectedPercent}%` }}></div>
                  </div>
                </>
              ) : (
                <p className="mt-6 rounded-xl bg-cview-background p-4 text-sm text-cview-dark/60">
                  Chưa có API thống kê quyết định kiểm duyệt theo thời gian.
                </p>
              )}
            </div>

            {/* Thẻ Top lý do từ chối */}
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-6 shadow-sm">
              <h3 className="mb-1 text-base font-extrabold text-cview-dark">Top lý do từ chối</h3>
              {isUsingMockData ? (
                <div className="mt-4 space-y-3">
                  {stats.rejectReasons.map((item) => (
                    <div key={item.label}>
                      <div className="mb-1 flex justify-between text-xs">
                        <span className="font-semibold text-cview-dark/80">{item.label}</span>
                        <span className="font-bold text-cview-dark/50">{item.count} tin ({item.percent}%)</span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-cview-dark/10">
                        <div className="h-full bg-cview-primary/40" style={{ width: `${item.percent}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-4 rounded-xl bg-cview-background p-4 text-sm text-cview-dark/60">
                  Chưa có API thống kê lý do từ chối.
                </p>
              )}
            </div>

          </div>

          {/* 3. KHỐI HÀNG ĐỢI KIỂM DUYỆT TUYỂN DỤNG */}
          <section className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <h3 className="mb-4 text-lg font-extrabold text-cview-dark">Hàng đợi kiểm duyệt tuyển dụng</h3>

            {/* Thanh Bộ lọc & Tìm kiếm */}
            <div className="mb-5 flex flex-wrap items-center gap-3">
              <input
                type="text"
                aria-label="Tìm theo vị trí hoặc công ty"
                placeholder="Tìm vị trí / công ty..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="min-w-[200px] flex-1 rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />
              <span className="rounded-xl bg-cview-mint/50 px-3 py-2 text-xs font-bold text-cview-primary">
                Trạng thái: PENDING
              </span>
              <select
                aria-label="Lọc theo trạng thái SLA"
                value={slaFilter}
                onChange={(e) => setSlaFilter(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="ALL">SLA: Tất cả</option>
                <option value="OVERDUE">Quá SLA 24h</option>
              </select>
              <select
                aria-label="Lọc theo lĩnh vực"
                value={domainFilter}
                onChange={(event) => setDomainFilter(event.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="ALL">Lĩnh vực: Tất cả</option>
                {availableDomains.map((domain) => (
                  <option key={domain} value={domain}>{domain}</option>
                ))}
              </select>
              <select
                aria-label="Sắp xếp hàng đợi"
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/70"
              >
                <option value="OLDEST">Chờ lâu nhất</option>
                <option value="NEWEST">Mới gửi gần đây</option>
              </select>
            </div>

            {/* Bảng danh sách bài đăng */}
            <p className="mb-3 text-xs text-cview-dark/50">
              Hiển thị {filteredJobs.length} tin phù hợp trong {dateFilteredJobs.length} tin thuộc khoảng thời gian đã chọn.
              {!isUsingMockData && totalPending > jobsList.length && ` Đang tải tối đa ${jobsList.length} tin mới nhất trên tổng ${totalPending}.`}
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
                  ) : filteredJobs.length > 0 ? (
                    filteredJobs.map((job) => {
                      const jobId = job.id || job.job_id
                      const overdue = isJobOverdue(job, dateRangeAnchor)
                      const salary = getJobSalary(job)
                      return (
                        <tr key={jobId} className="transition-colors hover:bg-cview-mint/20">
                          <td className="py-3.5 px-3">
                            <div className="font-bold text-cview-dark">{job.position || job.title}</div>
                            <div className="text-[10px] text-cview-dark/45">{jobId}</div>
                          </td>
                          <td className="py-3.5 px-3">
                            <div className="font-semibold">{job.company || job.company_name || 'Doanh nghiệp'}</div>
                            <div className={`text-[10px] ${job.verified === true ? 'font-semibold text-cview-primary' : 'text-amber-700'}`}>
                              {job.verified === true
                                ? '✓ MST đã xác thực'
                                : job.verified === false
                                  ? 'MST chưa xác thực'
                                  : 'Chưa có dữ liệu xác thực'}
                            </div>
                          </td>
                          <td className="py-3.5 px-3 font-medium">{salary}</td>
                          <td className="py-3.5 px-3">
                            <div>{job.timeSent || (job.created_at ? new Date(job.created_at).toLocaleDateString('vi-VN') : '—')}</div>
                            <div className={`text-[10px] font-bold ${overdue ? 'text-cview-accent' : 'text-cview-dark/45'}`}>
                              {job.slaText || (overdue ? 'Quá SLA 24 giờ' : 'Trong hạn SLA')}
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
                                disabled={isUsingMockData || loadingList || submittingJobId !== null}
                                onClick={() => handleApprove(jobId)}
                                className="rounded-lg bg-cview-mint px-3 py-1.5 text-[11px] font-bold text-cview-primary hover:bg-cview-primary/15 disabled:cursor-not-allowed disabled:opacity-50"
                              >
                                {submittingJobId === jobId ? 'Đang xử lý...' : '✓ Duyệt'}
                              </button>
                              {/* Nút Từ chối */}
                              <button
                                type="button"
                                disabled={isUsingMockData || loadingList || submittingJobId !== null}
                                onClick={() => {
                                  setRejectTarget(job)
                                  setSelectedReasonOption('')
                                  setCustomRejectReason('')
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

          </section>

        </div>
      </main>

      {/* MODAL 1: XEM NHANH JD */}
      {viewingJob && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-cview-dark/40 p-4 backdrop-blur-xs">
          <div role="dialog" aria-modal="true" aria-labelledby="job-preview-title" className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between border-b border-cview-dark/10 pb-3">
              <div>
                <h3 id="job-preview-title" className="text-lg font-extrabold text-cview-dark">{viewingJob.position || viewingJob.title}</h3>
                <p className="text-xs font-semibold text-cview-primary">{viewingJob.company || viewingJob.company_name}</p>
              </div>
              <button type="button" aria-label="Đóng xem nhanh" onClick={() => setViewingJob(null)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>
            
            <div className="my-4 space-y-3 text-xs">
              <div>
                <span className="font-bold text-cview-dark">Mức lương:</span> {viewingJob.salary || 'Thỏa thuận'}
              </div>
              <div>
                <span className="font-bold text-cview-dark">Mô tả công việc:</span>
                <p className="mt-1 text-cview-dark/70">{viewingJob.job_description || viewingJob.description || 'Chưa có mô tả chi tiết.'}</p>
              </div>
              <div>
                <span className="font-bold text-cview-dark">Yêu cầu ứng viên:</span>
                <p className="mt-1 text-cview-dark/70">{viewingJob.requirements || 'Chưa có yêu cầu chi tiết.'}</p>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setViewingJob(null)}
                className="rounded-xl border border-cview-dark/15 px-4 py-2 text-xs font-bold text-cview-dark/70"
              >
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 2: TỪ CHỐI BÀI ĐĂNG + LỌC LÝ DO NHANH */}
      {rejectTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-cview-dark/40 p-4 backdrop-blur-xs">
          <form
            onSubmit={handleRejectSubmit}
            role="dialog"
            aria-modal="true"
            aria-labelledby="reject-job-title"
            className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl"
          >
            <h3 id="reject-job-title" className="text-lg font-extrabold text-cview-dark">Từ chối tin tuyển dụng</h3>
            <p className="mt-1 text-xs text-cview-dark/60">{rejectTarget.position || rejectTarget.title}</p>

            <div className="mt-4 block text-xs font-bold text-cview-dark">Chọn lý do từ chối:</div>
            <div className="mt-2 space-y-2 text-xs">
              {stats.rejectReasons.map((reason) => (
                <label key={reason.label} className="flex items-center gap-2 rounded-xl border border-cview-dark/10 p-2.5 cursor-pointer hover:bg-cview-mint/20">
                  <input
                    type="radio"
                    name="rejectReason"
                    value={reason.label}
                    checked={selectedReasonOption === reason.label}
                    onChange={(e) => setSelectedReasonOption(e.target.value)}
                    className="accent-cview-accent"
                  />
                  <span className="font-medium text-cview-dark">{reason.label}</span>
                </label>
              ))}
              <label className="flex items-center gap-2 rounded-xl border border-cview-dark/10 p-2.5 cursor-pointer hover:bg-cview-mint/20">
                <input
                  type="radio"
                  name="rejectReason"
                  value="Khác"
                  checked={selectedReasonOption === 'Khác'}
                  onChange={(e) => setSelectedReasonOption(e.target.value)}
                  className="accent-cview-accent"
                />
                <span className="font-medium text-cview-dark">Khác (Nhập chi tiết bên dưới)</span>
              </label>
            </div>

            {(selectedReasonOption === 'Khác' || !selectedReasonOption) && (
              <textarea
                id="custom-rejection-reason"
                rows={3}
                required={selectedReasonOption === 'Khác'}
                value={customRejectReason}
                onChange={(e) => setCustomRejectReason(e.target.value)}
                aria-label="Lý do từ chối khác"
                placeholder="Nhập ghi chú hoặc lý do chi tiết..."
                className="mt-3 w-full rounded-xl border border-cview-dark/15 p-3 text-xs outline-none focus:border-cview-accent"
              />
            )}
            {errorMessage && (
              <div role="alert" className="mt-3 rounded-xl bg-cview-accent/10 p-3 text-xs font-semibold text-cview-accent">
                {errorMessage}
              </div>
            )}

            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => {
                  setRejectTarget(null)
                  setErrorMessage('')
                }}
                disabled={submittingJobId !== null}
                className="rounded-xl border border-cview-dark/15 px-4 py-2 text-xs font-bold text-cview-dark/70"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={submittingJobId !== null || isUsingMockData}
                className="rounded-xl bg-cview-accent px-4 py-2 text-xs font-bold text-white hover:bg-cview-accent/90 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {submittingJobId ? 'Đang xử lý...' : 'Xác nhận từ chối'}
              </button>
            </div>
          </form>
        </div>
      )}

    </div>
  )
}