import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import RecruiterDetailModal from '../components/admin/RecruiterDetailModal'
import AccountStatusModal from '../components/admin/AccountStatusModal'
import AdminPageHeader from '../components/admin/AdminPageHeader'
import RecruiterAnalyticsSection from '../components/admin/RecruiterAnalyticsSection'
import { getAccountStatusLabel, getRecruiterVerificationStatusLabel, getRoleLabel } from '../utils/statusLabels'

const MST_STATUS_CLASS = {
  VERIFIED: 'bg-cview-mint text-cview-primary',
  PENDING: 'bg-amber-100 text-amber-900',
  REJECTED: 'bg-cview-accent/15 text-cview-accent',
  UNVERIFIED: 'bg-cview-dark/10 text-cview-dark/65',
}

function formatDateVi(value) {
  if (typeof value !== 'string' || !value) return null
  if (/^\d{2}\/\d{2}\/\d{4}$/.test(value)) return value
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleDateString('vi-VN')
}

function formatSalaryRange(job) {
  if (job?.is_salary_negotiable) return 'Thỏa thuận'
  const min = Number(job?.salary_min)
  const max = Number(job?.salary_max)
  const fmt = (val) => (val >= 1000000 ? Math.round(val / 1000000) : val)
  if (min > 0 && max > 0) return `${fmt(min)}–${fmt(max)} triệu`
  if (min > 0) return `Từ ${fmt(min)} triệu`
  if (max > 0) return `Đến ${fmt(max)} triệu`
  return job?.salary ?? 'Thỏa thuận'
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
  const company = recruiter.company && typeof recruiter.company === 'object' ? recruiter.company : {}
  const representative = recruiter.representative && typeof recruiter.representative === 'object'
    ? recruiter.representative
    : {}
  const jobSummary = recruiter.job_posts_summary && typeof recruiter.job_posts_summary === 'object'
    ? recruiter.job_posts_summary
    : {}
  const joinedRaw = recruiter.created_at ?? recruiter.joinedAt ?? null

  return {
    ...recruiter,
    id: String(recruiter.recruiter_id ?? recruiter.id ?? recruiter.account_id ?? `recruiter-${index}`),
    companyId: recruiter.company_id ?? company.company_id ?? null,
    joinedAtRaw: joinedRaw,
    joinedAt: formatDateVi(joinedRaw),
    companyName: String(company.name ?? recruiter.companyName ?? recruiter.company_name ?? 'Doanh nghiệp chưa cập nhật'),
    taxCode: String(company.tax_code ?? recruiter.taxCode ?? recruiter.tax_code ?? ''),
    mstStatus: company.verification_status ?? recruiter.mstStatus ?? recruiter.mst_status ?? recruiter.verification_status ?? 'UNVERIFIED',
    contactName: String(representative.full_name ?? recruiter.contactName ?? recruiter.contact_name ?? recruiter.full_name ?? 'Chưa cập nhật'),
    contactRole: representative.job_title ?? recruiter.contactRole ?? recruiter.contact_role ?? recruiter.job_title ?? null,
    email: String(representative.work_email ?? recruiter.email ?? ''),
    phone: representative.phone_number ?? recruiter.phone ?? recruiter.phone_number ?? null,
    address: typeof recruiter.address === 'string'
      ? recruiter.address
      : company.city ?? recruiter.address?.city ?? recruiter.address?.street_address ?? null,
    approvedJobs: Number(jobSummary.approved ?? recruiter.approvedJobs ?? recruiter.approved_jobs) || 0,
    pendingJobs: Number(jobSummary.pending ?? recruiter.pendingJobs ?? recruiter.pending_jobs) || 0,
    rejectedJobs: Number(jobSummary.rejected ?? recruiter.rejectedJobs ?? recruiter.rejected_jobs) || 0,
    status: recruiter.account_status ?? recruiter.status ?? 'ACTIVE',
    lockReason: recruiter.lockReason ?? recruiter.lock_reason ?? '',
    recentJobs: recentJobs.map((job, jobIndex) => ({
      ...job,
      id: job.job_post_id ?? job.id ?? job.job_id ?? `job-${index}-${jobIndex}`,
      title: job.title ?? job.position ?? 'Tin tuyển dụng',
      salary: formatSalaryRange(job),
      postedAt: formatDateVi(job.postedAt ?? job.created_at) ?? '—',
      status: job.approval_status ?? job.status ?? 'PENDING',
    })),
  }
}

