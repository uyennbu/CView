import { useEffect } from 'react'
import { getAccountStatusLabel, getJobStatusLabel, getRecruiterVerificationStatusLabel } from '../../utils/statusLabels'

const MST_STATUS_CLASS = {
  VERIFIED: 'bg-cview-mint text-cview-primary',
  PENDING: 'bg-amber-100 text-amber-900',
  REJECTED: 'bg-cview-accent/15 text-cview-accent',
  UNVERIFIED: 'bg-cview-dark/10 text-cview-dark/70',
}

export default function RecruiterDetailModal({
  recruiter,
  onClose,
  onVerifyMst,
  onOpenStatusModal,
}) {
  useEffect(() => {
    if (!recruiter) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [recruiter, onClose])

  if (!recruiter) return null

  const isLocked = recruiter.status === 'LOCKED'
  const mstBadgeClass = MST_STATUS_CLASS[recruiter.mstStatus] || MST_STATUS_CLASS.UNVERIFIED
  const canVerifyMst = recruiter.mstStatus === 'PENDING' || recruiter.mstStatus === 'UNVERIFIED'
  const recentJobs = Array.isArray(recruiter.recentJobs) ? recruiter.recentJobs : []

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="recruiter-detail-title"
        className="my-auto max-h-[calc(100vh-2rem)] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="recruiter-detail-title" className="text-xl font-extrabold text-cview-dark sm:text-2xl">
              {recruiter.companyName}
            </h2>
            <p className="mt-0.5 font-mono text-xs text-cview-dark/55">
              {recruiter.id} · Mã số thuế: <strong className="text-cview-dark">{recruiter.taxCode || 'Chưa cung cấp'}</strong>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="shrink-0 rounded-full bg-amber-50 px-4 py-1.5 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Đóng ✕
          </button>
        </div>

        {/* Khối pháp lý doanh nghiệp & người đại diện */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-extrabold text-amber-900">Hồ sơ pháp lý & Người đại diện</span>
            <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${mstBadgeClass}`}>
              {getRecruiterVerificationStatusLabel(recruiter.mstStatus)}
            </span>
          </div>

          <div className="mt-2.5 grid grid-cols-1 gap-1.5 text-cview-dark/80 sm:grid-cols-2">
            <div>Người phụ trách: <span className="font-semibold">{recruiter.contactName}</span></div>
            <div>Chức vụ: <span className="font-semibold">{recruiter.contactRole || 'Nhà tuyển dụng'}</span></div>
            <div>Email công việc: <span className="font-semibold">{recruiter.email}</span></div>
            <div>Số điện thoại: <span className="font-semibold">{recruiter.phone || 'Chưa cập nhật'}</span></div>
            <div className="sm:col-span-2">Địa chỉ trụ sở: <span className="font-semibold">{recruiter.address || 'Chưa cập nhật'}</span></div>
          </div>

          {isLocked && recruiter.lockReason && (
            <div className="mt-2.5 rounded-xl bg-cview-accent/10 px-3 py-2 text-[11px] font-semibold text-cview-accent">
              Lý do khóa tài khoản: {recruiter.lockReason}
            </div>
          )}
        </div>

        {/* Thống kê hoạt động đăng tin */}
        <div className="mt-3 rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-extrabold text-cview-dark">Thống kê tin tuyển dụng</span>
            <span className={`font-bold ${isLocked ? 'text-cview-accent' : 'text-cview-primary'}`}>
              Trạng thái TK: {getAccountStatusLabel(recruiter.status)}
            </span>
          </div>
          <div className="mt-2 flex flex-wrap gap-5 text-cview-dark/80">
            <span>Đang hiển thị: <strong className="text-cview-primary">{recruiter.approvedJobs}</strong></span>
            <span>Chờ kiểm duyệt: <strong className="text-amber-800">{recruiter.pendingJobs}</strong></span>
            <span>Bị từ chối: <strong className="text-cview-accent">{recruiter.rejectedJobs}</strong></span>
          </div>
        </div>

        {/* Danh sách tin tuyển dụng của doanh nghiệp */}
        <div className="mt-5">
          <h3 className="mb-2.5 text-sm font-extrabold text-cview-dark">Tin tuyển dụng gần đây</h3>
          {recentJobs.length > 0 ? (
            <div className="space-y-2">
              {recentJobs.map((job) => (
                <div
                  key={job.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-cview-dark/10 bg-cview-background/60 px-4 py-3 text-xs"
                >
                  <div>
                    <div className="font-bold text-cview-dark">{job.title}</div>
                    <div className="mt-0.5 text-[11px] text-cview-dark/55">
                      {job.id} · {job.salary} · Đăng ngày {job.postedAt}
                    </div>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                      job.status === 'APPROVED'
                        ? 'bg-cview-mint text-cview-primary'
                        : job.status === 'REJECTED'
                          ? 'bg-cview-accent/15 text-cview-accent'
                          : 'bg-amber-100 text-amber-900'
                    }`}
                  >
                    {getJobStatusLabel(job.status)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-cview-dark/15 p-5 text-center text-xs text-cview-dark/50">
              Doanh nghiệp chưa đăng tin tuyển dụng nào.
            </div>
          )}
        </div>

        {/* Cụm nút hành động */}
        <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
          {canVerifyMst && onVerifyMst && (
            <>
              <button
                type="button"
                onClick={() => {
                  onVerifyMst(recruiter.id, 'VERIFIED')
                  onClose()
                }}
                className="flex-1 rounded-full bg-cview-primary px-4 py-3 text-xs font-bold text-white transition hover:bg-cview-primary/90"
              >
                ✓ Duyệt xác thực
              </button>
              <button
                type="button"
                onClick={() => {
                  onVerifyMst(recruiter.id, 'REJECTED')
                  onClose()
                }}
                className="flex-1 rounded-full bg-amber-100 px-4 py-3 text-xs font-bold text-amber-950 transition hover:bg-amber-200"
              >
                Từ chối xác thực
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => {
              onClose()
              onOpenStatusModal(recruiter)
            }}
            className={`flex-1 rounded-full px-4 py-3 text-xs font-bold text-white transition ${
              isLocked
                ? 'bg-cview-primary hover:bg-cview-primary/90'
                : 'bg-cview-accent hover:bg-cview-accent/90'
            }`}
          >
            {isLocked ? '✓ Mở khóa tài khoản' : 'Khóa tài khoản NTD'}
          </button>
        </div>
      </div>
    </div>
  )
}