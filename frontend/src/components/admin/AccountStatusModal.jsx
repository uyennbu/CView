import { useEffect, useState } from 'react'
import { getAccountStatusLabel } from '../../utils/statusLabels'

const LOCK_REASON_GROUPS = [
  'Spam / Đăng nội dung rác',
  'Thông tin giả mạo / Không chính xác',
  'Vi phạm điều khoản & chính sách CView',
  'Hành vi đăng nhập / thao tác bất thường',
  'Lý do khác',
]

export default function AccountStatusModal(props) {
  if (!props.target) return null
  const targetKey = `${props.target.id}-${props.target.status}`
  return <AccountStatusModalForm key={targetKey} {...props} />
}

function AccountStatusModalForm({
  target,
  roleLabel = 'Tài khoản',
  onClose,
  onConfirm,
  submittingId = null,
}) {
  const isLocking = target.status !== 'LOCKED'
  const [reasonGroup, setReasonGroup] = useState(LOCK_REASON_GROUPS[0])
  const [detailReason, setDetailReason] = useState('')

  const isSubmitting = submittingId === target.id
  const trimmedDetail = detailReason.trim()
  const displayName = target.companyName || target.fullName || target.name || 'Người dùng'

  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !isSubmitting) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isSubmitting, onClose])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (isLocking && !trimmedDetail) return
    if (isSubmitting) return

    const nextStatus = isLocking ? 'LOCKED' : 'ACTIVE'
    const combinedReason = isLocking
      ? `[${reasonGroup}] ${trimmedDetail}`
      : trimmedDetail || 'Quản trị viên mở khóa tài khoản.'

    onConfirm(target.id, { status: nextStatus, reason: combinedReason })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <form
        onSubmit={handleSubmit}
        role="dialog"
        aria-modal="true"
        aria-labelledby="account-status-modal-title"
        className="my-auto w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <h2
            id="account-status-modal-title"
            className={`text-2xl font-extrabold ${isLocking ? 'text-cview-accent' : 'text-cview-primary'}`}
          >
            {isLocking ? `Khóa tài khoản ${roleLabel.toLowerCase()}` : `Mở khóa tài khoản ${roleLabel.toLowerCase()}`}
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="shrink-0 rounded-full bg-amber-50 px-4 py-1.5 text-xs font-bold text-cview-dark transition hover:bg-amber-100 disabled:opacity-50"
          >
            Đóng ✕
          </button>
        </div>

        {/* Thẻ đối tượng thao tác */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4 text-xs">
          <div className="text-sm font-extrabold text-cview-dark">
            {displayName} · {target.id}
          </div>
          <div className="mt-0.5 text-cview-dark/70">{target.email}</div>
          <div className="mt-1.5 font-bold text-amber-900">
            Trạng thái hiện tại: {getAccountStatusLabel(target.status)}
          </div>
        </div>

        {isLocking && (
          <div className="mt-5">
            <label htmlFor="lock-reason-group" className="block text-xs font-extrabold text-cview-dark">
              Nhóm lý do khóa <span className="text-cview-accent">*</span>
            </label>
            <select
              id="lock-reason-group"
              value={reasonGroup}
              onChange={(e) => setReasonGroup(e.target.value)}
              disabled={isSubmitting}
              className="mt-2 w-full rounded-2xl border border-cview-dark/15 bg-white px-4 py-3 text-xs font-medium text-cview-dark outline-none focus:border-cview-primary"
            >
              {LOCK_REASON_GROUPS.map((group) => (
                <option key={group} value={group}>
                  {group}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="mt-4">
          <label htmlFor="status-detail-reason" className="block text-xs font-extrabold text-cview-dark">
            {isLocking ? (
              <>
                Lý do chi tiết <span className="text-cview-accent">*</span>
              </>
            ) : (
              'Ghi chú mở khóa (không bắt buộc)'
            )}
          </label>
          <div className="mt-2 rounded-2xl border border-cview-dark/15 p-3.5 focus-within:border-cview-primary">
            <textarea
              id="status-detail-reason"
              rows={3}
              required={isLocking}
              maxLength={500}
              value={detailReason}
              onChange={(e) => setDetailReason(e.target.value)}
              disabled={isSubmitting}
              placeholder={
                isLocking
                  ? 'Nhập chi tiết vi phạm hoặc lý do tạm khóa tài khoản này...'
                  : 'Ví dụ: Đã xác minh lại thông tin với chủ tài khoản...'
              }
              className="w-full resize-none text-xs leading-relaxed text-cview-dark outline-none"
            />
            <div className="mt-2 text-[11px] text-cview-dark/45">
              {isLocking ? 'Bắt buộc nhập lý do' : 'Lưu vào nhật ký quản trị'} · {trimmedDetail.length}/500 ký tự
            </div>
          </div>
        </div>

        {/* Nút hành động */}
        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="rounded-full bg-amber-50 px-5 py-3 text-xs font-bold text-cview-dark transition hover:bg-amber-100 disabled:opacity-50"
          >
            Hủy bỏ
          </button>
          <button
            type="submit"
            disabled={(isLocking && !trimmedDetail) || isSubmitting}
            className={`rounded-full px-5 py-3 text-xs font-bold text-white transition disabled:cursor-not-allowed disabled:opacity-50 ${
              isLocking
                ? 'bg-cview-accent hover:bg-cview-accent/90'
                : 'bg-cview-primary hover:bg-cview-primary/90'
            }`}
          >
            {isSubmitting
              ? 'Đang xử lý...'
              : isLocking
                ? 'Xác nhận khóa tài khoản'
                : 'Xác nhận mở khóa'}
          </button>
        </div>
      </form>
    </div>
  )
}