import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import RecruiterDetailModal from '../components/admin/RecruiterDetailModal'
import AccountStatusModal from '../components/admin/AccountStatusModal'
import { getAccountStatusLabel, getRecruiterVerificationStatusLabel, getRoleLabel } from '../utils/statusLabels'

const mockRecruitersData = [
  {
    id: 'NTD-308',
    joinedAt: '2026-11-24T07:10:00',
    companyName: 'Công ty TNHH Mây Studio',
    taxCode: '0317894512',
    mstStatus: 'PENDING',
    contactName: 'Trần Hoàng Nam',
    contactRole: 'Trưởng phòng Nhân sự',
    email: 'hr@maystudio.vn',
    phone: '028 3899 1122',
    address: 'Quận 1, TP. Hồ Chí Minh',
    approvedJobs: 2,
    pendingJobs: 1,
    rejectedJobs: 0,
    status: 'ACTIVE',
    lockReason: '',
    recentJobs: [
      { id: 'FJ-031', title: 'UI/UX Designer', salary: '25–35 triệu', status: 'PENDING', postedAt: '24/11/2026' },
      { id: 'FJ-019', title: 'Product Designer', salary: '28–40 triệu', status: 'APPROVED', postedAt: '10/11/2026' },
    ],
  },
  {
    id: 'NTD-307',
    joinedAt: '2026-11-23T16:20:00',
    companyName: 'Công ty CP Công nghệ Bình Minh',
    taxCode: '0109823411',
    mstStatus: 'VERIFIED',
    contactName: 'Lê Thu Hà',
    contactRole: 'Talent Acquisition Lead',
    email: 'tuyendung@binhminhtech.vn',
    phone: '024 7300 8899',
    address: 'Cầu Giấy, Hà Nội',
    approvedJobs: 8,
    pendingJobs: 1,
    rejectedJobs: 1,
    status: 'ACTIVE',
    lockReason: '',
    recentJobs: [
      { id: 'FJ-028', title: 'Sales Executive', salary: '12–20 triệu', status: 'PENDING', postedAt: '23/11/2026' },
      { id: 'FJ-012', title: 'Frontend React Developer', salary: '22–32 triệu', status: 'APPROVED', postedAt: '05/11/2026' },
    ],
  },
  {
    id: 'NTD-306',
    joinedAt: '2026-11-23T10:00:00',
    companyName: 'Công ty TNHH Lá Digital',
    taxCode: '0316543219',
    mstStatus: 'VERIFIED',
    contactName: 'Nguyễn Đức Minh',
    contactRole: 'HR Manager',
    email: 'careers@ladigital.vn',
    phone: '028 6255 4433',
    address: 'Quận 3, TP. Hồ Chí Minh',
    approvedJobs: 5,
    pendingJobs: 1,
    rejectedJobs: 0,
    status: 'ACTIVE',
    lockReason: '',
    recentJobs: [
      { id: 'FJ-029', title: 'Data Analyst', salary: '25–35 triệu', status: 'PENDING', postedAt: '23/11/2026' },
    ],
  },
  {
    id: 'NTD-305',
    joinedAt: '2026-11-22T08:30:00',
    companyName: 'Công ty TNHH Thương mại Ánh Dương',
    taxCode: '0108776655',
    mstStatus: 'PENDING',
    contactName: 'Vũ Thị Mai',
    contactRole: 'Chuyên viên Tuyển dụng',
    email: 'hr@anhduongtrade.vn',
    phone: '024 3555 7788',
    address: 'Thanh Xuân, Hà Nội',
    approvedJobs: 0,
    pendingJobs: 2,
    rejectedJobs: 1,
    status: 'ACTIVE',
    lockReason: '',
    recentJobs: [],
  },
  {
    id: 'NTD-304',
    joinedAt: '2026-11-21T12:00:00',
    companyName: 'Cơ sở Tuyển dụng Việc Nhanh 247',
    taxCode: '0000000000',
    mstStatus: 'REJECTED',
    contactName: 'Ẩn danh',
    contactRole: 'Cộng tác viên',
    email: 'viecnhanh247.fake@gmail.com',
    phone: '0901 222 333',
    address: 'Không rõ địa chỉ',
    approvedJobs: 0,
    pendingJobs: 0,
    rejectedJobs: 6,
    status: 'LOCKED',
    lockReason: '[Thông tin giả mạo / Không chính xác] Mã số thuế không tồn tại và đăng tin tuyển dụng thu phí ứng viên trái quy định.',
    recentJobs: [],
  },
]

