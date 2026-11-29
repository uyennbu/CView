import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  formatEmploymentLabel,
  formatWorkModeLabel,
} from './jobHelpers'

export function JobAlertsAndFooter() {
  const [alertEmail, setAlertEmail] = useState('')
  const [alertSubmitted, setAlertSubmitted] = useState(false)

  return (
    <>
      {/* JOB ALERTS BANNER (1848:1348) */}
      <section className="w-full bg-[#fff9ed]">
        <div className="mx-auto max-w-[1380px] px-6 py-8 md:px-10 lg:px-[100px]">
          <div className="flex flex-col items-start justify-between gap-5 rounded-[22px] bg-[#d7eee6] p-6 lg:flex-row lg:items-center lg:gap-8 lg:p-7">
            <div className="flex-1">
              <h2 className="font-serif text-[22px] font-bold leading-[1.35] text-[#332b2a] sm:text-[26px]">
                Nhận thông báo về công việc mới nhất?
              </h2>
              <p className="mt-1 text-[11.5px] font-normal text-[#245c4d]">
                Nhận cơ hội mới trong lĩnh vực Thiết kế &amp; Sáng tạo mỗi tuần.
              </p>
            </div>

            <div className="w-full lg:w-[450px]">
              <form
                onSubmit={(event) => {
                  event.preventDefault()
                  if (alertEmail.trim()) {
                    setAlertSubmitted(true)
                    setAlertEmail('')
                  }
                }}
                className="flex flex-col gap-2 sm:flex-row sm:items-center"
              >
                <input
                  type="email"
                  value={alertEmail}
                  onChange={(e) => {
                    setAlertEmail(e.target.value)
                    if (alertSubmitted) setAlertSubmitted(false)
                  }}
                  placeholder="Nhập địa chỉ email của bạn"
                  aria-label="Nhập địa chỉ email nhận thông báo việc làm"
                  className="min-w-0 flex-1 rounded-[24px] bg-white px-4 py-3 text-[11.5px] text-[#332b2a] placeholder-[#746d69] outline-none"
                />
                <button
                  type="submit"
                  className="shrink-0 rounded-[26px] bg-[#332b2a] px-5 py-3 text-[11.5px] font-medium text-white transition hover:bg-[#4a3f3d]"
                >
                  Nhận thông báo
                </button>
              </form>
              <p className="mt-2 text-[9.5px] text-[#245c4d]">
                {alertSubmitted
                  ? '✓ Đã đăng ký nhận thông báo việc làm mới nhất qua email!'
                  : 'Bạn có thể hủy đăng ký bất cứ lúc nào.'}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* COMPACT FOOTER (1848:1360) */}
      <footer className="w-full bg-[#59637c] text-white">
        <div className="mx-auto flex max-w-[1380px] flex-col items-center justify-between gap-3 px-6 py-6 sm:flex-row md:px-10 lg:px-[100px]">
          <Link to="/" className="text-[21px] font-bold leading-none text-white">
            CView.
          </Link>
          <p className="text-center text-[11.5px] font-normal text-white/95 sm:text-right">
            © 2026 CView &nbsp;·&nbsp; Quyền riêng tư &nbsp;·&nbsp; Điều khoản sử dụng
          </p>
        </div>
      </footer>
    </>
  )
}

export default function JobDetailModal({ selectedJob, onClose }) {
  useEffect(() => {
    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        onClose()
      }
    }

    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [onClose])

  if (!selectedJob) return null

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-black/50 p-3 backdrop-blur-xs sm:p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="job-modal-title"
        onClick={(event) => event.stopPropagation()}
        className="relative my-auto max-h-[90dvh] w-full max-w-2xl overflow-y-auto rounded-[22px] bg-[#fff9ed] p-5 shadow-2xl sm:p-6"
      >
        {/* Close Button */}
        <button
          type="button"
          onClick={onClose}
          aria-label="Đóng chi tiết công việc"
          className="absolute right-5 top-5 flex h-8 w-8 items-center justify-center rounded-full bg-white text-base text-[#332b2a] shadow-2xs transition hover:bg-[#332b2a] hover:text-white"
        >
          ×
        </button>

        {/* Modal Header */}
        <div className="pr-10">
          <span className="inline-block rounded-full bg-[#d7eee6] px-3 py-1 text-[10.5px] font-semibold uppercase tracking-wider text-[#245c4d]">
            Chi tiết công việc
          </span>

          <h2
            id="job-modal-title"
            className="mt-2 font-serif text-xl font-bold leading-tight text-[#332b2a] sm:text-2xl"
          >
            {selectedJob.title}
          </h2>

          <p className="mt-1 text-xs font-medium text-[#746d69]">
            {selectedJob.company}
          </p>
        </div>

        {/* Summary Badges */}
        <div className="mt-4 flex flex-wrap gap-2">
          <span className="rounded-full bg-[#332b2a] px-3 py-1 text-[11px] font-medium text-white">
            {selectedJob.salaryText}
          </span>
          <span className="rounded-full border border-[#e0dad3] bg-white px-3 py-1 text-[11px] font-medium text-[#332b2a]">
            📍 {selectedJob.city}
          </span>
          <span className="rounded-full border border-[#e0dad3] bg-white px-3 py-1 text-[11px] font-medium text-[#332b2a]">
            {formatEmploymentLabel(selectedJob.employmentType)}
          </span>
          <span className="rounded-full border border-[#e0dad3] bg-white px-3 py-1 text-[11px] font-medium text-[#332b2a]">
            {formatWorkModeLabel(selectedJob.workMode)}
          </span>
        </div>

        {/* Modal Body */}
        <div className="mt-5 space-y-4 rounded-[16px] bg-white p-4 sm:p-5">
          <div>
            <h3 className="text-xs font-semibold text-[#332b2a] sm:text-[13px]">
              Mô tả công việc
            </h3>
            <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-[#746d69]">
              {selectedJob.description || 'Thông tin đang được cập nhật.'}
            </p>
          </div>

          {selectedJob.requirements && selectedJob.requirements.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-[#332b2a] sm:text-[13px]">
                Yêu cầu ứng viên
              </h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[#746d69]">
                {selectedJob.requirements.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {selectedJob.benefits && selectedJob.benefits.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-[#332b2a] sm:text-[13px]">
                Quyền lợi
              </h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[#746d69]">
                {selectedJob.benefits.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {selectedJob.tags && selectedJob.tags.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-[#332b2a] sm:text-[13px]">
                Kỹ năng &amp; Từ khóa
              </h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {selectedJob.tags.map((tag, idx) => (
                  <span
                    key={idx}
                    className="rounded-full border border-[#e0dad3] bg-[#fff9ed] px-2.5 py-1 text-[10.5px] font-medium text-[#332b2a]"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="flex items-center justify-between rounded-[12px] bg-[#d7eee6] px-4 py-2.5">
            <div>
              <p className="text-[10.5px] text-[#245c4d]">Hạn chót ứng tuyển</p>
              <p className="text-xs font-semibold text-[#332b2a]">
                {selectedJob.deadline}
              </p>
            </div>
            <span className="text-[11px] font-medium text-[#245c4d]">
              {selectedJob.remainingText}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="mt-5 w-full rounded-full bg-[#332b2a] py-2.5 text-xs font-medium text-white transition hover:bg-[#4a3f3d]"
        >
          Đóng chi tiết
        </button>
      </div>
    </div>
  )
}
