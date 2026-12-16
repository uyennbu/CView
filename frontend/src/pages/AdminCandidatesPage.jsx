import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import CandidateDetailModal from '../components/admin/CandidateDetailModal'
import AccountStatusModal from '../components/admin/AccountStatusModal'
import { getAccountStatusLabel, getRoleLabel } from '../utils/statusLabels'

function formatDateVi(value) {
  if (typeof value !== 'string' || !value) return null
  if (/^\d{2}\/\d{2}\/\d{4}$/.test(value)) return value
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleDateString('vi-VN')
}

function getDateTimestamp(value) {
  if (typeof value !== 'string' || !value) return 0

  const [day, month, year] = value.split('/').map(Number)
  if (day && month && year) {
    return new Date(year, month - 1, day).getTime()
  }

  const timestamp = Date.parse(value)
  return Number.isNaN(timestamp) ? 0 : timestamp
}

function normalizeCandidate(candidate, index) {
  if (!candidate || typeof candidate !== 'object' || Array.isArray(candidate)) return null

  const recentCvs = Array.isArray(candidate.recentCvs)
    ? candidate.recentCvs.filter((cv) => cv && typeof cv === 'object' && !Array.isArray(cv))
    : []
  const activity = candidate.activity && typeof candidate.activity === 'object' ? candidate.activity : {}
  const joinedRaw = candidate.joined_at ?? candidate.joinedAt ?? candidate.created_at ?? null
  const lastActiveRaw = candidate.last_active_at ?? candidate.lastActive ?? candidate.last_active ?? null
  const yearsExp = candidate.years_of_experience

  return {
    ...candidate,
    id: String(candidate.candidate_id ?? candidate.id ?? candidate.account_id ?? `candidate-${index}`),
    candidateCode: String(candidate.candidate_code ?? ''),
    fullName: String(candidate.full_name ?? candidate.fullName ?? candidate.name ?? candidate.username ?? 'Chưa cập nhật'),
    email: String(candidate.email ?? ''),
    phone: candidate.phone_number ?? candidate.phone ?? null,
    location: candidate.city ?? candidate.location ?? candidate.address?.city ?? null,
    targetRole: candidate.target_position ?? candidate.targetRole ?? candidate.target_role ?? candidate.job_title ?? null,
    experience: yearsExp !== undefined && yearsExp !== null
      ? `${yearsExp} năm kinh nghiệm`
      : (candidate.experience ?? null),
    cvCount: Number(activity.analyzed_cv_count ?? activity.resumes_count ?? candidate.cvCount ?? candidate.cv_count) || 0,
    savedJobsCount: Number(activity.saved_jobs_count ?? candidate.savedJobsCount ?? candidate.saved_jobs_count) || 0,
    joinedAtRaw: joinedRaw,
    joinedAt: formatDateVi(joinedRaw),
    lastActive: formatDateVi(lastActiveRaw),
    status: candidate.status ?? 'ACTIVE',
    lockReason: candidate.lockReason ?? candidate.lock_reason ?? '',
    recentCvs: recentCvs.map((cv, cvIndex) => ({
      ...cv,
      id: cv.id ?? cv.resume_id ?? `resume-${index}-${cvIndex}`,
      fileName: cv.fileName ?? cv.file_name ?? 'CV',
      matchedJob: cv.matchedJob ?? cv.matched_job ?? '—',
      analyzedAt: formatDateVi(cv.analyzedAt ?? cv.analyzed_at) ?? '—',
      score: Number(cv.score ?? cv.matching_score ?? 0) || 0,
    })),
  }
}

