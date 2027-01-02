import { useState, useEffect, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import {
  deleteRecruiterJob,
  getRecruiterJobApplications,
  getRecruiterJobStatistics,
  openRecruiterApplicationResume,
  setApplicationPotential,
} from '../services/recruiterService'
import logoCView from '../assets/logo-cview.png'
import NotificationBell from '../components/NotificationBell'
import RecruiterReachChart from '../components/RecruiterReachChart'
import ConfirmDeleteModal from '../components/ConfirmDeleteModal'

function JobTrendChart({ title, total, series, color = '#1C4D2D', ariaLabel }) {
  const safeSeries = Array.isArray(series) ? series : []
  const maxVal = Math.max(1, ...safeSeries.map((d) => Number(d.count || 0)))
  const chartW = 520
  const chartH = 120
  const padL = 24
  const padR = 18
  const padT = 18
  const padB = 24
  const plotW = chartW - padL - padR
  const plotH = chartH - padT - padB
  const barStep = safeSeries.length > 0 ? plotW / safeSeries.length : plotW
  const barW = Math.max(4, Math.min(22, barStep * 0.58))
  const minLabelSpacing = 40
  const labelStep = Math.max(1, Math.ceil(minLabelSpacing / Math.max(1, barStep)))
  const lastIdx = safeSeries.length - 1

  return (
    <div className="rounded-xl border border-gray-100 bg-gray-50/50 p-3">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-semibold text-gray-700">{title}</span>
        <span className="text-[11px] text-gray-400">
          Tổng: {Number(total || 0).toLocaleString('vi-VN')} lượt
        </span>
      </div>
      <svg
        viewBox={`0 0 ${chartW} ${chartH}`}
        className="w-full h-32 overflow-visible"
        role="img"
        aria-label={ariaLabel}
      >
        <line
          x1={padL}
          y1={padT + plotH}
          x2={chartW - padR}
          y2={padT + plotH}
          stroke="#E5E7EB"
          strokeWidth="1"
        />
        {safeSeries.map((pt, idx) => {
          const val = Number(pt.count || 0)
          const h = maxVal > 0 ? (val / maxVal) * plotH : 0
          const x = padL + idx * barStep + (barStep - barW) / 2
          const y = padT + plotH - h
          const showLabel =
            idx === lastIdx ||
            (idx % labelStep === 0 && (lastIdx - idx) * barStep >= minLabelSpacing)
          return (
            <g key={pt.date || idx}>
              <title>{`${pt.label}: ${val} lượt`}</title>
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(val > 0 ? 3 : 0, h)}
                rx="3"
                fill={val > 0 ? color : '#E5E7EB'}
              />
              {val > 0 && (
                <text
                  x={x + barW / 2}
                  y={y - 4}
                  textAnchor="middle"
                  fontSize="9"
                  fontWeight="600"
                  fill={color}
                >
                  {val}
                </text>
              )}
              {showLabel && (
                <text
                  x={x + barW / 2}
                  y={chartH - 6}
                  textAnchor="middle"
                  fontSize="9"
                  fill="#6B7280"
                >
                  {pt.label}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function formatJobSalary(job) {
  if (!job || job.isSalaryNegotiable) return 'Thỏa thuận'
  const min = Number(job.salaryMin)
  const max = Number(job.salaryMax)
  if (min > 0 && max > 0) {
    return `${(min / 1000000).toLocaleString('vi-VN')} - ${(max / 1000000).toLocaleString('vi-VN')} triệu VNĐ`
  }
  if (min > 0) {
    return `Từ ${(min / 1000000).toLocaleString('vi-VN')} triệu VNĐ`
  }
  if (max > 0) {
    return `Đến ${(max / 1000000).toLocaleString('vi-VN')} triệu VNĐ`
  }
  return 'Thỏa thuận'
}

export default function RecruiterDashboardPage() {
  const { user, isAuthenticated, loading: authLoading, logout } = useAuth()
  const navigate = useNavigate()
  const isRecruiter = isAuthenticated && (user?.roles?.includes('RECRUITER') || user?.roles?.includes('ADMIN'))

  // Trạng thái kết nối CSDL thực tế
  const [isDbConnected, setIsDbConnected] = useState(false)
  const [loadingJobs, setLoadingJobs] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  // Danh sách tin tuyển dụng từ CSDL
  const [jobs, setJobs] = useState([])
  const [totalDbCount, setTotalDbCount] = useState(0)
  const [dbStats, setDbStats] = useState(null)

  // Bộ lọc trạng thái ở bảng: 'ALL' | 'PENDING' | 'APPROVED' | 'REJECTED'
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [currentPage, setCurrentPage] = useState(1)
  const itemsPerPage = 3 // 3 tin mỗi trang 

  // Modal chi tiết
  const [selectedJob, setSelectedJob] = useState(null)
  const [deletingJobId, setDeletingJobId] = useState(null)
  const [jobToDelete, setJobToDelete] = useState(null)
  const [deleteJobError, setDeleteJobError] = useState('')
  const [jobStats, setJobStats] = useState(null)
  const [jobStatsPeriod, setJobStatsPeriod] = useState('14d')
  const [loadingJobStats, setLoadingJobStats] = useState(false)
  const [jobStatsError, setJobStatsError] = useState('')
  const [jobApplications, setJobApplications] = useState([])
  const [loadingApplications, setLoadingApplications] = useState(false)
  const [selectedApplicant, setSelectedApplicant] = useState(null)
  const [applicationFilter, setApplicationFilter] = useState('ALL')
  const [togglingApplicationId, setTogglingApplicationId] = useState(null)
  const [applicationError, setApplicationError] = useState('')

  const fetchJobStatsForModal = useCallback(async (jobId, period) => {
    setLoadingJobStats(true)
    setJobStatsError('')
    try {
      const data = await getRecruiterJobStatistics(jobId, period)
      setJobStats(data)
    } catch {
      setJobStatsError('Không thể tải thống kê chi tiết bài đăng.')
      setJobStats(null)
    } finally {
      setLoadingJobStats(false)
    }
  }, [])

  const handleOpenJobDetail = useCallback(async (item) => {
    setSelectedJob(item)
    setJobStats(null)
    setJobStatsError('')
    setJobStatsPeriod('14d')
    setJobApplications([])
    setSelectedApplicant(null)
    if (!item || item.status !== 'APPROVED' || !item.id) {
      setLoadingJobStats(false)
      setLoadingApplications(false)
      return
    }
    setLoadingApplications(true)
    await Promise.all([
      fetchJobStatsForModal(item.id, '14d'),
      getRecruiterJobApplications(item.id)
        .then((res) => setJobApplications(Array.isArray(res?.items) ? res.items : []))
        .catch(() => setJobApplications([]))
        .finally(() => setLoadingApplications(false)),
    ])
  }, [fetchJobStatsForModal])

  const handleChangeJobStatsPeriod = useCallback(async (nextPeriod) => {
    setJobStatsPeriod(nextPeriod)
    if (!selectedJob || selectedJob.status !== 'APPROVED' || !selectedJob.id) return
    await fetchJobStatsForModal(selectedJob.id, nextPeriod)
  }, [selectedJob, fetchJobStatsForModal])

  // 2. Hàm gọi API lấy danh sách tin tuyển dụng thực tế của Nhà tuyển dụng từ CSDL
  const fetchMyJobsFromDb = useCallback(async () => {
    if (!isRecruiter) return
    setLoadingJobs(true)
    setErrorMessage('')

    try {
      // Query param lọc theo trạng thái duyệt nếu người dùng chọn
      const params = new URLSearchParams()
      params.append('page', String(currentPage))
      params.append('limit', String(itemsPerPage))
      if (statusFilter !== 'ALL') {
        params.append('approval_status', statusFilter)
      }

      const res = await apiRequest(`/jobs/my-jobs?${params.toString()}`)

      // Đã kết nối thành công với Backend & DB
      setIsDbConnected(true)

      if (res && res.items) {
        setTotalDbCount(res.total || 0)
        const mapped = res.items.map((item) => ({
          id: item.job_id,
          title: item.title,
          createdAt: item.created_at
            ? new Date(item.created_at).toLocaleDateString('vi-VN')
            : 'Mới đăng',
          status: item.approval_status || 'PENDING',
          statusLabel:
            item.approval_status === 'APPROVED'
              ? 'Đã duyệt'
              : item.approval_status === 'REJECTED'
                ? 'Từ chối'
                : 'Chờ duyệt',
          rejectionReason: item.rejection_reason || null,
          domain: (item.domains && item.domains[0]?.domain_name) || 'Chưa phân loại',
          isSalaryNegotiable: Boolean(item.is_salary_negotiable),
          salaryMin: item.salary_min ?? null,
          salaryMax: item.salary_max ?? null,
          city: (item.address && item.address.city) || 'Toàn quốc',
          skills: (item.skills && item.skills.map((s) => s.skill_name)) || [],
          description: item.job_description || '',
          requirements: item.requirements || '',
          benefits: item.benefits || '',
          views: item.view_count || item.views || 0,
        }))
        setJobs(mapped)
      }
    } catch (err) {
      setIsDbConnected(false)
      setJobs([])
      setTotalDbCount(0)
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMessage(err?.message || 'Không thể tải danh sách tin tuyển dụng từ máy chủ.')
      }
    } finally {
      setLoadingJobs(false)
    }
  }, [currentPage, statusFilter, isRecruiter])

  const fetchMyJobStats = useCallback(async () => {
    if (!isRecruiter) return
    try {
      const [firstPage, reachStats] = await Promise.all([
        apiRequest('/jobs/my-jobs?page=1&limit=100'),
        apiRequest('/recruiter/statistics').catch(() => null),
      ])
      const pageCount = Math.ceil((firstPage.total || 0) / 100)
      const remainingPages = await Promise.all(
        Array.from({ length: Math.max(0, pageCount - 1) }, (_, index) =>
          apiRequest(`/jobs/my-jobs?page=${index + 2}&limit=100`)
        )
      )
      const allJobs = [firstPage, ...remainingPages].flatMap((page) => page.items || [])
      const totalReach = Number(reachStats?.summary?.reach?.['Tháng']?.total ?? 0)
      const totalCount = firstPage.total || allJobs.length

      setDbStats({
        total: totalCount,
        pending: allJobs.filter((job) => job.approval_status === 'PENDING').length,
        avgViews: totalCount > 0 ? Math.round(totalReach / totalCount) : 0,
      })
    } catch (err) {
      setDbStats(null)
      console.warn('Lỗi tải thống kê tin tuyển dụng:', err)
    }
  }, [isRecruiter])

  // Kích hoạt nạp dữ liệu khi đổi trang hoặc đổi bộ lọc trạng thái
  useEffect(() => {
    const timer = setTimeout(() => {
      fetchMyJobsFromDb()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchMyJobsFromDb])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchMyJobStats()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchMyJobStats])

  // Lắng nghe phím ESC để đóng Modal
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === "Escape") {
        setSelectedJob(null)
      }
    }
    window.addEventListener("keydown", handleKeyDown)
    return () => window.removeEventListener("keydown", handleKeyDown)
  }, [])

  // Khóa cuộn trang khi Modal chi tiết đang mở
  useEffect(() => {
    document.body.style.overflow = selectedJob ? "hidden" : "unset"
    return () => {
      document.body.style.overflow = "unset"
    }
  }, [selectedJob])

  // Phân trang dữ liệu
  const totalPages = Math.ceil((isDbConnected ? totalDbCount : jobs.length) / itemsPerPage) || 1
  const startIndex = (currentPage - 1) * itemsPerPage
  const currentJobs = isDbConnected ? jobs : jobs.slice(startIndex, startIndex + itemsPerPage)

  // Tính toán số liệu thống kê THỰC TẾ từ danh sách tin
  const dynamicTotalJobs = isDbConnected ? (dbStats?.total ?? 0) : 0
  const dynamicPendingJobs = isDbConnected ? (dbStats?.pending ?? 0) : 0
  const dynamicAvgViews = isDbConnected ? (dbStats?.avgViews ?? 0) : 0
  const listTotalJobs = isDbConnected ? totalDbCount : 0

  const recruiterName = user?.full_name || user?.username || 'Nhà tuyển dụng'
  const currentMonthLabel = new Date().toLocaleDateString('vi-VN', { month: 'long', year: 'numeric' })

  if (authLoading) {
    return (
      <main className="mx-auto max-w-[1160px] px-6 py-16 text-center text-sm text-[#1A241E]/60">
        Đang kiểm tra quyền truy cập...
      </main>
    )
  }

  if (!isRecruiter) {
    return (
      <main className="mx-auto max-w-[720px] px-6 py-12">
        <div className="rounded-3xl border border-[#1A241E]/10 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-extrabold text-[#1A241E]">Khu vực Nhà tuyển dụng</h1>
          <p className="mt-2 text-sm text-[#1A241E]/65">
            {isAuthenticated
              ? 'Tài khoản hiện tại không có quyền truy cập trang quản lý nhà tuyển dụng.'
              : 'Vui lòng đăng nhập bằng tài khoản Nhà tuyển dụng (RECRUITER) để tiếp tục.'}
          </p>
          {!isAuthenticated && (
            <div className="mt-6 flex justify-center">
              <Link
                to="/recruiter/login"
                className="rounded-xl bg-[#1E5631] px-5 py-2.5 text-sm font-bold !text-white transition hover:bg-[#1E5631]/90"
              >
                Đi tới trang Đăng nhập Nhà tuyển dụng
              </Link>
            </div>
          )}
        </div>
      </main>
    )
  }

  return (
    <div className="min-h-screen bg-transparent text-[#1A241E] font-['Manrope',sans-serif]">
      {/* =========================================================================
          HEADER DÀNH RIÊNG CHO NHÀ TUYỂN DỤNG (ĐỒNG BỘ STYLE NAVBAR TRANG CHỦ)
      ========================================================================= */}
      <header className="relative z-50 w-full bg-transparent">
        <nav
          aria-label="Điều hướng Nhà tuyển dụng"
          className="mx-auto flex max-w-[1200px] items-center justify-between px-6 py-3 md:px-10 lg:px-12"
        >
          {/* Logo CView */}
          <Link to="/" aria-label="CView - Trang chủ" className="shrink-0">
            <img
              src={logoCView}
              alt="CView"
              className="w-[115px] h-auto object-contain"
            />
          </Link>

          {/* Navigation Links */}
          <div className="hidden md:flex items-center gap-8 lg:gap-10">
            <Link
              to="/"
              className="relative py-1.5 font-semibold transition-colors whitespace-nowrap text-[15px] lg:text-[16px] text-[#1A241E] hover:text-[#4CAF50]"
            >
              Trang chủ
            </Link>

            <Link
              to="/recruiter/dashboard"
              aria-current="page"
              className="relative py-1.5 font-semibold transition-colors whitespace-nowrap text-[15px] lg:text-[16px] text-[#1E5631]"
            >
              Tổng quan
              <span className="absolute bottom-0 left-0 h-[3px] w-full rounded-full bg-[#4CAF50]" />
            </Link>

            <Link
              to="/recruiter/post-job"
              className="relative py-1.5 font-semibold transition-colors whitespace-nowrap text-[15px] lg:text-[16px] text-[#1A241E] hover:text-[#4CAF50]"
            >
              Đăng tuyển
            </Link>
          </div>

          {/* Action Cluster: [Profile] | [Đăng xuất] */}
          <div className="hidden md:flex items-center gap-2.5">
              {/* Chuông thông báo */}
              <NotificationBell />
              {/* Thông tin tài khoản */}
            <Link
              to="/recruiter/account"
              className="flex items-center gap-2 rounded-full bg-[#E6FADD] px-3.5 py-1.5 border border-[#4CAF50]/30 shadow-sm transition hover:bg-[#d8f5cb]"
            >
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#1E5631] text-xs font-bold text-white uppercase">
                {recruiterName[0] || 'A'}
              </div>
              <div className="min-w-0 text-left">
                <div className="truncate text-xs font-bold text-[#1E5631] leading-tight">
                  {recruiterName}
                </div>
                <div className="text-[10px] text-gray-500 font-medium">
                  RECRUITER
                </div>
              </div>
            </Link>

            {isAuthenticated ? (
              <button
                type="button"
                onClick={() => {
                  logout()
                  navigate('/recruiter/login')
                }}
                className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-1.5 text-xs font-semibold text-red-600 transition-colors hover:bg-red-100"
              >
                Đăng xuất
              </button>
            ) : (
              <Link
                to="/recruiter/login"
                className="rounded-lg border border-[#1E5631] px-3.5 py-1.5 text-xs font-semibold text-[#1A241E] transition-colors hover:bg-[#E6FADD]"
              >
                Đăng nhập
              </Link>
            )}
          </div>
        </nav>
      </header>

      {/* =========================================================================
          NỘI DUNG CHÍNH
      ========================================================================= */}
      <main className="mx-auto max-w-[1120px] px-6 py-6 md:px-10 lg:px-12">
        {/* =======================================================================
           TỔNG QUAN TUYỂN DỤNG
        ======================================================================= */}
        <div>
            {/* Tiêu đề & Chọn thời gian */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
              <div>
                <h1 className="text-2xl lg:text-3xl font-extrabold text-[#1A241E] tracking-tight">
                  Tổng quan tuyển dụng
                </h1>
                <p className="mt-1 text-sm text-gray-500">
                  Chào {recruiterName.split(' ').slice(-1)[0] || 'bạn'}, cùng CView tìm kiếm những ứng viên phù hợp nhất.
                </p>
              </div>

              {/* Tháng hiện tại */}
              <div className="flex items-center gap-2 rounded-xl border border-gray-200/80 bg-white px-4 py-2 text-sm font-semibold text-gray-700 shadow-xs w-fit capitalize">
                <svg className="h-4 w-4 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span>{currentMonthLabel}</span>
              </div>
            </div>

            {errorMessage && (
              <div role="alert" className="mb-5 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm font-semibold text-red-700">
                {errorMessage}
              </div>
            )}

            {/* 3 Thẻ chỉ số KPI (Stat Cards - ĐỌC ĐỘNG TỪ CSDL) */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-6">
              {/* Card 1: Tổng tin đã đăng */}
              <div className="flex items-center justify-between rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                <div>
                  <div className="text-xs font-semibold text-gray-500">Tổng tin đã đăng</div>
                  <div className="mt-1.5 text-2xl sm:text-3xl font-extrabold text-[#1A241E]">{dynamicTotalJobs}</div>
                  <div className="mt-1 text-xs text-gray-400">Tất cả tin tuyển dụng</div>
                </div>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#E6FADD] text-[#1E5631]">
                  <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                  </svg>
                </div>
              </div>

              {/* Card 2: Tin đang chờ duyệt */}
              <div className="flex items-center justify-between rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                <div>
                  <div className="text-xs font-semibold text-gray-500">Tin đang chờ duyệt</div>
                  <div className="mt-1.5 text-2xl sm:text-3xl font-extrabold text-[#1A241E]">{dynamicPendingJobs}</div>
                  <div className="mt-1 text-xs text-gray-400">Đang được CView xét duyệt</div>
                </div>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-500">
                  <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
              </div>

              {/* Card 3: Lượt xem trung bình */}
              <div className="flex items-center justify-between rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                <div>
                  <div className="text-xs font-semibold text-gray-500">Lượt xem trung bình</div>
                  <div className="mt-1.5 text-2xl sm:text-3xl font-extrabold text-[#1A241E]">{dynamicAvgViews}</div>
                  <div className="mt-1 text-xs text-gray-400">Trên mỗi tin tuyển dụng</div>
                </div>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-500">
                  <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                </div>
              </div>
            </div>
            {/* BIỂU ĐỒ LƯỢT TIẾP CẬN */}
            <div className="mb-8">
              <RecruiterReachChart />
            </div>

            {/* Bảng Tin tuyển dụng của bạn (DỮ LIỆU TỪ POSTGRESQL) */}
            <div className="rounded-2xl border border-gray-100 bg-white p-5 lg:p-6 shadow-sm mb-10">
              {/* Header của Card Danh sách */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-gray-100">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-lg lg:text-xl font-bold text-[#1A241E]">Tin tuyển dụng của bạn</h2>
                    <span className="rounded-full bg-[#E6FADD] px-2.5 py-0.5 text-xs font-bold text-[#1E5631]">
                      {listTotalJobs}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-400">
                    Theo dõi trạng thái và quản lý các tin tuyển dụng đã đăng trong CSDL.
                  </p>
                </div>

                {/* Dropdown Lọc trạng thái (Gửi trực tiếp lên API CSDL) */}
                <div className="relative">
                  <select
                    value={statusFilter}
                    onChange={(e) => {
                      setStatusFilter(e.target.value)
                      setCurrentPage(1)
                    }}
                    className="appearance-none rounded-xl border border-gray-200 bg-white px-4 py-2 pr-9 text-xs font-semibold text-gray-700 shadow-2xs hover:border-gray-300 focus:outline-none focus:ring-1 focus:ring-emerald-500 cursor-pointer"
                  >
                    <option value="ALL">Tất cả trạng thái</option>
                    <option value="PENDING">Chờ duyệt</option>
                    <option value="APPROVED">Đã duyệt</option>
                    <option value="REJECTED">Từ chối</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-gray-400">
                    <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
                    </svg>
                  </div>
                </div>
              </div>

              {/* Bảng dữ liệu */}
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead>
                    <tr className="text-xs font-medium text-gray-400 border-b border-gray-100">
                      <th className="py-4 font-normal">Tên công việc</th>
                      <th className="py-4 font-normal">Ngày đăng</th>
                      <th className="py-4 font-normal">Trạng thái</th>
                      <th className="py-4 font-normal text-right">Hành động</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-50 text-sm">
                    {loadingJobs ? (
                      <tr>
                        <td colSpan={4} className="py-12 text-center text-gray-400 text-sm">
                          <span className="inline-block animate-spin mr-2">🔄</span> Đang nạp dữ liệu từ PostgreSQL...
                        </td>
                      </tr>
                    ) : currentJobs.length > 0 ? (
                      currentJobs.map((item) => (
                        <tr key={item.id} className="hover:bg-gray-50/50 transition-colors">
                          {/* Tên công việc */}
                          <td className="py-4 font-semibold text-[#1A241E]">
                            <div>{item.title}</div>
                            <div className="text-[11px] text-gray-400 font-normal">{item.domain} · {item.city}</div>
                          </td>

                          {/* Ngày đăng */}
                          <td className="py-4 text-xs text-gray-500 font-medium">
                            {item.createdAt}
                          </td>

                          {/* Trạng thái */}
                          <td className="py-4">
                            {item.status === 'PENDING' && (
                              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEF3C7] px-3 py-1 text-xs font-medium text-[#B45309]">
                                <span className="h-1.5 w-1.5 rounded-full bg-[#D97706]" />
                                Chờ duyệt
                              </span>
                            )}
                            {item.status === 'APPROVED' && (
                              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-medium text-[#15803D]">
                                <span className="h-1.5 w-1.5 rounded-full bg-[#16A34A]" />
                                Đã duyệt
                              </span>
                            )}
                            {item.status === 'REJECTED' && (
                              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEE2E2] px-3 py-1 text-xs font-medium text-[#B91C1C]">
                                <span className="h-1.5 w-1.5 rounded-full bg-[#DC2626]" />
                                Từ chối
                              </span>
                            )}
                          </td>

                          {/* Hành động */}
                          <td className="py-4 text-right">
                            <div className="inline-flex items-center justify-end gap-2">
                              <button
                                onClick={() => handleOpenJobDetail(item)}
                                className="inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-700 shadow-2xs hover:bg-gray-50 transition cursor-pointer"
                              >
                                <span>Xem chi tiết</span>
                                <svg className="h-3 w-3 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7" />
                                </svg>
                              </button>
                              <button
                                type="button"
                                disabled={deletingJobId === item.id}
                                onClick={() => {
                                  setDeleteJobError('')
                                  setJobToDelete(item)
                                }}
                                className="inline-flex items-center rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-semibold text-red-600 shadow-2xs hover:bg-red-50 transition cursor-pointer disabled:opacity-50"
                              >
                                {deletingJobId === item.id ? 'Đang xóa...' : 'Xóa'}
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={4} className="py-12 text-center text-gray-400 text-sm">
                          Không tìm thấy tin tuyển dụng nào trong CSDL phù hợp với bộ lọc.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              {/* Phân trang */}
              <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-6 mt-2 border-t border-gray-100 text-xs text-gray-500">
                <div>
                  Hiển thị {currentJobs.length} trong tổng số {listTotalJobs} tin tuyển dụng
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    disabled={currentPage === 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-500 hover:bg-gray-50 disabled:opacity-40 cursor-pointer"
                  >
                    <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 19l-7-7 7-7" />
                    </svg>
                  </button>

                  {Array.from({ length: totalPages }).map((_, i) => (
                    <button
                      key={i + 1}
                      onClick={() => setCurrentPage(i + 1)}
                      className={`flex h-8 w-8 items-center justify-center rounded-lg text-xs font-bold cursor-pointer transition ${
                        currentPage === i + 1
                          ? 'bg-[#059669] text-white shadow-xs'
                          : 'border border-gray-200 bg-white text-gray-700 hover:bg-gray-50'
                      }`}
                    >
                      {i + 1}
                    </button>
                  ))}

                  <button
                    disabled={currentPage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-500 hover:bg-gray-50 disabled:opacity-40 cursor-pointer"
                  >
                    <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7" />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          </div>
      </main>
      {/* =========================================================================
          MODAL XEM CHI TIẾT TIN TUYỂN DỤNG
      ========================================================================= */}
      {selectedJob && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl border border-gray-100">
            <div className="flex items-start justify-between pb-4 border-b border-gray-100">
              <div>
                <span className="text-xs text-gray-400 font-medium">Chi tiết bài đăng tuyển dụng</span>
                <h3 className="text-lg font-bold text-[#1A241E] mt-0.5">{selectedJob.title}</h3>
              </div>
              <button
                onClick={() => setSelectedJob(null)}
                className="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600 transition cursor-pointer"
              >
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="py-4 space-y-3.5 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-xs">Trạng thái:</span>
                <div>
                  {selectedJob.status === 'PENDING' && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEF3C7] px-3 py-0.5 text-xs font-semibold text-[#B45309]">
                      <span className="h-1.5 w-1.5 rounded-full bg-[#D97706]" />
                      Chờ duyệt
                    </span>
                  )}
                  {selectedJob.status === 'APPROVED' && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-3 py-0.5 text-xs font-semibold text-[#15803D]">
                      <span className="h-1.5 w-1.5 rounded-full bg-[#16A34A]" />
                      Đã duyệt
                    </span>
                  )}
                  {selectedJob.status === 'REJECTED' && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEE2E2] px-3 py-0.5 text-xs font-semibold text-[#B91C1C]">
                      <span className="h-1.5 w-1.5 rounded-full bg-[#DC2626]" />
                      Từ chối
                    </span>
                  )}
                </div>
              </div>

              {selectedJob.rejectionReason && (
                <div className="rounded-lg bg-red-50 p-3 text-xs text-red-700 border border-red-100">
                  <span className="font-bold">Lý do từ chối:</span> {selectedJob.rejectionReason}
                </div>
              )}

              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-xs">Ngành nghề:</span>
                <span className="font-semibold text-gray-800">{selectedJob.domain}</span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-xs">Mức lương:</span>
                <span className="font-semibold text-[#059669]">
                  {formatJobSalary(selectedJob)}
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-xs">Địa điểm:</span>
                <span className="font-semibold text-gray-800">{selectedJob.city}</span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-xs">Ngày đăng:</span>
                <span className="font-semibold text-gray-800">{selectedJob.createdAt}</span>
              </div>

              <div>
                <span className="block text-gray-500 text-xs mb-1.5">Kỹ năng yêu cầu:</span>
                <div className="flex flex-wrap gap-1.5">
                  {selectedJob.skills.map((s) => (
                    <span key={s} className="rounded-md bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-700">
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <span className="block text-gray-500 text-xs mb-1">Mô tả công việc:</span>
                <p className="text-xs text-gray-600 bg-gray-50 p-3 rounded-xl border border-gray-100 leading-relaxed max-h-32 overflow-y-auto whitespace-pre-line">
                  {selectedJob.description || 'Chưa cập nhật mô tả công việc.'}
                </p>
              </div>

              <div>
                <span className="block text-gray-500 text-xs mb-1">Yêu cầu công việc:</span>
                <p className="text-xs text-gray-600 bg-gray-50 p-3 rounded-xl border border-gray-100 leading-relaxed max-h-32 overflow-y-auto whitespace-pre-line">
                  {selectedJob.requirements || 'Chưa cập nhật yêu cầu công việc.'}
                </p>
              </div>

              <div>
                <span className="block text-gray-500 text-xs mb-1">Quyền lợi:</span>
                <p className="text-xs text-gray-600 bg-gray-50 p-3 rounded-xl border border-gray-100 leading-relaxed max-h-32 overflow-y-auto whitespace-pre-line">
                  {selectedJob.benefits || 'Chưa cập nhật thông tin quyền lợi.'}
                </p>
              </div>

              {selectedJob.status === 'APPROVED' && (
                <div className="pt-3 border-t border-gray-100 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#1C4D2D]">
                      Thống kê hiệu quả bài đăng
                    </span>
                    <div className="flex items-center gap-2">
                      {loadingJobStats && (
                        <span className="text-[11px] text-gray-400">Đang tải...</span>
                      )}
                      <div className="inline-flex rounded-lg border border-gray-200 bg-gray-50 p-0.5 text-[11px] font-semibold">
                        {[
                          { value: '14d', label: '14 ngày' },
                          { value: '30d', label: '30 ngày' },
                          { value: 'all', label: 'Tất cả' },
                        ].map((opt) => (
                          <button
                            key={opt.value}
                            type="button"
                            onClick={() => handleChangeJobStatsPeriod(opt.value)}
                            className={`rounded-md px-2.5 py-1 transition cursor-pointer ${
                              jobStatsPeriod === opt.value
                                ? 'bg-[#1C4D2D] text-white shadow-2xs'
                                : 'text-gray-600 hover:text-gray-900'
                            }`}
                          >
                            {opt.label}
                          </button>
                        ))}
                      </div>
                    </div>

                    {applicationError && (
                      <div
                        role="alert"
                        className="flex items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700"
                      >
                        <span>{applicationError}</span>
                        <button
                          type="button"
                          onClick={() => setApplicationError('')}
                          className="shrink-0 font-bold text-red-700 hover:underline cursor-pointer"
                        >
                          Đóng
                        </button>
                      </div>
                    )}
                  </div>

                  {jobStatsError && (
                    <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                      {jobStatsError}
                    </div>
                  )}

                  {jobStats && (
                    <>
                      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
                        <div className="rounded-xl border border-gray-100 bg-gray-50/70 p-2.5">
                          <span className="block text-[11px] text-gray-500">Lượt truy cập</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1A241E]">
                            {Number(jobStats.views_count || 0).toLocaleString('vi-VN')}
                          </span>
                        </div>
                        <div className="rounded-xl border border-gray-100 bg-gray-50/70 p-2.5">
                          <span className="block text-[11px] text-gray-500">Lượt lưu</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1A241E]">
                            {Number(jobStats.saves_count || 0).toLocaleString('vi-VN')}
                          </span>
                        </div>
                        <div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-2.5">
                          <span className="block text-[11px] text-emerald-700">Lượt ứng tuyển</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1C4D2D]">
                            {Number(jobStats.applications_count || 0).toLocaleString('vi-VN')}
                          </span>
                        </div>
                        <div className="rounded-xl border border-gray-100 bg-gray-50/70 p-2.5">
                          <span className="block text-[11px] text-gray-500">Xuất hiện tìm kiếm</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1A241E]">
                            {Number(jobStats.search_appearances_count || 0).toLocaleString('vi-VN')}
                          </span>
                        </div>
                        <div className="rounded-xl border border-gray-100 bg-gray-50/70 p-2.5">
                          <span className="block text-[11px] text-gray-500">Lượt phân tích CV</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1C4D2D]">
                            {Number(jobStats.cv_analyses_count || 0).toLocaleString('vi-VN')}
                          </span>
                        </div>
                        <div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-2.5">
                          <span className="block text-[11px] text-emerald-700">Điểm fit TB</span>
                          <span className="mt-0.5 block text-base font-bold text-[#1C4D2D]">
                            {jobStats.avg_fit_score !== null && jobStats.avg_fit_score !== undefined
                              ? `${Number(jobStats.avg_fit_score).toFixed(1)}%`
                              : '—'}
                          </span>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 gap-3">
                        <JobTrendChart
                          title={`Lượt truy cập theo thời gian (${
                            jobStatsPeriod === '14d'
                              ? '14 ngày gần nhất'
                              : jobStatsPeriod === '30d'
                                ? '30 ngày gần nhất'
                                : 'Tất cả'
                          })`}
                          total={(jobStats.views_by_date || []).reduce((acc, d) => acc + Number(d.count || 0), 0)}
                          series={jobStats.views_by_date}
                          color="#2563EB"
                          ariaLabel="Biểu đồ số lượt truy cập theo thời gian"
                        />
                        <JobTrendChart
                          title={`Lượt ứng tuyển theo thời gian (${
                            jobStatsPeriod === '14d'
                              ? '14 ngày gần nhất'
                              : jobStatsPeriod === '30d'
                                ? '30 ngày gần nhất'
                                : 'Tất cả'
                          })`}
                          total={(jobStats.applications_by_date || []).reduce((acc, d) => acc + Number(d.count || 0), 0)}
                          series={jobStats.applications_by_date}
                          color="#059669"
                          ariaLabel="Biểu đồ số lượt ứng tuyển theo thời gian"
                        />
                        <JobTrendChart
                          title={`Lượt phân tích CV theo thời gian (${
                            jobStatsPeriod === '14d'
                              ? '14 ngày gần nhất'
                              : jobStatsPeriod === '30d'
                                ? '30 ngày gần nhất'
                                : 'Tất cả'
                          })`}
                          total={(jobStats.cv_analyses_by_date || []).reduce((acc, d) => acc + Number(d.count || 0), 0)}
                          series={jobStats.cv_analyses_by_date}
                          color="#1C4D2D"
                          ariaLabel="Biểu đồ số lượt phân tích CV theo thời gian"
                        />
                      </div>
                    </>
                  )}

                  {/* Danh sách ứng viên đã ứng tuyển */}
                  <div className="pt-3 border-t border-gray-100 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-[#1C4D2D]">
                        Danh sách ứng tuyển ({jobApplications.length})
                      </span>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setApplicationFilter('ALL')}
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                            applicationFilter === 'ALL'
                              ? 'bg-[#1C4D2D] text-white'
                              : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                          }`}
                        >
                          Tất cả ({jobApplications.length})
                        </button>
                        <button
                          type="button"
                          onClick={() => setApplicationFilter('POTENTIAL')}
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                            applicationFilter === 'POTENTIAL'
                              ? 'bg-amber-500 text-white'
                              : 'bg-amber-50 text-amber-700 hover:bg-amber-100'
                          }`}
                        >
                          ★ Tiềm năng ({jobApplications.filter((a) => a.status === 'SHORTLISTED').length})
                        </button>
                        {loadingApplications && (
                          <span className="text-[11px] text-gray-400">Đang tải...</span>
                        )}
                      </div>
                    </div>

                    {applicationError && (
                      <div
                        role="alert"
                        className="flex items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700"
                      >
                        <span>{applicationError}</span>
                        <button
                          type="button"
                          onClick={() => setApplicationError('')}
                          className="shrink-0 font-bold text-red-700 hover:underline cursor-pointer"
                        >
                          Đóng
                        </button>
                      </div>
                    )}

                    {(() => {
                      const visibleApps =
                        applicationFilter === 'POTENTIAL'
                          ? jobApplications.filter((a) => a.status === 'SHORTLISTED')
                          : jobApplications
                      if (visibleApps.length === 0) {
                        return !loadingApplications ? (
                          <div className="rounded-xl border border-dashed border-gray-200 px-3 py-4 text-center text-xs text-gray-400">
                            {applicationFilter === 'POTENTIAL'
                              ? 'Chưa có CV nào được đánh dấu tiềm năng.'
                              : 'Chưa có ứng viên nào ứng tuyển bài đăng này.'}
                          </div>
                        ) : null
                      }
                      return (
                        <div className="max-h-56 space-y-2 overflow-y-auto pr-1">
                          {visibleApps.map((app) => {
                            const isPotential = app.status === 'SHORTLISTED'
                            return (
                              <div
                                key={app.application_id}
                                className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-3 py-2.5 text-xs ${
                                  isPotential
                                    ? 'border-amber-300 bg-amber-50/50'
                                    : 'border-gray-100 bg-gray-50/70'
                                }`}
                              >
                                <div className="min-w-0">
                                  <div className="flex flex-wrap items-center gap-1.5 font-bold text-[#1A241E]">
                                    <span>{app.full_name}</span>
                                    {isPotential && (
                                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                                        ★ Tiềm năng
                                      </span>
                                    )}
                                  </div>
                                  <div className="text-[11px] text-gray-500">
                                    {app.email}
                                    {app.applied_at
                                      ? ` · Nộp lúc ${new Date(app.applied_at).toLocaleString('vi-VN')}`
                                      : ''}
                                  </div>
                                  <div className="text-[11px] text-[#1C4D2D] font-medium">
                                    CV: {app.resume_title || 'CV ứng viên'}
                                  </div>
                                </div>
                                <div className="flex flex-wrap items-center gap-2 shrink-0">
                                  <button
                                    type="button"
                                    disabled={togglingApplicationId === app.application_id}
                                    onClick={async () => {
                                      setTogglingApplicationId(app.application_id)
                                      try {
                                        const res = await setApplicationPotential(app.application_id, !isPotential)
                                        const nextStatus = res?.status || (!isPotential ? 'SHORTLISTED' : 'SUBMITTED')
                                        setJobApplications((prev) =>
                                          prev.map((item) =>
                                            item.application_id === app.application_id
                                              ? { ...item, status: nextStatus }
                                              : item
                                          )
                                        )
                                        setSelectedApplicant((prev) =>
                                          prev?.application_id === app.application_id
                                            ? { ...prev, status: nextStatus }
                                            : prev
                                        )
                                      } catch {
                                        // Ignore toggle error
                                      } finally {
                                        setTogglingApplicationId(null)
                                      }
                                    }}
                                    className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition cursor-pointer disabled:opacity-50 ${
                                      isPotential
                                        ? 'border-amber-300 bg-amber-100 text-amber-800 hover:bg-amber-200'
                                        : 'border-amber-200 bg-white text-amber-700 hover:bg-amber-50'
                                    }`}
                                  >
                                    {togglingApplicationId === app.application_id
                                      ? 'Đang lưu...'
                                      : isPotential
                                        ? '★ Đã đánh dấu'
                                        : '☆ Tiềm năng'}
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => setSelectedApplicant(app)}
                                    className="rounded-lg border border-gray-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-gray-700 hover:bg-gray-100 cursor-pointer"
                                  >
                                    Xem hồ sơ
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setApplicationError('')
                                      openRecruiterApplicationResume(app.application_id).catch((err) => {
                                        setApplicationError(
                                          err?.message || 'File CV không tồn tại trên hệ thống lưu trữ.'
                                        )
                                      })
                                    }}
                                    className="rounded-lg bg-[#1C4D2D] px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-[#174426] cursor-pointer"
                                  >
                                    Xem CV (PDF)
                                  </button>
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      )
                    })()}
                  </div>
                </div>
              )}
            </div>

            {selectedApplicant && (
              <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold uppercase text-[#1C4D2D]">
                      Hồ sơ ứng viên
                    </span>
                    <h4 className="text-sm font-bold text-[#1A241E]">{selectedApplicant.full_name}</h4>
                  </div>
                  <button
                    type="button"
                    onClick={() => setSelectedApplicant(null)}
                    className="rounded px-2 py-0.5 text-gray-500 hover:bg-white cursor-pointer"
                  >
                    Đóng
                  </button>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-gray-700">
                  <div><span className="font-semibold">Email:</span> {selectedApplicant.email}</div>
                  {selectedApplicant.phone_number && (
                    <div><span className="font-semibold">SĐT:</span> {selectedApplicant.phone_number}</div>
                  )}
                  {selectedApplicant.current_job_title && (
                    <div><span className="font-semibold">Vị trí:</span> {selectedApplicant.current_job_title}</div>
                  )}
                  <div>
                    <span className="font-semibold">Kinh nghiệm:</span> {selectedApplicant.years_of_experience} năm
                  </div>
                  {selectedApplicant.city && (
                    <div><span className="font-semibold">Địa điểm:</span> {selectedApplicant.city}</div>
                  )}
                  {(selectedApplicant.education_major || selectedApplicant.education_school) && (
                    <div>
                      <span className="font-semibold">Học vấn:</span>{' '}
                      {[selectedApplicant.education_major, selectedApplicant.education_school]
                        .filter(Boolean)
                        .join(' - ')}
                    </div>
                  )}
                </div>
                {Array.isArray(selectedApplicant.skills) && selectedApplicant.skills.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-1">
                    {selectedApplicant.skills.map((sk) => (
                      <span
                        key={sk}
                        className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#1C4D2D] border border-emerald-200"
                      >
                        {sk}
                      </span>
                    ))}
                  </div>
                )}
                {selectedApplicant.social_links &&
                  Object.values(selectedApplicant.social_links).some(Boolean) && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {Object.entries(selectedApplicant.social_links)
                        .filter(([, url]) => typeof url === 'string' && /^https?:\/\//i.test(url))
                        .map(([key, url]) => (
                          <a
                            key={key}
                            href={url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[11px] font-semibold text-[#1C4D2D] underline"
                          >
                            {key}
                          </a>
                        ))}
                    </div>
                  )}
              </div>
            )}

            <div className="pt-3 border-t border-gray-100 flex justify-end">
              <button
                onClick={() => setSelectedJob(null)}
                className="rounded-xl bg-gray-100 px-4 py-2 text-xs font-bold text-gray-700 hover:bg-gray-200 transition cursor-pointer"
              >
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmDeleteModal
        open={Boolean(jobToDelete)}
        title="Xác nhận xóa tin tuyển dụng"
        description={
          jobToDelete
            ? `Bạn có chắc muốn xóa tin "${jobToDelete.title}"? Nếu tin đang còn hạn và đã có ứng viên nộp hồ sơ, hệ thống sẽ gửi thông báo ngừng tuyển tới ứng viên.`
            : ''
        }
        error={deleteJobError}
        loading={Boolean(deletingJobId)}
        onConfirm={async () => {
          if (!jobToDelete || deletingJobId) return
          setDeletingJobId(jobToDelete.id)
          setDeleteJobError('')
          try {
            await deleteRecruiterJob(jobToDelete.id)
            setJobs((prev) => prev.filter((j) => j.id !== jobToDelete.id))
            setTotalDbCount((prev) => Math.max(0, prev - 1))
            if (selectedJob?.id === jobToDelete.id) {
              setSelectedJob(null)
            }
            setJobToDelete(null)
          } catch (err) {
            setDeleteJobError(err?.message || 'Không thể xóa tin tuyển dụng.')
          } finally {
            setDeletingJobId(null)
          }
        }}
        onClose={() => {
          if (deletingJobId) return
          setJobToDelete(null)
          setDeleteJobError('')
        }}
      />

      {/* FOOTER */}
      <footer className="mt-16 border-t border-gray-200/60 bg-transparent py-6 text-xs text-gray-500">
        <div className="mx-auto flex max-w-[1440px] flex-col sm:flex-row items-center justify-between gap-3 px-6 lg:px-14">
          <div>© 2026 CView. Kết nối nhân tài, kiến tạo tương lai.</div>
          <div className="flex items-center gap-4">
            <span className="hover:text-gray-600 cursor-pointer">Trung tâm hỗ trợ</span>
            <span>·</span>
            <span className="hover:text-gray-600 cursor-pointer">Chính sách bảo mật</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
