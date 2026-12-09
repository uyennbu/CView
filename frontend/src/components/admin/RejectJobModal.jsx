import { useEffect, useState } from 'react'

const REJECT_REASON_GROUPS = [
  {
    value: 'Nội dung & mô tả công việc',
    hint: 'Ví dụ: mô tả chưa rõ, thiếu nhiệm vụ chính hoặc nội dung bị trùng lặp.',
  },
  {
    value: 'Yêu cầu & điều kiện tuyển dụng',
    hint: 'Ví dụ: yêu cầu chưa cụ thể, không phù hợp vị trí hoặc có điều kiện tuyển dụng không phù hợp.',
  },
  {
    value: 'Thông tin doanh nghiệp & liên hệ',
    hint: 'Ví dụ: thiếu thông tin doanh nghiệp, thông tin liên hệ hoặc dữ liệu xác thực chưa khớp.',
  },
  {
    value: 'Lương, phúc lợi & địa điểm làm việc',
    hint: 'Ví dụ: mức lương chưa hợp lệ, quyền lợi chưa rõ hoặc địa điểm làm việc không nhất quán.',
  },
  {
    value: 'Tính xác thực & tuân thủ chính sách',
    hint: 'Ví dụ: thông tin gây hiểu nhầm, nội dung vi phạm chính sách hoặc quy định hiện hành.',
  },
  {
    value: 'Lý do khác',
    hint: 'Chọn nhóm này nếu vấn đề chưa phù hợp với các nhóm phía trên.',
  },
]

export default function RejectJobModal({
  job,
  onClose,
  onSubmit,
  isUsingMockData = false,
  submittingId = null,
  errorMessage = '',
}) {
  const [reasonGroup, setReasonGroup] = useState(REJECT_REASON_GROUPS[0].value)
  const [detailReason, setDetailReason] = useState('')

  const jobId = job ? job.id || job.job_id : null
  const title = job?.position || job?.title || 'Tin tuyển dụng'
  const company = job?.company || job?.company_name || 'Doanh nghiệp'
  const isSubmitting = Boolean(job && submittingId === jobId)
  const trimmedDetail = detailReason.trim()
  const isDisabled = isUsingMockData || isSubmitting || !onSubmit
  const selectedReasonGroup = REJECT_REASON_GROUPS.find((group) => group.value === reasonGroup)

  useEffect(() => {
    if (!job) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !isSubmitting) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [job, isSubmitting, onClose])

  if (!job) return null

  const handleFormSubmit = (e) => {
    e.preventDefault()
    if (!trimmedDetail || isDisabled) return
    const combinedReason = `[${reasonGroup}] ${trimmedDetail}`
    onSubmit(jobId, combinedReason)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <form
        onSubmit={handleFormSubmit}
        role="dialog"
        aria-modal="true"
        aria-labelledby="reject-job-dialog-title"
        className="my-auto w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <h2 id="reject-job-dialog-title" className="text-2xl font-extrabold text-cview-accent">
            Từ chối tin tuyển dụng
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="shrink-0 rounded-full bg-amber-50 px-4 py-1.5 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Đóng ✕
          </button>
        </div>

        {/* Thẻ tóm tắt tin đang xử lý */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4">
          <div className="text-sm font-extrabold text-cview-dark">
            {title} · {jobId}
          </div>
          <div className="mt-0.5 text-xs text-cview-dark/65">{company} · Đang chờ duyệt</div>
        </div>

        {errorMessage && (
          <div role="alert" className="mt-4 rounded-xl bg-cview-accent/10 p-3 text-xs font-semibold text-cview-accent">
            {errorMessage}
          </div>
        )}

        {/* Dropdown Nhóm lý do */}
        <div className="mt-5">
          <label htmlFor="reject-reason-group" className="block text-xs font-extrabold text-cview-dark">
            Nhóm vấn đề <span className="text-cview-accent">*</span>
          </label>
          <select
            id="reject-reason-group"
            aria-describedby="reject-reason-group-hint"
            value={reasonGroup}
            onChange={(e) => setReasonGroup(e.target.value)}
            disabled={isSubmitting}
            className="mt-2 w-full rounded-2xl border border-cview-dark/15 bg-white px-4 py-3 text-xs font-medium text-cview-dark outline-none focus:border-cview-primary"
          >
            {REJECT_REASON_GROUPS.map((group) => (
              <option key={group.value} value={group.value}>
                {group.value}
              </option>
            ))}
          </select>
          <p id="reject-reason-group-hint" className="mt-2 text-[11px] leading-relaxed text-cview-dark/55">
            {selectedReasonGroup?.hint}
          </p>
        </div>

        {/* Textarea Lý do chi tiết */}
        <div className="mt-4">
          <label htmlFor="reject-reason-detail" className="block text-xs font-extrabold text-cview-dark">
            Lý do chi tiết gửi nhà tuyển dụng <span className="text-cview-accent">*</span>
          </label>
          <div className="mt-2 rounded-2xl border border-cview-dark/15 p-3.5 focus-within:border-cview-accent">
            <textarea
              id="reject-reason-detail"
              rows={3}
              required
              maxLength={900}
              value={detailReason}
              onChange={(e) => setDetailReason(e.target.value)}
              disabled={isSubmitting}
              placeholder="Vui lòng bổ sung phạm vi công việc và mô tả yêu cầu kinh nghiệm cụ thể trước khi gửi lại tin tuyển dụng..."
              className="w-full resize-none text-xs leading-relaxed text-cview-dark outline-none"
            />
            <div className="mt-2 text-[11px] text-cview-dark/45">
              Bắt buộc nhập lý do · {trimmedDetail.length}/900 ký tự
            </div>
          </div>
        </div>

        {/* Nút bấm hành động */}
        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="rounded-full bg-amber-50 px-5 py-3 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Hủy quyết định
          </button>
          <button
            type="submit"
            disabled={!trimmedDetail || isDisabled}
            className="rounded-full bg-cview-accent px-5 py-3 text-xs font-bold text-white transition hover:bg-cview-accent/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSubmitting ? 'Đang gửi...' : 'Từ chối & gửi lý do'}
          </button>
        </div>
      </form>
    </div>
  )
}