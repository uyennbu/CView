import { useEffect } from 'react'

export function JobDetailMatchModal({ job, onClose }) {
  useEffect(() => {
    if (!job) return undefined
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [job, onClose])

  if (!job) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="match-job-detail-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-[#DCE8D8] bg-white p-6 shadow-2xl sm:p-7"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-gray-100 pb-4">
          <div>
            <span className="inline-block rounded-full bg-[#E6FADD] px-3 py-1 text-[11px] font-bold text-[#1E5631]">
              Chi tiết công việc · Phù hợp {job.match}%
            </span>
            <h3
              id="match-job-detail-title"
              className="mt-2 text-xl font-extrabold text-[#1A241E]"
            >
              {job.title}
            </h3>
            <p className="mt-1 text-sm text-gray-500">
              {job.company} · {job.location}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng chi tiết công việc"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gray-100 text-lg font-bold text-gray-500 transition hover:bg-gray-200 hover:text-gray-800"
          >
            ×
          </button>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 rounded-xl bg-[#F7FBF5] p-4 text-xs sm:grid-cols-3">
          <div>
            <span className="block text-gray-400">Mức lương</span>
            <span className="mt-0.5 block font-bold text-[#1E5631]">{job.salary}</span>
          </div>
          <div>
            <span className="block text-gray-400">Kinh nghiệm</span>
            <span className="mt-0.5 block font-bold text-[#1A241E]">
              {job.experience || '1 - 2 năm'}
            </span>
          </div>
          <div>
            <span className="block text-gray-400">Hạn nộp hồ sơ</span>
            <span className="mt-0.5 block font-bold text-[#1A241E]">
              {job.deadline || '30/12/2026'}
            </span>
          </div>
        </div>

        <div className="mt-5 space-y-4 text-sm leading-relaxed text-gray-700">
          <div>
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Kỹ năng liên quan
            </h4>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {job.tags.map((tag) => (
                <span
                  key={tag}
                  className="rounded-md bg-[#F0F7ED] px-2.5 py-1 text-xs font-semibold text-[#52724D]"
                >
                  {tag}
                </span>
              ))}
            </div>
          </div>

          <div>
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Mô tả công việc
            </h4>
            <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-gray-600 sm:text-sm">
              {job.description ||
                'Tham gia xây dựng, triển khai và tối ưu các giải pháp kỹ thuật theo yêu cầu dự án cùng đội ngũ chuyên môn.'}
            </p>
          </div>

          <div>
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Yêu cầu ứng viên
            </h4>
            <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-gray-600 sm:text-sm">
              {job.requirements ||
                'Nắm vững kiến thức nền tảng chuyên ngành, có kinh nghiệm làm việc với các công nghệ liên quan và khả năng phối hợp nhóm tốt.'}
            </p>
          </div>

          <div>
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Quyền lợi
            </h4>
            <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-gray-600 sm:text-sm">
              {job.benefits ||
                'Thu nhập cạnh tranh, thưởng hiệu quả công việc, đầy đủ chế độ BHXH/BHYT và lộ trình phát triển rõ ràng.'}
            </p>
          </div>
        </div>

        <div className="mt-6 flex justify-end border-t border-gray-100 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-[#1E5631] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#2b7a46]"
          >
            Đóng
          </button>
        </div>
      </div>
    </div>
  )
}