export default function AdminRecruitersPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')
  //const isAdmin = true
  
  const [recruiters, setRecruiters] = useState([])
  const [kpis, setKpis] = useState(null)
  const [loadingData, setLoadingData] = useState(false)
  const [lastUpdated, setLastUpdated] = useState('')
  const [analytics, setAnalytics] = useState(null)
  const [loadingAnalytics, setLoadingAnalytics] = useState(false)
  const [analyticsPeriod, setAnalyticsPeriod] = useState('14d')
  const [rankingPeriod, setRankingPeriod] = useState('month')
  const [skillDomainId, setSkillDomainId] = useState(null)
  const [analyticsTopK, setAnalyticsTopK] = useState(10)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [submittingId, setSubmittingId] = useState(null)

  // Bộ lọc & phân trang
  const [searchQuery, setSearchQuery] = useState('')
  const [mstFilter, setMstFilter] = useState('ALL')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [sortOrder, setSortOrder] = useState('PENDING_FIRST')
  const [currentPage, setCurrentPage] = useState(1)
  const [totalItems, setTotalItems] = useState(0)
  const pageSize = 20

  // Modals
  const [selectedRecruiterId, setSelectedRecruiterId] = useState(null)
  const [statusTarget, setStatusTarget] = useState(null)
  const selectedRecruiter = recruiters.find((item) => item.id === selectedRecruiterId) ?? null

  const fetchRecruiters = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const params = new URLSearchParams()
      params.set('limit', String(pageSize))
      params.set('offset', String((currentPage - 1) * pageSize))
      if (searchQuery.trim()) params.set('search', searchQuery.trim())
      if (mstFilter !== 'ALL') params.set('verification_status', mstFilter)
      if (statusFilter !== 'ALL') params.set('account_status', statusFilter)
      params.set('sort_by', sortOrder === 'PENDING_FIRST' ? 'pending_verification_first' : 'newest')

      const res = await apiRequest(`/statistics/admin/recruiters?${params.toString()}`)
      if (Array.isArray(res)) {
        setRecruiters(res.map(normalizeRecruiter).filter(Boolean))
        setTotalItems(res.length)
        setKpis(null)
      } else if (Array.isArray(res?.items)) {
        const normalized = res.items.map(normalizeRecruiter).filter(Boolean)
        setRecruiters(normalized)
        setTotalItems(Number(res.pagination?.total ?? res.total ?? normalized.length))
        setKpis(res.kpis ?? null)
      } else {
        throw new Error('Dữ liệu nhà tuyển dụng không hợp lệ.')
      }
      setLastUpdated(new Date().toLocaleString('vi-VN'))
    } catch (err) {
      setRecruiters([])
      setTotalItems(0)
      setKpis(null)
      setLastUpdated('')
      setErrorMessage(err?.message || 'Không thể tải danh sách nhà tuyển dụng từ máy chủ.')
    } finally {
      setLoadingData(false)
    }
  }, [isAdmin, currentPage, pageSize, searchQuery, mstFilter, statusFilter, sortOrder])

  const handleOpenRecruiterDetail = async (recruiterId) => {
    setSelectedRecruiterId(recruiterId)
    try {
      const detail = await apiRequest(`/statistics/admin/recruiters/${recruiterId}`)
      const posts = Array.isArray(detail?.job_posts) ? detail.job_posts : []
      const addr = detail?.company?.address
      const formattedAddress = addr
        ? [addr.street_address, addr.ward, addr.city, addr.country].filter(Boolean).join(', ')
        : null
      const mappedJobs = posts.map((jp, idx) => ({
        id: jp.job_post_id ?? `job-${idx}`,
        title: jp.title ?? jp.position ?? 'Tin tuyển dụng',
        salary: formatSalaryRange(jp),
        postedAt: formatDateVi(jp.created_at) ?? '—',
        status: jp.approval_status ?? 'PENDING',
      }))
      setRecruiters((prev) =>
        prev.map((item) =>
          item.id === recruiterId
            ? {
                ...item,
                address: formattedAddress || item.address,
                recentJobs: mappedJobs,
              }
            : item
        )
      )
    } catch {
      // Giữ thông tin cơ bản đã có nếu không tải được chi tiết
    }
  }

  const fetchAnalytics = useCallback(async () => {
    if (!isAdmin) return
    setLoadingAnalytics(true)
    try {
      const params = new URLSearchParams()
      params.set('period', analyticsPeriod)
      params.set('ranking_period', rankingPeriod)
      params.set('top_k', String(analyticsTopK))
      if (skillDomainId) params.set('skill_domain_id', String(skillDomainId))
      const res = await apiRequest(`/statistics/admin/recruiters/analytics?${params.toString()}`)
      setAnalytics(res)
    } catch {
      setAnalytics(null)
    } finally {
      setLoadingAnalytics(false)
    }
  }, [isAdmin, analyticsPeriod, rankingPeriod, skillDomainId, analyticsTopK])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchRecruiters()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchRecruiters])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchAnalytics()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchAnalytics])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  // Duyệt hoặc từ chối MST doanh nghiệp
  const handleVerifyMst = async (recruiterId, nextMstStatus) => {
    setErrorMessage('')
    const target = recruiters.find((item) => item.id === recruiterId)
    if (!target?.companyId) {
      setErrorMessage('Không tìm thấy mã doanh nghiệp để cập nhật trạng thái xác thực.')
      return
    }

    setSubmittingId(recruiterId)
    try {
      if (nextMstStatus === 'VERIFIED') {
        await apiRequest(`/statistics/admin/companies/${target.companyId}/verify-tax`, {
          method: 'PATCH',
        })
      } else {
        await apiRequest(`/statistics/admin/companies/${target.companyId}/reject-tax`, {
          method: 'PATCH',
          body: JSON.stringify({
            reason: 'Hồ sơ mã số thuế không hợp lệ hoặc cần bổ sung thông tin.',
          }),
        })
      }

      setRecruiters((prev) =>
        prev.map((item) =>
          item.companyId === target.companyId
            ? { ...item, mstStatus: nextMstStatus }
            : item
        )
      )
      setKpis((prev) => {
        if (!prev) return prev
        const wasPending = target.mstStatus === 'PENDING'
        const wasVerified = target.mstStatus === 'VERIFIED'
        return {
          ...prev,
          verified_tax_count: Math.max(
            0,
            (Number(prev.verified_tax_count) || 0)
              + (nextMstStatus === 'VERIFIED' ? (wasVerified ? 0 : 1) : (wasVerified ? -1 : 0))
          ),
          pending_tax_count: Math.max(
            0,
            (Number(prev.pending_tax_count) || 0) - (wasPending ? 1 : 0)
          ),
        }
      })
      setToastMessage(
        `Đã ${nextMstStatus === 'VERIFIED' ? 'xác thực' : 'từ chối xác thực'} doanh nghiệp thành công!`
      )
    } catch (err) {
      setErrorMessage(err.message || 'Không thể cập nhật trạng thái xác thực doanh nghiệp.')
    } finally {
      setSubmittingId(null)
    }
  }

  // Khóa hoặc mở khóa tài khoản NTD
  const handleConfirmAccountStatus = async (recruiterId, { status, reason }) => {
    setErrorMessage('')
    setSubmittingId(recruiterId)
    try {
      if (status === 'LOCKED') {
        await apiRequest(`/statistics/admin/recruiters/${recruiterId}/lock`, {
          method: 'PATCH',
          body: JSON.stringify({ reason }),
        })
      } else {
        await apiRequest(`/statistics/admin/recruiters/${recruiterId}/unlock`, {
          method: 'PATCH',
        })
      }

      setRecruiters((prev) =>
        prev.map((item) =>
          item.id === recruiterId
            ? { ...item, status, lockReason: status === 'LOCKED' ? reason : '' }
            : item
        )
      )
      setKpis((prev) => {
        if (!prev) return prev
        const delta = status === 'LOCKED' ? 1 : -1
        return {
          ...prev,
          locked_accounts_count: Math.max(0, (Number(prev.locked_accounts_count) || 0) + delta),
        }
      })
      setStatusTarget(null)
      setToastMessage(
        `Đã ${status === 'LOCKED' ? 'khóa' : 'mở khóa'} tài khoản thành công!`
      )
    } catch (err) {
      setErrorMessage(err.message || 'Không thể cập nhật trạng thái tài khoản.')
    } finally {
      setSubmittingId(null)
    }
  }

  const stats = useMemo(() => {
    if (kpis) {
      return {
        total: Number(kpis.total_recruiters) || 0,
        verifiedMst: Number(kpis.verified_tax_count) || 0,
        pendingMst: Number(kpis.pending_tax_count) || 0,
        locked: Number(kpis.locked_accounts_count) || 0,
      }
    }
    const total = recruiters.length
    const verifiedMst = recruiters.filter((r) => r.mstStatus === 'VERIFIED').length
    const pendingMst = recruiters.filter((r) => r.mstStatus === 'PENDING').length
    const locked = recruiters.filter((r) => r.status === 'LOCKED').length
    return { total, verifiedMst, pendingMst, locked }
  }, [recruiters, kpis])

  const filteredRecruiters = useMemo(() => {
    if (sortOrder === 'PENDING_FIRST') {
      return [...recruiters].sort((a, b) => (a.mstStatus === 'PENDING' ? -1 : 1) - (b.mstStatus === 'PENDING' ? -1 : 1))
    }

    return [...recruiters].sort(
      (a, b) =>
        getDateTimestamp(b.joinedAtRaw || b.joinedAt)
        - getDateTimestamp(a.joinedAtRaw || a.joinedAt)
    )
  }, [recruiters, sortOrder])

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
              <div className="text-xs font-bold text-amber-900">{stats.pendingMst} doanh nghiệp chờ duyệt xác thực</div>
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
          <AdminPageHeader
            section="Nhà tuyển dụng"
            lastUpdated={lastUpdated}
            onRefresh={() => {
              fetchRecruiters()
              fetchAnalytics()
            }}
            loading={loadingData || loadingAnalytics}
            username={user?.username}
          />

          <h2 className="mb-6 text-3xl font-extrabold tracking-tight text-cview-dark">
            Quản lý nhà tuyển dụng & doanh nghiệp
          </h2>

          {errorMessage && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {/* 4 STAT CARDS */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tổng nhà tuyển dụng</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.total}</div>
            </div>
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đã xác thực mã số thuế</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.verifiedMst}</div>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-amber-900">Chờ xác thực mã số thuế</div>
              <div className="text-3xl font-extrabold text-amber-900">{stats.pendingMst}</div>
            </div>
            <div className="rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-accent">Tài khoản bị khóa</div>
              <div className="text-3xl font-extrabold text-cview-accent">{stats.locked}</div>
            </div>
          </div>

          {/* PHÂN TÍCH NHÀ TUYỂN DỤNG & TIN TUYỂN DỤNG */}
          <RecruiterAnalyticsSection
            analytics={analytics}
            loading={loadingAnalytics}
            period={analyticsPeriod}
            onChangePeriod={setAnalyticsPeriod}
            rankingPeriod={rankingPeriod}
            onChangeRankingPeriod={setRankingPeriod}
            skillDomainId={skillDomainId}
            onChangeSkillDomainId={setSkillDomainId}
            topK={analyticsTopK}
            onChangeTopK={setAnalyticsTopK}
          />

          {/* BỘ LỌC & BẢNG DANH SÁCH */}
          <section className="rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
            <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                aria-label="Tìm doanh nghiệp hoặc mã số thuế"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value)
                  setCurrentPage(1)
                }}
                placeholder="Tìm công ty, mã số thuế, người đại diện..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />

              <select
                aria-label="Lọc theo trạng thái xác thực"
                value={mstFilter}
                onChange={(e) => {
                  setMstFilter(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Trạng thái xác thực: Tất cả</option>
                <option value="PENDING">{getRecruiterVerificationStatusLabel('PENDING')}</option>
                <option value="VERIFIED">{getRecruiterVerificationStatusLabel('VERIFIED')}</option>
                <option value="REJECTED">{getRecruiterVerificationStatusLabel('REJECTED')}</option>
              </select>

              <select
                aria-label="Lọc theo trạng thái tài khoản"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Trạng thái TK: Tất cả</option>
                <option value="ACTIVE">{getAccountStatusLabel('ACTIVE')}</option>
                <option value="LOCKED">{getAccountStatusLabel('LOCKED')}</option>
              </select>

              <select
                aria-label="Sắp xếp nhà tuyển dụng"
                value={sortOrder}
                onChange={(e) => {
                  setSortOrder(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="PENDING_FIRST">Ưu tiên chờ duyệt xác thực</option>
                <option value="NEWEST">Mới đăng ký nhất</option>
              </select>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[920px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-4">Doanh nghiệp & Người đại diện</th>
                    <th className="py-3 px-4">Mã số thuế</th>
                    <th className="py-3 px-4">Tin tuyển dụng</th>
                    <th className="py-3 px-4">Trạng thái TK</th>
                    <th className="py-3 px-4 text-right">Thao tác</th>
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
                            <span className={`mt-1 inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-[10px] font-bold ${mstBadgeClass}`}>
                              {getRecruiterVerificationStatusLabel(item.mstStatus)}
                            </span>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="whitespace-nowrap font-semibold text-cview-primary">{item.approvedJobs ?? 0} đang hiển thị</div>
                            <div className="mt-0.5 whitespace-nowrap text-[11px] text-cview-dark/55">
                              {item.pendingJobs ?? 0} chờ duyệt · {item.rejectedJobs ?? 0} từ chối
                            </div>
                          </td>
                          <td className="py-3.5 px-4">
                            <span
                              className={`inline-block whitespace-nowrap rounded-full px-2.5 py-1 text-[11px] font-bold ${
                                isLocked
                                  ? 'bg-cview-accent/15 text-cview-accent'
                                  : 'bg-cview-mint text-cview-primary'
                              }`}
                            >
                              {getAccountStatusLabel(item.status)}
                            </span>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="flex flex-nowrap items-center justify-end gap-2 whitespace-nowrap">
                              <button
                                type="button"
                                onClick={() => handleOpenRecruiterDetail(item.id)}
                                className="whitespace-nowrap rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 text-[11px] font-bold text-cview-dark transition hover:border-cview-primary hover:text-cview-primary cursor-pointer"
                              >
                                Xem chi tiết
                              </button>
                              {item.mstStatus === 'PENDING' && (
                                <button
                                  type="button"
                                  onClick={() => handleVerifyMst(item.id, 'VERIFIED')}
                                  disabled={submittingId === item.id}
                                  className="whitespace-nowrap rounded-lg bg-cview-primary px-3 py-1.5 text-[11px] font-bold text-white transition hover:bg-cview-primary/90 disabled:opacity-50 cursor-pointer"
                                >
                                  ✓ Duyệt xác thực
                                </button>
                              )}
                              <button
                                type="button"
                                onClick={() => setStatusTarget(item)}
                                disabled={submittingId === item.id}
                                className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-[11px] font-bold transition cursor-pointer ${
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
            {totalItems > pageSize && (
              <div className="mt-4 flex items-center justify-between border-t border-cview-dark/10 pt-4 text-xs">
                <span className="text-cview-dark/60">
                  Trang {currentPage} / {Math.max(1, Math.ceil(totalItems / pageSize))} · Tổng {totalItems} nhà tuyển dụng
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={currentPage <= 1 || loadingData}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-cview-dark/15 px-3 py-1.5 font-semibold text-cview-dark disabled:opacity-40"
                  >
                    ← Trước
                  </button>
                  <button
                    type="button"
                    disabled={currentPage >= Math.ceil(totalItems / pageSize) || loadingData}
                    onClick={() => setCurrentPage((p) => p + 1)}
                    className="rounded-lg border border-cview-dark/15 px-3 py-1.5 font-semibold text-cview-dark disabled:opacity-40"
                  >
                    Sau →
                  </button>
                </div>
              </div>
            )}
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