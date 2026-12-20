import { useEffect } from 'react'
import { getAccountStatusLabel } from '../../utils/statusLabels'

function getInitials(name = '') {
  return (
    name
      .trim()
      .split(/\s+/)
      .slice(-2)
      .map((w) => w[0])
      .join('')
      .toUpperCase() || 'UV'
  )
}

export default function CandidateDetailModal({
  candidate,
  onClose,
  onOpenStatusModal,
}) {
  useEffect(() => {
    if (!candidate) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [candidate, onClose])

  if (!candidate) return null

  const isLocked = candidate.status === 'LOCKED'
  const recentCvs = Array.isArray(candidate.recentCvs) ? candidate.recentCvs : []

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="candidate-detail-title"
        className="my-auto max-h-[calc(100vh-2rem)] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-cview-mint text-base font-extrabold text-cview-primary">
              {getInitials(candidate.fullName)}
            </div>
            <div>
              <h2 id="candidate-detail-title" className="text-xl font-extrabold text-cview-dark sm:text-2xl">
                {candidate.fullName}
              </h2>
              <p className="font-mono text-xs text-cview-dark/55">
                {candidate.id} · Tham gia {candidate.joinedAt}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="shrink-0 rounded-full bg-amber-50 px-4 py-1.5 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Đóng ✕
          </button>
        </div>

        {/* Thông tin liên hệ & trạng thái tài khoản */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-extrabold text-cview-dark">Thông tin liên hệ & Tài khoản</span>
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                isLocked
                  ? 'bg-cview-accent/15 text-cview-accent'
                  : 'bg-cview-mint text-cview-primary'
              }`}
            >
              {getAccountStatusLabel(candidate.status)}
            </span>
          </div>
          <div className="mt-2 grid grid-cols-1 gap-1.5 text-cview-dark/80 sm:grid-cols-2">
            <div>Email: <span className="font-semibold">{candidate.email}</span></div>
            <div>Số điện thoại: <span className="font-semibold">{candidate.phone || 'Chưa cập nhật'}</span></div>
            <div>Khu vực: <span className="font-semibold">{candidate.location || 'Chưa cập nhật'}</span></div>
            <div>Đăng nhập cuối: <span className="font-semibold">{candidate.lastActive}</span></div>
          </div>
          {isLocked && candidate.lockReason && (
            <div className="mt-2.5 rounded-xl bg-cview-accent/10 px-3 py-2 text-[11px] font-semibold text-cview-accent">
              Lý do khóa: {candidate.lockReason}
            </div>
          )}
        </div>

        {/* Hồ sơ nghề nghiệp & Chỉ số CView */}
        <div className="mt-3 rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-4 text-xs">
          <div className="font-extrabold text-cview-dark">
            Vị trí mục tiêu: {candidate.targetRole || 'Chưa cập nhật'} · {candidate.experience || 'Chưa rõ kinh nghiệm'}
          </div>
          <div className="mt-2 flex flex-wrap gap-4 text-cview-dark/75">
            <span>CV đã phân tích: <strong className="text-cview-primary">{candidate.cvCount}</strong></span>
            <span>Việc làm đã lưu: <strong className="text-cview-dark">{candidate.savedJobsCount}</strong></span>
          </div>
        </div>

        {/* Lịch sử phân tích CV gần đây */}
        <div className="mt-5">
          <h3 className="mb-2.5 text-sm font-extrabold text-cview-dark">Lịch sử phân tích CV gần đây</h3>
          {recentCvs.length > 0 ? (
            <div className="space-y-2">
              {recentCvs.map((cv) => (
                <div
                  key={cv.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-cview-dark/10 bg-cview-background/60 px-4 py-3 text-xs"
                >
                  <div>
                    <div className="font-bold text-cview-dark">{cv.fileName}</div>
                    <div className="mt-0.5 text-[11px] text-cview-dark/55">
                      Đối chiếu: {cv.matchedJob} · {cv.analyzedAt}
                    </div>
                  </div>
                  <span className="rounded-full bg-cview-mint px-3 py-1 font-extrabold text-cview-primary">
                    Tìm thấy: {cv.matchedJobsCount ?? 0} việc làm
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-cview-dark/15 p-5 text-center text-xs text-cview-dark/50">
              Ứng viên chưa có lượt phân tích CV nào trên hệ thống.
            </div>
          )}
        </div>

        {/* Cụm nút hành động */}
        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-full bg-amber-50 px-5 py-3 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Đóng cửa sổ
          </button>
          <button
            type="button"
            onClick={() => {
              onClose()
              onOpenStatusModal(candidate)
            }}
            className={`rounded-full px-5 py-3 text-xs font-bold text-white transition ${
              isLocked
                ? 'bg-cview-primary hover:bg-cview-primary/90'
                : 'bg-cview-accent hover:bg-cview-accent/90'
            }`}
          >
            {isLocked ? '✓ Mở khóa tài khoản' : 'Khóa tài khoản ứng viên'}
          </button>
        </div>
      </div>
    </div>
  )
}