const MST_STATUS_CLASS = {
  VERIFIED: 'bg-cview-mint text-cview-primary',
  PENDING: 'bg-amber-100 text-amber-900',
  REJECTED: 'bg-cview-accent/15 text-cview-accent',
  UNVERIFIED: 'bg-cview-dark/10 text-cview-dark/65',
}

function getDateTimestamp(value) {
  if (typeof value !== 'string' || !value) return 0
  const timestamp = Date.parse(value)
  return Number.isNaN(timestamp) ? 0 : timestamp
}

function normalizeRecruiter(recruiter, index) {
  if (!recruiter || typeof recruiter !== 'object' || Array.isArray(recruiter)) return null

  const recentJobs = Array.isArray(recruiter.recentJobs)
    ? recruiter.recentJobs.filter((job) => job && typeof job === 'object' && !Array.isArray(job))
    : []

  return {
    ...recruiter,
    id: String(recruiter.id ?? recruiter.recruiter_id ?? recruiter.account_id ?? `recruiter-${index}`),
    joinedAt: recruiter.joinedAt ?? recruiter.created_at ?? null,
    companyName: String(recruiter.companyName ?? recruiter.company_name ?? recruiter.company?.name ?? 'Doanh nghiệp chưa cập nhật'),
    taxCode: String(recruiter.taxCode ?? recruiter.tax_code ?? recruiter.company?.tax_code ?? ''),
    mstStatus: recruiter.mstStatus ?? recruiter.mst_status ?? recruiter.verification_status ?? 'UNVERIFIED',
    contactName: String(recruiter.contactName ?? recruiter.contact_name ?? recruiter.full_name ?? 'Chưa cập nhật'),
    contactRole: recruiter.contactRole ?? recruiter.contact_role ?? recruiter.job_title ?? null,
    email: String(recruiter.email ?? ''),
    phone: recruiter.phone ?? recruiter.phone_number ?? null,
    address: typeof recruiter.address === 'string'
      ? recruiter.address
      : recruiter.address?.city ?? recruiter.address?.street_address ?? null,
    approvedJobs: Number(recruiter.approvedJobs ?? recruiter.approved_jobs) || 0,
    pendingJobs: Number(recruiter.pendingJobs ?? recruiter.pending_jobs) || 0,
    rejectedJobs: Number(recruiter.rejectedJobs ?? recruiter.rejected_jobs) || 0,
    status: recruiter.status ?? 'ACTIVE',
    lockReason: recruiter.lockReason ?? recruiter.lock_reason ?? '',
    recentJobs: recentJobs.map((job, jobIndex) => ({
      ...job,
      id: job.id ?? job.job_id ?? `job-${index}-${jobIndex}`,
      title: job.title ?? job.position ?? 'Tin tuyển dụng',
      salary: job.salary ?? 'Thỏa thuận',
      postedAt: job.postedAt ?? job.created_at ?? '—',
      status: job.status ?? job.approval_status ?? 'PENDING',
    })),
  }
}