export default function AdminCandidatesPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')
  //const isAdmin = true

  const [candidates, setCandidates] = useState([])
  const [kpis, setKpis] = useState(null)
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [submittingId, setSubmittingId] = useState(null)

  // Bộ lọc & phân trang
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [cvFilter, setCvFilter] = useState('ALL')
  const [sortOrder, setSortOrder] = useState('NEWEST')
  const [currentPage, setCurrentPage] = useState(1)
  const [totalItems, setTotalItems] = useState(0)
  const pageSize = 20

  // Modals
  const [selectedCandidateId, setSelectedCandidateId] = useState(null)
  const [statusTarget, setStatusTarget] = useState(null)
  const selectedCandidate = candidates.find((item) => item.id === selectedCandidateId) ?? null

  const fetchCandidates = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const params = new URLSearchParams()
      params.set('limit', String(pageSize))
      params.set('offset', String((currentPage - 1) * pageSize))
      if (searchQuery.trim()) params.set('search', searchQuery.trim())
      if (statusFilter !== 'ALL') params.set('account_status', statusFilter)
      if (cvFilter !== 'ALL') params.set('cv_filter', cvFilter)
      params.set('sort_by', sortOrder === 'MOST_CVS' ? 'most_analyses' : 'newest')

      const res = await apiRequest(`/statistics/admin/candidates?${params.toString()}`)
      if (Array.isArray(res)) {
        setCandidates(res.map(normalizeCandidate).filter(Boolean))
        setTotalItems(res.length)
        setKpis(null)
      } else if (Array.isArray(res?.items)) {
        const normalized = res.items.map(normalizeCandidate).filter(Boolean)
        setCandidates(normalized)
        setTotalItems(Number(res.pagination?.total ?? res.total ?? normalized.length))
        setKpis(res.kpis ?? null)
      } else {
        throw new Error('Dữ liệu ứng viên không hợp lệ.')
      }
    } catch (err) {
      setCandidates([])
      setTotalItems(0)
      setKpis(null)
      setErrorMessage(err?.message || 'Không thể tải danh sách ứng viên từ máy chủ.')
    } finally {
      setLoadingData(false)
    }
  }, [isAdmin, currentPage, pageSize, searchQuery, statusFilter, cvFilter, sortOrder])

  const handleOpenCandidateDetail = async (candidateId) => {
    setSelectedCandidateId(candidateId)
    try {
      const detail = await apiRequest(`/statistics/admin/candidates/${candidateId}`)
      const analyses = Array.isArray(detail?.cv_analyses) ? detail.cv_analyses : []
      const mappedCvs = analyses.map((ca, idx) => ({
        id: ca.analysis_id ?? `analysis-${idx}`,
        fileName: ca.resume_title ?? 'CV',
        matchedJob: [ca.target_domain, ca.target_city].filter(Boolean).join(' · ')
          || `${Number(ca.matched_jobs_count) || 0} việc làm phù hợp`,
        analyzedAt: formatDateVi(ca.created_at) ?? '—',
        matchedJobsCount: Number(ca.matched_jobs_count) || 0,
      }))
      setCandidates((prev) =>
        prev.map((item) =>
          item.id === candidateId
            ? {
                ...item,
                recentCvs: mappedCvs,
                lastActive: formatDateVi(detail?.profile?.last_login_at) ?? item.lastActive,
              }
            : item
        )
      )
    } catch {
      // Giữ thông tin cơ bản đã có nếu không tải được chi tiết
    }
  }

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchCandidates()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchCandidates])

  useEffect(() => {
    if (!toastMessage) return undefined
    const timer = setTimeout(() => setToastMessage(''), 3500)
    return () => clearTimeout(timer)
  }, [toastMessage])

  const handleConfirmAccountStatus = async (candidateId, { status, reason }) => {
    setErrorMessage('')
    setSubmittingId(candidateId)
    try {
      if (status === 'LOCKED') {
        await apiRequest(`/statistics/admin/candidates/${candidateId}/lock`, {
          method: 'PATCH',
          body: JSON.stringify({ reason }),
        })
      } else {
        await apiRequest(`/statistics/admin/candidates/${candidateId}/unlock`, {
          method: 'PATCH',
        })
      }

      setCandidates((prev) =>
        prev.map((item) =>
          item.id === candidateId
            ? { ...item, status, lockReason: status === 'LOCKED' ? reason : '' }
            : item
        )
      )
      setKpis((prev) => {
        if (!prev) return prev
        const delta = status === 'LOCKED' ? 1 : -1
        return {
          ...prev,
          active_candidates: Math.max(0, (Number(prev.active_candidates) || 0) - delta),
          locked_candidates: Math.max(0, (Number(prev.locked_candidates) || 0) + delta),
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

  // Tính toán 4 chỉ số tổng quan
  const stats = useMemo(() => {
    if (kpis) {
      return {
        total: Number(kpis.total_candidates) || 0,
        active: Number(kpis.active_candidates) || 0,
        locked: Number(kpis.locked_candidates) || 0,
        totalCvs: Number(kpis.total_cv_analyses) || 0,
      }
    }
    const total = candidates.length
    const active = candidates.filter((c) => c.status === 'ACTIVE').length
    const locked = candidates.filter((c) => c.status === 'LOCKED').length
    const totalCvs = candidates.reduce((sum, c) => sum + (Number(c.cvCount) || 0), 0)
    return { total, active, locked, totalCvs }
  }, [candidates, kpis])

  // Lọc & sắp xếp danh sách
  const filteredCandidates = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    const list = candidates.filter((item) => {
      const matchSearch =
        !q ||
        item.fullName.toLowerCase().includes(q) ||
        item.email.toLowerCase().includes(q) ||
        item.id.toLowerCase().includes(q) ||
        item.candidateCode.toLowerCase().includes(q)
      const matchStatus = statusFilter === 'ALL' || item.status === statusFilter
      const matchCv =
        cvFilter === 'ALL' ||
        (cvFilter === 'HAS_CV' && item.cvCount > 0) ||
        (cvFilter === 'NO_CV' && item.cvCount === 0)
      return matchSearch && matchStatus && matchCv
    })

    if (sortOrder === 'MOST_CVS') {
      return [...list].sort((a, b) => (Number(b.cvCount) || 0) - (Number(a.cvCount) || 0))
    }

    return [...list].sort(
      (a, b) =>
        getDateTimestamp(b.joinedAtRaw || b.joinedAt)
        - getDateTimestamp(a.joinedAtRaw || a.joinedAt)
    )
  }, [candidates, searchQuery, statusFilter, cvFilter, sortOrder])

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
              aria-current="page"
              className="shrink-0 rounded-xl bg-cview-primary px-4 py-2.5 text-sm font-bold !text-white lg:flex lg:w-full lg:items-center lg:py-3"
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
              className="shrink-0 rounded-xl px-4 py-2.5 text-sm text-cview-dark/70 transition hover:bg-cview-mint hover:text-cview-primary lg:flex lg:w-full lg:items-center lg:py-3"
            >
              An ninh & Hệ thống
            </Link>
          </nav>
        </div>

        <div className="hidden text-xs text-cview-dark/50 lg:block">
          <p className="mb-1 font-bold tracking-wide text-cview-dark/65">PHẠM VI QUẢN TRỊ</p>
          <p>Quản lý tài khoản ứng viên</p>
          <p>Múi giờ: UTC+7</p>
        </div>
      </aside>

      {/* NỘI DUNG CHÍNH */}
      <main className="min-w-0 px-4 py-6 sm:px-6 lg:ml-64 lg:px-8 lg:py-8">
        <div className="mx-auto max-w-[1440px]">
          <header className="mb-7 flex flex-col gap-4 border-b border-cview-dark/10 pb-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.12em] text-cview-primary">
                Quản trị CView <span className="text-cview-dark/40">/ Ứng viên</span>
              </div>
              <div className="mt-1 text-xs text-cview-dark/50">
                Quản lý hồ sơ người tìm việc và lịch sử sử dụng phân tích CV
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={fetchCandidates}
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

          <h2 className="mb-6 text-3xl font-extrabold tracking-tight text-cview-dark">Quản lý thông tin ứng viên</h2>

          {errorMessage && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          {/* 4 STAT CARDS */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tổng ứng viên</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.total}</div>
            </div>
            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-primary">Đang hoạt động</div>
              <div className="text-3xl font-extrabold text-cview-dark">{stats.active}</div>
            </div>
            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tổng lượt phân tích CV</div>
              <div className="text-3xl font-extrabold text-cview-primary">{stats.totalCvs}</div>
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
                aria-label="Tìm ứng viên"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value)
                  setCurrentPage(1)
                }}
                placeholder="Tìm tên, email hoặc mã UV..."
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-4 py-2 text-xs outline-none focus:border-cview-primary"
              />

              <select
                aria-label="Lọc theo trạng thái tài khoản"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Trạng thái: Tất cả</option>
                <option value="ACTIVE">{getAccountStatusLabel('ACTIVE')}</option>
                <option value="LOCKED">{getAccountStatusLabel('LOCKED')}</option>
              </select>

              <select
                aria-label="Lọc theo tình trạng CV"
                value={cvFilter}
                onChange={(e) => {
                  setCvFilter(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="ALL">Hồ sơ CV: Tất cả</option>
                <option value="HAS_CV">Đã tải lên CV</option>
                <option value="NO_CV">Chưa có CV</option>
              </select>

              <select
                aria-label="Sắp xếp ứng viên"
                value={sortOrder}
                onChange={(e) => {
                  setSortOrder(e.target.value)
                  setCurrentPage(1)
                }}
                className="rounded-xl border border-cview-dark/10 bg-cview-background px-3 py-2 text-xs font-semibold text-cview-dark/75 outline-none focus:border-cview-primary"
              >
                <option value="NEWEST">Mới tham gia nhất</option>
                <option value="MOST_CVS">Phân tích CV nhiều nhất</option>
              </select>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[860px] text-left text-xs">
                <thead>
                  <tr className="border-b border-cview-dark/10 bg-cview-background text-cview-dark/65">
                    <th className="py-3 px-4">Ứng viên</th>
                    <th className="py-3 px-4">Vị trí mục tiêu</th>
                    <th className="py-3 px-4">Hoạt động CView</th>
                    <th className="py-3 px-4">Hoạt động cuối</th>
                    <th className="py-3 px-4">Trạng thái</th>
                    <th className="py-3 px-4 text-center">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cview-dark/5">
                  {filteredCandidates.length > 0 ? (
                    filteredCandidates.map((item) => {
                      const isLocked = item.status === 'LOCKED'
                      return (
                        <tr
                          key={item.id}
                          className={`transition-colors ${
                            isLocked ? 'bg-cview-accent/5 hover:bg-cview-accent/10' : 'hover:bg-cview-mint/20'
                          }`}
                        >
                          <td className="py-3.5 px-4">
                            <div className="font-bold text-cview-dark">{item.fullName}</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/55">
                              {item.email} · <span className="font-mono">{item.candidateCode || item.id}</span>
                            </div>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="font-semibold text-cview-dark/85">{item.targetRole ?? 'Chưa cập nhật'}</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/50">{item.location ?? 'Chưa cập nhật'}</div>
                          </td>
                          <td className="py-3.5 px-4">
                            <div className="font-bold text-cview-primary">{item.cvCount ?? 0} CV đã phân tích</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/55">{item.savedJobsCount ?? 0} việc làm đã lưu</div>
                          </td>
                          <td className="py-3.5 px-4 text-cview-dark/70">
                            <div>{item.lastActive ?? 'Chưa có hoạt động'}</div>
                            <div className="mt-0.5 text-[11px] text-cview-dark/45">Tham gia: {item.joinedAt ?? '—'}</div>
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
                            <div className="flex items-center justify-center gap-2">
                              <button
                                type="button"
                                onClick={() => handleOpenCandidateDetail(item.id)}
                                className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 text-[11px] font-bold text-cview-dark transition hover:border-cview-primary hover:text-cview-primary"
                              >
                                Xem hồ sơ
                              </button>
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
                      <td colSpan={6} className="py-8 text-center text-cview-dark/50">
                        Không tìm thấy ứng viên nào khớp với bộ lọc hiện tại.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
            {totalItems > pageSize && (
              <div className="mt-4 flex items-center justify-between border-t border-cview-dark/10 pt-4 text-xs">
                <span className="text-cview-dark/60">
                  Trang {currentPage} / {Math.max(1, Math.ceil(totalItems / pageSize))} · Tổng {totalItems} ứng viên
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

      <CandidateDetailModal
        candidate={selectedCandidate}
        onClose={() => setSelectedCandidateId(null)}
        onOpenStatusModal={(candidate) => setStatusTarget(candidate)}
      />

      <AccountStatusModal
        target={statusTarget}
        roleLabel="Ứng viên"
        onClose={() => setStatusTarget(null)}
        onConfirm={handleConfirmAccountStatus}
        submittingId={submittingId}
      />
    </div>
  )
}