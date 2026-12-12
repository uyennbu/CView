import { useEffect } from 'react'
import { getJobStatusLabel } from '../../utils/statusLabels'

function renderBulletList(content, fallbackItems) {
  if (Array.isArray(content) && content.length > 0) {
    const items = content
      .map((item) => (typeof item === 'string' ? item : item?.skill_name || item?.name))
      .filter(Boolean)
    return items.length > 0 ? items : fallbackItems
  }
  if (typeof content === 'string' && content.trim()) {
    return content
      .split('\n')
      .map((line) => line.replace(/^[-•*]\s*/, '').trim())
      .filter(Boolean)
  }
  return fallbackItems
}

export default function JobQuickViewModal({
  job,
  onClose,
  onApprove,
  onOpenReject,
  isUsingMockData = false,
  submittingId = null,
  errorMessage = '',
}) {
  const jobId = job ? job.id || job.job_id : null
  const isSubmitting = Boolean(job && submittingId === jobId)

  useEffect(() => {
    if (!job) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !isSubmitting) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [job, isSubmitting, onClose])

  if (!job) return null

  const title = job.position || job.title || 'Vị trí tuyển dụng'
  const company = job.company || job.company_name || 'Doanh nghiệp'
  const isVerified = job.verified === true || job.company_verified === true
  const hasVerificationStatus = typeof job.verified === 'boolean' || typeof job.company_verified === 'boolean'
  const descriptionItems = renderBulletList(job.job_description || job.description, [])
  const requirementItems = renderBulletList(job.requirements, [])
  const benefitItems = renderBulletList(job.benefits, [])
  const salary = job.salary
    || (job.is_salary_negotiable
      ? 'Thỏa thuận'
      : job.salary_min != null && job.salary_max != null
        ? `${(job.salary_min / 1000000).toLocaleString('vi-VN')}–${(job.salary_max / 1000000).toLocaleString('vi-VN')} triệu`
        : 'Chưa có dữ liệu')
  const workModes = { ON_SITE: 'Tại văn phòng', HYBRID: 'Linh hoạt', REMOTE: 'Từ xa' }
  const jobTypes = { FULL_TIME: 'Toàn thời gian', PART_TIME: 'Bán thời gian', INTERNSHIP: 'Thực tập', CONTRACT: 'Hợp đồng', FREELANCE: 'Tự do' }
  const domains = Array.isArray(job.domains)
    ? job.domains.map((domain) => domain.domain_name).filter(Boolean).join(', ')
    : job.category
  const address = job.location || job.address?.city || job.address?.province || job.address?.detail
  const createdAt = job.created_at ? new Date(job.created_at) : null
  const timeSent = job.timeSent || (createdAt && !Number.isNaN(createdAt.getTime())
    ? createdAt.toLocaleString('vi-VN')
    : 'Chưa có dữ liệu')

  const handleApprove = async () => {
    if (!onApprove || !jobId || isSubmitting) return
    const approved = await onApprove(jobId)
    if (approved) onClose()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="quick-view-jd-title"
        className="my-auto max-h-[calc(100vh-2rem)] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <h2 id="quick-view-jd-title" className="text-2xl font-extrabold tracking-tight text-cview-dark">
            {title}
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

        {/* Khối thông tin công ty & trạng thái duyệt */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4 text-xs">
          <div className="font-extrabold text-amber-900">
            {company} · {hasVerificationStatus
              ? isVerified ? '✓ MST đã xác thực' : 'MST chưa xác thực'
              : 'Chưa có dữ liệu xác thực'}
          </div>
          <div className="mt-1 text-cview-dark/80">
            Người đăng: {job.posterName || 'Chưa có dữ liệu'}
          </div>
          <div className="mt-1 text-[11px] text-cview-dark/55">
            Gửi lúc {timeSent} · {job.slaText || 'Chưa có dữ liệu SLA'}
          </div>
          <div className="mt-1.5 font-bold text-amber-800">
            Trạng thái tin: {getJobStatusLabel('PENDING')} · Chưa hiển thị với ứng viên
          </div>
        </div>

        {/* Khối lương, địa điểm & hình thức làm việc */}
        <div className="mt-3 rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-4 text-xs">
          <div className="font-extrabold text-cview-dark">
            {salary} · {address || 'Chưa có địa điểm'} ·{' '}
            {job.workMode || workModes[job.workplace_type] || 'Chưa có hình thức làm việc'}
          </div>
          <div className="mt-1 text-cview-dark/70">
            {domains || 'Chưa có lĩnh vực'} · {job.jobType || jobTypes[job.job_type] || 'Chưa có loại công việc'} ·{' '}
            {job.experience || (job.experience_years_min != null ? `Từ ${job.experience_years_min} năm kinh nghiệm` : 'Chưa có yêu cầu kinh nghiệm')}
          </div>
        </div>

        {/* Nội dung chi tiết JD */}
        <div className="mt-6 space-y-5 text-xs leading-relaxed text-cview-dark/85">
          <div>
            <h3 className="mb-2 text-sm font-extrabold text-cview-dark">Mô tả công việc</h3>
            {descriptionItems.length > 0 ? <ul className="list-disc space-y-1 pl-5">
              {descriptionItems.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul> : <p className="text-cview-dark/50">Chưa có mô tả công việc.</p>}
          </div>

          <div>
            <h3 className="mb-2 text-sm font-extrabold text-cview-dark">Yêu cầu ứng viên</h3>
            {requirementItems.length > 0 ? <ul className="list-disc space-y-1 pl-5">
              {requirementItems.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul> : <p className="text-cview-dark/50">Chưa có yêu cầu ứng viên.</p>}
          </div>

          <div>
            <h3 className="mb-2 text-sm font-extrabold text-cview-dark">Quyền lợi</h3>
            {benefitItems.length > 0 ? <ul className="list-disc space-y-1 pl-5">
              {benefitItems.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul> : <p className="text-cview-dark/50">Chưa có thông tin quyền lợi.</p>}
          </div>
        </div>

        {/* Lưu ý kiểm duyệt */}
        <div className="mt-6 rounded-2xl border border-amber-200/70 bg-amber-50/60 p-4 text-xs">
          <div className="font-extrabold text-cview-dark">Kiểm tra trước khi quyết định</div>
          <p className="mt-1 text-[11px] leading-relaxed text-cview-dark/65">
            Nội dung JD, mức lương, thông tin liên hệ và tính phù hợp của lĩnh vực. Trạng thái MST là thông tin tham khảo độc lập.
          </p>
        </div>

        {errorMessage && (
          <div role="alert" className="mt-4 rounded-xl bg-cview-accent/10 p-3 text-xs font-semibold text-cview-accent">
            {errorMessage}
          </div>
        )}

        {/* Cụm nút hành động */}
        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            disabled={isUsingMockData || isSubmitting || !onApprove}
            onClick={handleApprove}
            className="rounded-full bg-cview-primary px-5 py-3 text-xs font-bold text-white transition hover:bg-cview-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSubmitting ? 'Đang xử lý...' : '✓ Duyệt tin'}
          </button>
          <button
            type="button"
            disabled={isUsingMockData || isSubmitting || !onOpenReject}
            onClick={() => {
              onClose()
              onOpenReject(job)
            }}
            className="rounded-full bg-cview-accent/10 px-5 py-3 text-xs font-bold text-cview-accent transition hover:bg-cview-accent/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            ✕ Từ chối + nhập lý do
          </button>
        </div>
      </div>
    </div>
  )
}