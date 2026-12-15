import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getAdminStatistics,
  getPendingModerationJobs,
  moderateJobPost,
} from '../services/adminService'
import RejectJobModal from '../components/admin/RejectJobModal'
import { getIncidentSeverityLabel, getJobStatusLabel, getRoleLabel } from '../utils/statusLabels'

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
  const [lastUpdated, setLastUpdated] = useState('')
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [rejectTarget, setRejectTarget] = useState(null)
  const [submittingId, setSubmittingId] = useState(null)

  const fetchDashboard = useCallback(async () => {
    if (!isAdmin) return
    setLoadingData(true)
    setErrorMessage('')
    try {
      const res = await apiRequest(`/jobs/moderation/pending?page=${page}&limit=10`)
      if (!Array.isArray(res?.items)) {
        throw new Error('Dữ liệu hàng đợi kiểm duyệt không hợp lệ.')
      }
      const items = res.items.filter((item) => item && typeof item === 'object' && !Array.isArray(item))
      const total = res.total == null ? Number.NaN : Number(res.total)
      setPendingJobs(items)
      setTotalPending(Number.isFinite(total) && total >= 0 ? total : items.length)
      setIsUsingMockData(false)
    } catch {
      setPendingJobs(mockDashboardData.priorityQueue)
      setTotalPending(mockDashboardData.statCards.pendingJobs.total)
      setIsUsingMockData(true)
      setErrorMessage('Không thể tải hàng đợi kiểm duyệt. Đang hiển thị dữ liệu mẫu; hãy kết nối lại để sử dụng thao tác kiểm duyệt.')
    } finally {
      setLoadingList(false)
    }
  }, [isAdmin, page])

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
    if (isUsingMockData) return
    const targetId = jobId
    setSubmittingId(targetId)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${targetId}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({
          approval_status: 'REJECTED',
          rejection_reason: reason,
        }),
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
            <div className="text-xs font-bold text-cview-accent">{overdueCount} tin quá hạn SLA</div>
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
          <header className="mb-7 flex flex-col gap-4 border-b border-cview-dark/10 pb-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.12em] text-cview-primary">
                Quản trị CView <span className="text-cview-dark/40">/ Tổng quan</span>
              </div>
              <div className="mt-1 text-xs text-cview-dark/50">
                Cập nhật mẫu: {dashboardData?.header?.lastUpdated || '25/11/2026 - 10:30 (UTC+7)'}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-cview-dark/10 bg-white px-4 py-2 text-xs font-semibold text-cview-dark/70">Toàn hệ thống</span>
              <span className="rounded-full bg-cview-mint px-4 py-2 text-xs font-bold text-cview-primary">{user?.username || 'Quản trị viên'}</span>
            </div>
          </header>

          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="mb-1 text-sm font-semibold text-cview-primary">Xin chào, {user?.username || 'Quản trị viên'}</p>
              <h2 className="text-3xl font-extrabold tracking-tight text-cview-dark">Tổng quan</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={fetchPendingJobs}
                className="rounded-xl border border-cview-dark/10 bg-white px-4 py-2.5 text-xs font-bold text-cview-dark transition hover:border-cview-primary/30 hover:bg-cview-mint/50 disabled:opacity-60"
                disabled={loadingList}
              >
                {loadingList ? 'Đang tải...' : 'Làm mới hàng đợi'}
              </button>
            </div>
          </div>

          {errorMessage && !rejectTarget && (
            <div role="alert" className="mb-5 rounded-2xl border border-cview-accent/25 bg-cview-accent/5 p-4 text-sm font-semibold text-cview-dark">
              {errorMessage}
            </div>
          )}

          <div className="mb-6 flex flex-col gap-3 rounded-2xl border border-cview-accent/20 bg-cview-accent/5 p-4 sm:flex-row sm:items-center sm:justify-between">
            <span className="text-sm font-bold text-cview-dark">
              {dashboardData?.header?.pendingSlaCount || 12} tin tuyển dụng đang chờ hơn 24 giờ
            </span>
            <a href="#moderation" className="w-fit rounded-xl bg-cview-accent px-4 py-2 text-xs font-bold text-white transition hover:bg-cview-accent/90">
              Xử lý hàng đợi quá SLA →
            </a>
          </div>

          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-cview-accent/20 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Tin đang chờ duyệt</div>
              <div className="mb-3 text-3xl font-extrabold text-cview-dark">
                {Number(totalPending || 0).toLocaleString('vi-VN')}
              </div>
              <div className="text-[11px] text-cview-dark/50">{getJobStatusLabel('PENDING')} · Hiện tại</div>
              <div className="mt-1 text-[11px] font-bold text-cview-accent">
                {dashboardData?.statCards?.pendingJobs?.overdue24h || 12} tin quá 24 giờ
              </div>
            </div>

            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Người dùng & nhà tuyển dụng</div>
              <div className="mb-3 text-3xl font-extrabold text-cview-dark">
                {dashboardData?.statCards?.usersAndRecruiters?.total?.toLocaleString()}
              </div>
              <div className="text-[11px] text-cview-dark/50">Tổng tài khoản hiện tại</div>
              <div className="mt-1 text-[11px] font-bold text-cview-primary">
                {dashboardData?.statCards?.usersAndRecruiters?.candidates?.toLocaleString()} ứng viên · {dashboardData?.statCards?.usersAndRecruiters?.recruiters?.toLocaleString()} NTD
              </div>
            </div>

            <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/50 p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Phân tích CV trong 30 ngày</div>
              <div className="mb-3 text-3xl font-extrabold text-cview-dark">
                {dashboardData?.statCards?.cvAnalyses?.total30Days?.toLocaleString()}
              </div>
              <div className="text-[11px] text-cview-dark/55">
                {dashboardData?.statCards?.cvAnalyses?.totalPairs?.toLocaleString()} cặp CV – Job
              </div>
              <div className="mt-1 text-[11px] font-bold text-cview-primary">
                Điểm phù hợp trung bình: {dashboardData?.statCards?.cvAnalyses?.avgMatchingScore} /100
              </div>
            </div>

            <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
              <div className="mb-2 text-xs font-semibold text-cview-dark/60">Sức khỏe hệ thống · 24 giờ</div>
              <div className="mb-3 text-3xl font-extrabold text-cview-dark">
                {dashboardData?.statCards?.systemHealth?.avgResponseMs} ms
              </div>
              <div className="text-[11px] text-cview-dark/50">Thời gian API trung bình</div>
              <div className="mt-1 text-[11px] font-bold text-cview-accent">
                {dashboardData?.statCards?.systemHealth?.criticalErrorsCount} lỗi {getIncidentSeverityLabel('CRITICAL').toLowerCase()} cần xử lý
              </div>
            </div>
          </div>

          <div className="mb-6 grid grid-cols-1 gap-5 xl:grid-cols-3">
            <section id="moderation" className="min-w-0 rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6 xl:col-span-2">
              <div>
                <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Hàng đợi ưu tiên</h3>
                    <p className="text-xs text-cview-dark/50">{getJobStatusLabel('PENDING')} · {pendingJobs.length}/{Number(totalPending || 0).toLocaleString('vi-VN')} tin đang chờ</p>
                  </div>
                  {isUsingMockData && <span className="rounded-full bg-amber-100 px-3 py-1 text-[11px] font-bold text-amber-800">Dữ liệu mẫu</span>}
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
                        return (
                          <tr key={jobId} className="transition-colors hover:bg-cview-mint/30">
                            <td className="py-3 px-3">
                              <div className="font-bold text-cview-dark">{job.position || job.title}</div>
                              <div className="text-[10px] text-cview-dark/45">{jobId}</div>
                            </td>
                            <td className="py-3 px-3">
                              <div className="font-semibold">{job.company || job.company_name || 'Doanh nghiệp'}</div>
                              <div className={`text-[10px] ${job.verified !== false ? 'text-cview-primary' : 'text-amber-700'}`}>
                                {job.verified !== false ? '✓ MST đã xác thực' : 'MST chưa xác thực'}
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
                              <div className={`text-[10px] font-bold ${job.isOverdue ? 'text-cview-accent' : 'text-cview-dark/45'}`}>
                                {job.slaText || 'Trong hạn SLA'}
                              </div>
                            </td>
                            <td className="py-3 px-3">
                              <div className="flex justify-center gap-2">
                                <button
                                  type="button"
                                  disabled={isUsingMockData || submittingId === jobId}
                                  onClick={() => handleApprove(jobId)}
                                  className="rounded-lg bg-cview-mint px-3 py-1.5 text-[11px] font-bold text-cview-primary transition hover:bg-cview-primary/15 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  Duyệt
                                </button>
                                <button
                                  type="button"
                                  disabled={isUsingMockData || submittingId === jobId}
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
              </div>

            </section>

            <section id="matching" className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Chất lượng ghép cặp</h3>
                <p className="mb-6 text-xs text-cview-dark/50">268.400 cặp CV – Job · 30 ngày</p>

                <div className="flex justify-center mb-6">
                  <div className="relative w-36 h-36 flex items-center justify-center">
                    <div className="flex h-32 w-32 items-center justify-center rounded-full border-[12px] border-cview-primary border-t-cview-yellow border-r-cview-accent/40">
                      <div className="text-center">
                        <span className="text-2xl font-extrabold text-cview-dark">{dashboardData?.matchingQuality?.avgScore}</span>
                        <div className="text-[10px] text-cview-dark/50">Điểm TB</div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  {(Array.isArray(dashboardData?.matchingQuality?.categories)
                    ? dashboardData.matchingQuality.categories.filter((cat) => cat && typeof cat === 'object')
                    : []).map((cat, index) => (
                      <div key={cat.label ?? index} className="flex items-center justify-between">
                        <span className="text-cview-dark/65">{cat.label ?? '—'}</span>
                        <span className="rounded-full bg-cview-mint px-3 py-1 text-[11px] font-bold text-cview-primary">
                          {cat.percent ?? 0}%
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
              <p className="mb-4 text-xs text-cview-dark/50">2.480 tài khoản mới · 27/10–25/11/2026</p>

              <div className="flex gap-3 mb-4">
                <span className="flex-1 rounded-full bg-cview-mint px-4 py-1.5 text-center text-xs font-semibold text-cview-primary">
                  Ứng viên · 2.232
                </span>
                <span className="flex-1 rounded-full bg-cview-yellow px-4 py-1.5 text-center text-xs font-semibold text-cview-dark">
                  Nhà tuyển dụng · 248
                </span>
              </div>

              <div className="mb-4 flex h-32 items-center justify-center rounded-xl border border-cview-dark/10 bg-cview-mint/30 text-xs text-cview-dark/50">
                Biểu đồ tăng trưởng sẽ hiển thị khi có dữ liệu báo cáo
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-cview-dark/10 bg-cview-background p-3">
                  <div className="font-extrabold text-cview-dark">14.860 CV tải lên</div>
                  <div className="text-[10px] text-cview-dark/50">Trong 30 ngày</div>
                </div>
                <div className="rounded-xl border border-cview-dark/10 bg-cview-background p-3">
                  <div className="font-extrabold text-cview-dark">580 tin đăng mới</div>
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
                      {(Array.isArray(dashboardData?.skillGaps)
                        ? dashboardData.skillGaps.filter((item) => item && typeof item === 'object')
                        : []).map((item, index) => (
                          <tr key={item.skill ?? index}>
                            <td className="py-2.5 px-3 font-bold text-cview-dark">{item.skill ?? '—'}</td>
                            <td className="py-2.5 px-3 text-cview-dark/60">{item.requiredJobs ?? 0} tin</td>
                            <td className="py-2.5 px-3">
                              <div className="mb-1 text-[11px] font-bold text-cview-accent">{item.gapPercent ?? 0}% cặp còn thiếu</div>
                              <div className="h-1.5 w-full overflow-hidden rounded-full bg-cview-dark/10">
                                <div className="h-full bg-cview-primary" style={{ width: `${item.gapPercent ?? 0}%` }}></div>
                              </div>
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              </div>

            </section>

            <section id="security" className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Đăng nhập bất thường</h3>
                <p className="mb-4 text-xs text-cview-dark/50">24 giờ · Cảnh báo ≥20 lần thất bại / IP / 10 phút</p>

                <div className="space-y-2 mb-4">
                  {(Array.isArray(dashboardData?.suspiciousLogins)
                    ? dashboardData.suspiciousLogins.filter((item) => item && typeof item === 'object')
                    : []).map((item, index) => (
                      <div key={item.ip ?? index} className="flex items-center justify-between gap-2 rounded-xl border border-cview-dark/10 bg-cview-background p-3 text-xs">
                        <span className="font-mono font-semibold text-cview-dark">{item.ip ?? '—'}</span>
                        <span className="font-bold text-cview-accent">{item.failedCount ?? 0} lần thất bại</span>
                      </div>
                    ))}
                </div>
              </div>

            </section>

            <section className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-4 shadow-sm sm:p-6">
              <div>
                <h3 className="mb-1 text-lg font-extrabold text-cview-dark">Sự cố cần chú ý</h3>
                <p className="mb-4 text-xs text-cview-dark/50">24 giờ · 3 Critical · 24 Error · 61 Warning</p>

                <div className="space-y-2 mb-4">
                  {(Array.isArray(dashboardData?.criticalIncidents)
                    ? dashboardData.criticalIncidents.filter((item) => item && typeof item === 'object')
                    : []).map((item, index) => (
                      <div key={`${item.time ?? index}-${item.code ?? ''}`} className="flex items-center justify-between gap-3 rounded-xl border border-cview-dark/10 bg-cview-background p-3 text-xs">
                        <div className="flex gap-3 items-center">
                          <span className="text-[11px] text-cview-dark/45">{item.time ?? '—'}</span>
                          <div>
                            <div className="font-bold text-cview-dark">{item.service ?? '—'}</div>
                            <div className="font-mono text-[10px] text-cview-accent">{item.code ?? '—'}</div>
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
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
          isUsingMockData={false}
          submittingId={submittingId}
          errorMessage={errorMessage}
        />
      )}
    </div>
  )
}
