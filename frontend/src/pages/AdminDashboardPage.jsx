import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

export default function AdminDashboardPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const isAdmin = isAuthenticated && user?.roles?.includes('ADMIN')

  const [pendingJobs, setPendingJobs] = useState([])
  const [totalPending, setTotalPending] = useState(0)
  const [page, setPage] = useState(1)
  const [loadingList, setLoadingList] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [toastMessage, setToastMessage] = useState('')
  const [rejectTarget, setRejectTarget] = useState(null)
  const [rejectReason, setRejectReason] = useState('')
  const [submittingId, setSubmittingId] = useState(null)

  const fetchPendingJobs = useCallback(async () => {
    if (!isAdmin) return
    setLoadingList(true)
    setErrorMessage('')
    try {
      const res = await apiRequest(`/jobs/moderation/pending?page=${page}&limit=10`)
      setPendingJobs(res?.items || [])
      setTotalPending(res?.total || 0)
    } catch (err) {
      setErrorMessage(err.message || 'Không thể tải danh sách tin chờ duyệt.')
    } finally {
      setLoadingList(false)
    }
  }, [isAdmin, page])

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

  const handleApprove = async (jobId) => {
    setSubmittingId(jobId)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${jobId}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({ approval_status: 'APPROVED' }),
      })
      setToastMessage('Đã duyệt tin tuyển dụng thành công!')
      fetchPendingJobs()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể duyệt tin tuyển dụng.')
    } finally {
      setSubmittingId(null)
    }
  }

  const handleRejectSubmit = async (e) => {
    e.preventDefault()
    if (!rejectTarget) return
    setSubmittingId(rejectTarget.job_id)
    setErrorMessage('')
    try {
      await apiRequest(`/jobs/${rejectTarget.job_id}/moderation`, {
        method: 'PATCH',
        body: JSON.stringify({
          approval_status: 'REJECTED',
          rejection_reason:
            rejectReason.trim() || 'Nội dung tin tuyển dụng chưa đạt yêu cầu kiểm duyệt.',
        }),
      })
      setToastMessage('Đã từ chối tin tuyển dụng!')
      setRejectTarget(null)
      setRejectReason('')
      fetchPendingJobs()
    } catch (err) {
      setErrorMessage(err.message || 'Không thể từ chối tin tuyển dụng.')
    } finally {
      setSubmittingId(null)
    }
  }

  if (loading) {
    return (
      <main className="mx-auto max-w-[1160px] px-6 py-16 text-center text-sm text-gray-500">
        Đang kiểm tra quyền truy cập...
      </main>
    )
  }

  if (!isAdmin) {
    return (
      <main className="mx-auto max-w-[720px] px-6 py-12">
        <div className="rounded-2xl border border-gray-100 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-extrabold text-[#1A241E]">
            Khu vực Quản trị viên (Admin)
          </h1>
          <p className="mt-2 text-sm text-gray-600">
            Vui lòng đăng nhập bằng tài khoản có vai trò ADMIN để truy cập trang kiểm duyệt.
          </p>
          <div className="mt-6 flex justify-center">
            <Link
              to="/login"
              className="rounded-xl bg-[#1E5631] px-5 py-2.5 text-sm font-bold !text-white transition hover:bg-[#2b7a46]"
            >
              Đi tới trang Đăng nhập
            </Link>
          </div>
        </div>
      </main>
    )
  }

  const totalPages = Math.max(1, Math.ceil(totalPending / 10))

  return (
    <main className="mx-auto max-w-[1160px] px-6 py-8 md:px-10">
      {toastMessage && (
        <div className="fixed right-6 top-20 z-50 rounded-xl bg-emerald-600 px-5 py-3 text-xs font-bold text-white shadow-lg">
          {toastMessage}
        </div>
      )}

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#1A241E] lg:text-3xl">
            Admin Dashboard — Kiểm duyệt tin tuyển dụng
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Xin chào {user?.full_name || user?.username}, hiện có{' '}
            <span className="font-bold text-[#1E5631]">{totalPending}</span> tin đang chờ duyệt.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchPendingJobs}
          disabled={loadingList}
          className="rounded-xl border border-gray-200 bg-white px-4 py-2 text-xs font-semibold text-gray-700 shadow-2xs transition hover:bg-gray-50 disabled:opacity-50"
        >
          {loadingList ? 'Đang tải...' : 'Làm mới danh sách'}
        </button>
      </div>

      {errorMessage && (
        <div
          role="alert"
          className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-xs font-semibold text-red-600"
        >
          {errorMessage}
        </div>
      )}

      <div className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm sm:p-6">
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-gray-100 text-xs font-semibold text-gray-400">
                <th className="py-3.5 pr-4">Tin tuyển dụng</th>
                <th className="py-3.5 pr-4">Địa điểm</th>
                <th className="py-3.5 pr-4">Mức lương</th>
                <th className="py-3.5 pr-4">Ngày tạo</th>
                <th className="py-3.5 text-right">Kiểm duyệt</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50 text-sm">
              {loadingList ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-gray-400">
                    Đang tải danh sách tin chờ duyệt...
                  </td>
                </tr>
              ) : pendingJobs.length > 0 ? (
                pendingJobs.map((job) => (
                  <tr key={job.job_id} className="hover:bg-gray-50/50">
                    <td className="py-4 pr-4">
                      <div className="font-bold text-[#1A241E]">{job.title}</div>
                      <div className="text-xs text-gray-500">
                        {job.company_name || 'Doanh nghiệp'} · {job.position}
                      </div>
                    </td>
                    <td className="py-4 pr-4 text-xs text-gray-600">
                      {job.address?.city || 'Toàn quốc'}
                    </td>
                    <td className="py-4 pr-4 text-xs font-semibold text-[#1E5631]">
                      {job.is_salary_negotiable
                        ? 'Thỏa thuận'
                        : job.salary_min && job.salary_max
                          ? `${(job.salary_min / 1000000).toFixed(0)} - ${(job.salary_max / 1000000).toFixed(0)} triệu`
                          : 'Thỏa thuận'}
                    </td>
                    <td className="py-4 pr-4 text-xs text-gray-500">
                      {job.created_at
                        ? new Date(job.created_at).toLocaleDateString('vi-VN')
                        : '—'}
                    </td>
                    <td className="py-4 text-right">
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          disabled={submittingId === job.job_id}
                          onClick={() => handleApprove(job.job_id)}
                          className="rounded-lg bg-[#1E5631] px-3 py-1.5 text-xs font-bold text-white transition hover:bg-[#2b7a46] disabled:opacity-50"
                        >
                          Duyệt
                        </button>
                        <button
                          type="button"
                          disabled={submittingId === job.job_id}
                          onClick={() => {
                            setRejectTarget(job)
                            setRejectReason('')
                          }}
                          className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-bold text-red-600 transition hover:bg-red-100 disabled:opacity-50"
                        >
                          Từ chối
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-gray-400">
                    Không có tin tuyển dụng nào đang chờ duyệt.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {totalPages > 1 && (
          <div className="mt-4 flex items-center justify-end gap-2 border-t border-gray-100 pt-4 text-xs">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded-lg border border-gray-200 px-3 py-1.5 font-semibold disabled:opacity-40"
            >
              Trước
            </button>
            <span className="font-semibold text-gray-600">
              Trang {page} / {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded-lg border border-gray-200 px-3 py-1.5 font-semibold disabled:opacity-40"
            >
              Sau
            </button>
          </div>
        )}
      </div>

      {/* Modal nhập lý do từ chối */}
      {rejectTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <form
            onSubmit={handleRejectSubmit}
            className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl"
          >
            <h2 className="text-lg font-extrabold text-[#1A241E]">
              Từ chối tin tuyển dụng
            </h2>
            <p className="mt-1 text-xs text-gray-500">{rejectTarget.title}</p>

            <label className="mt-4 block text-xs font-bold text-gray-700">
              Lý do từ chối
            </label>
            <textarea
              rows={3}
              required
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Nhập lý do từ chối để nhà tuyển dụng chỉnh sửa..."
              className="mt-1.5 w-full rounded-xl border border-gray-200 p-3 text-sm outline-none focus:border-red-400"
            />

            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setRejectTarget(null)}
                className="rounded-xl border border-gray-200 px-4 py-2 text-xs font-semibold text-gray-600"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={submittingId === rejectTarget.job_id}
                className="rounded-xl bg-red-600 px-4 py-2 text-xs font-bold text-white hover:bg-red-700 disabled:opacity-50"
              >
                Xác nhận từ chối
              </button>
            </div>
          </form>
        </div>
      )}
    </main>
  )
}