export default function AdminRecruitersPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')
  //const isAdmin = true
  
  const [recruiters, setRecruiters] = useState(mockRecruitersData)
  const [isUsingMockData, setIsUsingMockData] = useState(true)
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [submittingId, setSubmittingId] = useState(null)

  // Bộ lọc
  const [searchQuery, setSearchQuery] = useState('')
  const [mstFilter, setMstFilter] = useState('ALL')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [sortOrder, setSortOrder] = useState('PENDING_FIRST')

  // Modals
  const [selectedRecruiterId, setSelectedRecruiterId] = useState(null)
  const [statusTarget, setStatusTarget] = useState(null)
  const selectedRecruiter = recruiters.find((item) => item.id === selectedRecruiterId) ?? null

  const fetchRecruiters = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const res = await apiRequest('/admin/recruiters')
      if (Array.isArray(res)) {
        setRecruiters(res.map(normalizeRecruiter).filter(Boolean))
        setIsUsingMockData(false)
      } else if (Array.isArray(res?.items)) {
        setRecruiters(res.items.map(normalizeRecruiter).filter(Boolean))
        setIsUsingMockData(false)
      } else {
        throw new Error('Dữ liệu nhà tuyển dụng không hợp lệ.')
      }
    } catch {
      setRecruiters(mockRecruitersData)
      setIsUsingMockData(true)
      setErrorMessage('Không thể kết nối máy chủ. Đang hiển thị danh sách nhà tuyển dụng mẫu.')
    } finally {
      setLoadingData(false)
    }
  }, [isAdmin])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchRecruiters()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchRecruiters])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  // Duyệt hoặc từ chối MST doanh nghiệp
  const handleVerifyMst = async (recruiterId, nextMstStatus) => {
    setErrorMessage('')
    setSubmittingId(recruiterId)
    try {
      if (!isUsingMockData) {
        await apiRequest(`/admin/recruiters/${recruiterId}/verify-mst`, {
          method: 'PATCH',
          body: JSON.stringify({ mst_status: nextMstStatus }),
        })
      }

      setRecruiters((prev) =>
        prev.map((item) =>
          item.id === recruiterId ? { ...item, mstStatus: nextMstStatus } : item
        )
      )
      setToastMessage(
        isUsingMockData
          ? `Đã mô phỏng ${nextMstStatus === 'VERIFIED' ? 'xác thực' : 'từ chối'} MST cho ${recruiterId}.`
          : `Đã ${nextMstStatus === 'VERIFIED' ? 'xác thực' : 'từ chối'} MST thành công!`
      )
    } catch (err) {
      setErrorMessage(err.message || 'Không thể cập nhật trạng thái xác thực MST.')
    } finally {
      setSubmittingId(null)
    }
  }

  // Khóa hoặc mở khóa tài khoản NTD
  const handleConfirmAccountStatus = async (recruiterId, { status, reason }) => {
    setErrorMessage('')
    setSubmittingId(recruiterId)
    try {
      if (!isUsingMockData) {
        await apiRequest(`/admin/recruiters/${recruiterId}/status`, {
          method: 'PATCH',
          body: JSON.stringify({ status, reason }),
        })
      }

      setRecruiters((prev) =>
        prev.map((item) =>
          item.id === recruiterId
            ? { ...item, status, lockReason: status === 'LOCKED' ? reason : '' }
            : item
        )
      )
      setStatusTarget(null)
      setToastMessage(
        isUsingMockData
          ? `Đã mô phỏng ${status === 'LOCKED' ? 'khóa' : 'mở khóa'} tài khoản ${recruiterId} trên dữ liệu mẫu.`
          : `Đã ${status === 'LOCKED' ? 'khóa' : 'mở khóa'} tài khoản ${recruiterId} thành công!`
      )
    } catch (err) {
      setErrorMessage(err.message || 'Không thể cập nhật trạng thái tài khoản.')
    } finally {
      setSubmittingId(null)
    }
  }

  const stats = useMemo(() => {
    const total = recruiters.length
    const verifiedMst = recruiters.filter((r) => r.mstStatus === 'VERIFIED').length
    const pendingMst = recruiters.filter((r) => r.mstStatus === 'PENDING').length
    const locked = recruiters.filter((r) => r.status === 'LOCKED').length
    return { total, verifiedMst, pendingMst, locked }
  }, [recruiters])

  const filteredRecruiters = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    const list = recruiters.filter((item) => {
      const matchSearch =
        !q ||
        item.companyName.toLowerCase().includes(q) ||
        item.taxCode.toLowerCase().includes(q) ||
        item.contactName.toLowerCase().includes(q) ||
        item.email.toLowerCase().includes(q) ||
        item.id.toLowerCase().includes(q)
      const matchMst = mstFilter === 'ALL' || item.mstStatus === mstFilter
      const matchStatus = statusFilter === 'ALL' || item.status === statusFilter
      return matchSearch && matchMst && matchStatus
    })

    if (sortOrder === 'PENDING_FIRST') {
      return [...list].sort((a, b) => (a.mstStatus === 'PENDING' ? -1 : 1) - (b.mstStatus === 'PENDING' ? -1 : 1))
    }

    return [...list].sort(
      (a, b) =>
        getDateTimestamp(b.joinedAt || b.created_at)
        - getDateTimestamp(a.joinedAt || a.created_at)
    )
  }, [recruiters, searchQuery, mstFilter, statusFilter, sortOrder])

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
              : `Vui lòng đăng nhập bằng tài khoản có vai trò ${getRoleLabel('ADMIN')} để tiếp tục.`}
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
      {toastMessage && (
        <div role="status" className="fixed right-6 top-6 z-50 rounded-xl bg-cview-primary px-5 py-3 text-sm font-bold text-white shadow-lg">
          {toastMessage}
        </div>
      )}

      {/* SIDEBAR */}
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
              aria-current="page"
              className="shrink-0 rounded-xl bg-cview-primary px-4 py-2.5 text-sm font-bold !text-white lg:flex lg:w-full lg:items-center lg:py-3"
            >
              Nhà tuyển dụng
            </Link>
            <Link
              to="/admin/security"
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              An ninh & Hệ thống
            </Link>
          </nav>

          {stats.pendingMst > 0 && (
            <div className="mt-5 hidden rounded-2xl border border-amber-200 bg-amber-50 p-4 lg:mt-8 lg:block">
              <div className="text-xs font-bold text-amber-900">{stats.pendingMst} doanh nghiệp chờ duyệt MST</div>
              <div className="mt-1 text-[11px] text-cview-dark/65">Xác thực mã số thuế giúp tăng độ uy tín tin tuyển dụng.</div>
            </div>
          )}
        </div>

        <div className="hidden text-xs text-cview-dark/50 lg:block">
          <p className="mb-1 font-bold tracking-wide text-cview-dark/65">PHẠM VI QUẢN TRỊ</p>
          <p>Doanh nghiệp & Nhà tuyển dụng</p>
          <p>Múi giờ: UTC+7</p>
        </div>
      </aside>

      {/* NỘI DUNG CHÍNH */}
      <main className="min-w-0 px-4 py-6 sm:px-6 lg:ml-64 lg:px-8 lg:py-8">
        <div className="mx-auto max-w-[1440px]">
          <header className="mb-7 flex flex-col gap-4 border-b border-cview-dark/10 pb-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.12em] text-cview-primary">
                Quản trị CView <span className="text-cview-dark/40">/ Nhà tuyển dụng</span>
              </div>
              <div className="mt-1 text-xs text-cview-dark/50">
                Quản lý hồ sơ doanh nghiệp, xác thực Mã số thuế (MST) và trạng thái tài khoản
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={fetchRecruiters}
                disabled={loadingData}
                className="rounded-xl border border-cview-dark/10 bg-white px-4 py-2 text-xs font-bold text-cview-dark transition hover:border-cview-primary/30 hover:bg-cview-mint/40 disabled:opacity-60"
              >
                {loadingData ? 'Đang làm mới...' : 'Làm mới dữ liệu'}
              </button>
              <span className="rounded-full bg-cview-mint px-4 py-2 text-xs font-bold text-cview-primary">
                {user?.username || 'Quản trị viên'}
              </span>
            </div>
          </header>

          <h2 className="mb-6 text-3xl font-extrabold tracking-tight text-cview-dark">
            Quản lý nhà tuyển dụng & doanh nghiệp
          </h2>

          {errorMessage && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {isUsingMockData && (
            <div className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm font-semibold text-amber-900">
              Dữ liệu mẫu — thao tác duyệt MST và khóa tài khoản chỉ mô phỏng trên giao diện khi chưa kết nối Backend.
            </div>
          )}

          {/* 4 STAT CARDS */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tổng nhà tuyển dụng</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.total}</div>
            </div>
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đã xác thực MST</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.verifiedMst}</div>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-amber-900">Chờ xác thực MST</div>
              <div className="text-3xl font-extrabold text-amber-900">{stats.pendingMst}</div>
            </div>
            <div className="rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-accent">Tài khoản bị khóa</div>
              <div className="text-3xl font-extrabold text-cview-accent">{stats.locked}</div>
            </div>
          </div>

          {/* BỘ LỌC & BẢNG DANH SÁCH */}
          <section className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                aria-label="Tìm doanh nghiệp hoặc MST"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm công ty, MST, người đại diện..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />

              <select
                aria-label="Lọc theo trạng thái MST"
                value={mstFilter}
                onChange={(e) => setMstFilter(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Xác thực MST: Tất cả</option>
                <option value="PENDING">{getRecruiterVerificationStatusLabel('PENDING')}</option>
                <option value="VERIFIED">{getRecruiterVerificationStatusLabel('VERIFIED')}</option>
                <option value="REJECTED">{getRecruiterVerificationStatusLabel('REJECTED')}</option>
              </select>

              <select
                aria-label="Lọc theo trạng thái tài khoản"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Trạng thái TK: Tất cả</option>
                <option value="ACTIVE">{getAccountStatusLabel('ACTIVE')}</option>
                <option value="LOCKED">{getAccountStatusLabel('LOCKED')}</option>
              </select>

              <select
                aria-label="Sắp xếp nhà tuyển dụng"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="PENDING_FIRST">Ưu tiên chờ duyệt MST</option>
                <option value="NEWEST">Mới đăng ký nhất</option>
              </select>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[920px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-4">Doanh nghiệp & Người đại diện</th>
                    <th className="py-3 px-4">Mã số thuế (MST)</th>
                    <th className="py-3 px-4">Tin tuyển dụng</th>
                    <th className="py-3 px-4">Trạng thái TK</th>
                    <th className="py-3 px-4 text-center">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {filteredRecruiters.length > 0 ? (
                    filteredRecruiters.map((item) => {
                      const isLocked = item.status === 'LOCKED'
                      const mstBadgeClass = MST_STATUS_CLASS[item.mstStatus] || MST_STATUS_CLASS.UNVERIFIED
                      return (
                        <tr
                          key={item.id}
                          className={`transition-colors ${
                            isLocked ? 'bg-cview-accent/5 hover:bg-cview-accent/10' : 'hover:bg-cview-mint/20'
                          }`}
                        >
                          <td className="py-3.5 px-4">
                            <div className="font-bold text-cview-dark">{item.companyName}</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/60">
                              {item.contactName} ({item.contactRole}) · {item.email}
                            </div>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="font-mono font-bold text-cview-dark">{item.taxCode}</div>
                            <span className={`mt-1 inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold ${mstBadgeClass}`}>
                              {getRecruiterVerificationStatusLabel(item.mstStatus)}
                            </span>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="font-semibold text-cview-primary">{item.approvedJobs ?? 0} đang hiển thị</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/55">
                              {item.pendingJobs ?? 0} chờ duyệt · {item.rejectedJobs ?? 0} từ chối
                            </div>
                          </td>
                          <td className="py-3.5 px-4">
                            <span
                              className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${
                                isLocked
                                  ? 'bg-cview-accent/15 text-cview-accent'
                                  : 'bg-cview-mint text-cview-primary'
                              }`}
                            >
                              {getAccountStatusLabel(item.status)}
                            </span>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="flex flex-wrap items-center justify-center gap-2">
                              <button
                                type="button"
                                onClick={() => setSelectedRecruiterId(item.id)}
                                className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 text-[11px] font-bold text-cview-dark transition hover:border-cview-primary hover:text-cview-primary"
                              >
                                Xem chi tiết
                              </button>
                              {item.mstStatus === 'PENDING' && (
                                <button
                                  type="button"
                                  onClick={() => handleVerifyMst(item.id, 'VERIFIED')}
                                  disabled={submittingId === item.id}
                                  className="rounded-lg bg-cview-primary px-3 py-1.5 text-[11px] font-bold text-white transition hover:bg-cview-primary/90 disabled:opacity-50"
                                >
                                  ✓ Duyệt MST
                                </button>
                              )}
                              <button
                                type="button"
                                onClick={() => setStatusTarget(item)}
                                disabled={submittingId === item.id}
                                className={`rounded-lg px-3 py-1.5 text-[11px] font-bold transition ${
                                  isLocked
                                    ? 'bg-cview-mint text-cview-primary hover:bg-cview-primary hover:text-white'
                                    : 'bg-cview-accent/10 text-cview-accent hover:bg-cview-accent hover:text-white'
                                }`}
                              >
                                {isLocked ? 'Mở khóa' : 'Khóa'}
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })
                  ) : (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-cview-dark/50">
                        Không tìm thấy nhà tuyển dụng nào khớp với bộ lọc hiện tại.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>

      <RecruiterDetailModal
        recruiter={selectedRecruiter}
        onClose={() => setSelectedRecruiterId(null)}
        onVerifyMst={handleVerifyMst}
        onOpenStatusModal={(recruiter) => setStatusTarget(recruiter)}
      />

      <AccountStatusModal
        target={statusTarget}
        roleLabel="Nhà tuyển dụng"
        onClose={() => setStatusTarget(null)}
        onConfirm={handleConfirmAccountStatus}
        submittingId={submittingId}
      />
    </div>
  )
}