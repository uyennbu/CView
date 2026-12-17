import { useEffect, useState } from 'react'

const STATUS_STEPS = {
  upload: [
    'Đang tải tệp CV lên hệ thống...',
    'Đang kiểm tra định dạng và dung lượng PDF...',
  ],
  analyze: [
    'Đang đọc và trích xuất nội dung từ CV...',
    'Đang nhận diện kỹ năng, kinh nghiệm và học vấn...',
    'Đang tính điểm ATS và đối chiếu việc làm phù hợp...',
    'Sắp hoàn tất, vui lòng chờ thêm một chút...',
  ],
}

function CVLoadingOverlayContent({ mode, fileName, progress }) {
  const steps = STATUS_STEPS[mode] || STATUS_STEPS.analyze
  const [stepIndex, setStepIndex] = useState(0)

  useEffect(() => {
    if (steps.length <= 1) return undefined

    const timer = setInterval(() => {
      setStepIndex((prev) => (prev + 1 < steps.length ? prev + 1 : prev))
    }, 2600)

    return () => clearInterval(timer)
  }, [steps.length])

  const title =
    mode === 'upload' ? 'Đang tải CV lên...' : 'Đang phân tích CV...'
  const hasProgress = typeof progress === 'number' && progress >= 0

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-busy="true"
      aria-live="polite"
      aria-label={title}
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-[#1A241E]/40 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-sm rounded-3xl border-2 border-[#B9E4A6] bg-[#FFFFF8] px-7 py-7 text-center shadow-[0_20px_50px_rgba(30,86,49,0.22)]">
        {/* Spinner */}
        <div className="relative mx-auto mb-4 flex h-16 w-16 items-center justify-center">
          <div className="h-16 w-16 animate-spin rounded-full border-4 border-[#E6FADD] border-t-[#43A948]" />
          <svg
            className="absolute h-7 w-7 animate-pulse text-[#1E5631]"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
            <line x1="8" y1="13" x2="16" y2="13" />
            <line x1="8" y1="17" x2="13" y2="17" />
          </svg>
        </div>

        {/* Title */}
        <h3 className="text-lg font-extrabold text-[#1E5631]">{title}</h3>

        {/* File name badge */}
        {fileName ? (
          <p
            title={fileName}
            className="mx-auto mt-2 max-w-full truncate rounded-full bg-[#E6FADD] px-3 py-1 text-xs font-semibold text-[#1E5631]"
          >
            {fileName}
          </p>
        ) : null}

        {/* Status text */}
        <p className="mt-3 min-h-[40px] text-sm font-medium leading-relaxed text-[#46513E]">
          {steps[stepIndex]}
        </p>

        {/* Progress bar */}
        <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-[#E8F5E2]">
          {hasProgress ? (
            <div
              className="h-full rounded-full bg-gradient-to-r from-[#43A948] to-[#1E5631] transition-all duration-300"
              style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
            />
          ) : (
            <div className="h-full w-2/3 animate-pulse rounded-full bg-gradient-to-r from-[#43A948] via-[#8AD66A] to-[#1E5631]" />
          )}
        </div>

        {/* Bouncing dots + note */}
        <div className="mt-3 flex items-center justify-center gap-1.5" aria-hidden="true">
          <span className="h-2 w-2 animate-bounce rounded-full bg-[#43A948] [animation-delay:0ms]" />
          <span className="h-2 w-2 animate-bounce rounded-full bg-[#43A948] [animation-delay:150ms]" />
          <span className="h-2 w-2 animate-bounce rounded-full bg-[#43A948] [animation-delay:300ms]" />
        </div>

        <p className="mt-2.5 text-[11px] text-[#6B7A63]">
          Vui lòng không đóng hoặc tải lại trang trong lúc xử lý.
        </p>
      </div>
    </div>
  )
}

export default function CVLoadingOverlay({
  open = false,
  mode = 'analyze',
  fileName = '',
  progress = null,
}) {
  if (!open) return null

  return (
    <CVLoadingOverlayContent
      key={mode}
      mode={mode}
      fileName={fileName}
      progress={progress}
    />
  )
}