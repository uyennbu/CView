import { useState } from 'react'

const companyColors = [
  'bg-emerald-100 text-emerald-700',
  'bg-blue-100 text-blue-700',
  'bg-rose-100 text-rose-600',
  'bg-violet-100 text-violet-700',
  'bg-orange-100 text-orange-700',
]

function buildJobAnalysis(job) {
  if (job.analysis) return job.analysis

  return {
    scoreReason: `CV của bạn đạt mức độ phù hợp ${job.match}% với vị trí ${job.title} nhờ trùng khớp tốt về kỹ năng cốt lõi (${job.tags.join(', ')}) và định hướng kinh nghiệm.`,
    strengths: [
      `Đáp ứng các kỹ năng trọng tâm của JD như ${job.tags.slice(0, 2).join(', ')}.`,
      'Kinh nghiệm thực tế và nền tảng học vấn phù hợp với cấp bậc tuyển dụng.',
    ],
    weaknesses: [
      'Chưa thể hiện rõ số liệu định lượng (KPI/hiệu năng) trong các dự án đã làm.',
      'Thiếu một số từ khóa phụ hoặc chứng chỉ chuyên môn để đạt điểm tối đa.',
    ],
    advice: [
      `Bổ sung kết quả cụ thể bằng con số cho các đầu việc liên quan đến ${job.tags[0] || 'chuyên môn'}.`,
      'Nhấn mạnh vai trò cá nhân, công cụ đã sử dụng và thêm chứng chỉ liên quan nếu có.',
    ],
  }
}

export default function JobMatchCard({ job, onViewDetails }) {
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false)
  const color = companyColors[job.id % companyColors.length]
  const analysis = buildJobAnalysis(job)

  return (
    <article className="
      group w-full min-w-0 rounded-xl
      border border-[#E5EDE2] bg-white p-3
      transition-all duration-200
      hover:border-[#A8D99B] hover:shadow-md
      sm:p-4
    ">
      <div className="
        flex w-full min-w-0 flex-col gap-3
        sm:gap-4 lg:flex-row lg:items-center
      ">
        {/* Company Logo + Job Information */}
        <div className="
          flex min-w-0 flex-1 items-start gap-3
          sm:gap-4
        ">
          {/* Company Logo */}
          <div
            className={`
              flex h-11 w-11 shrink-0
              items-center justify-center
              rounded-xl text-sm font-extrabold
              sm:h-12 sm:w-12 sm:text-base
              ${color}
            `}
          >
            {job.logo}
          </div>

          {/* Job Information */}
          <div className="min-w-0 flex-1">
            <h3 className="
              break-words text-sm font-extrabold
              leading-snug text-cview-dark
              transition-colors
              group-hover:text-cview-primary
              sm:text-base
            ">
              {job.title}
            </h3>

            <p className="
              mt-1 break-words text-xs
              leading-relaxed text-gray-500
              sm:text-sm
            ">
              {job.company}
              <span className="mx-1 text-gray-300">·</span>
              {job.location}
            </p>

            {/* Skills Tags */}
            <div className="
              mt-2 flex min-w-0 flex-wrap
              gap-1.5
            ">
              {job.tags.map((tag) => (
                <span
                  key={tag}
                  className="
                    max-w-full break-words
                    rounded-md bg-[#F0F7ED]
                    px-2 py-1 text-[10px]
                    font-medium leading-relaxed
                    text-[#52724D]
                  "
                >
                  {tag}
                </span>
              ))}
            </div>

            {/* Salary */}
            <p className="
              mt-2 break-words text-xs
              font-semibold text-cview-primary
              sm:text-sm
            ">
              {job.salary}
            </p>
          </div>
        </div>

        {/* Match Score + Action */}
        <div className="
          flex w-full shrink-0
          items-center justify-between
          gap-3 border-t border-gray-100
          pt-3
          sm:pt-3
          lg:w-auto lg:min-w-[125px]
          lg:flex-col lg:items-end
          lg:justify-center lg:border-0
          lg:pt-0
        ">
          {/* Match Score */}
          <div className="min-w-0 text-left lg:text-right">
            <span className="
              block text-[10px]
              text-gray-500 sm:text-xs
            ">
              Mức độ phù hợp
            </span>

            <span className="
              text-base font-extrabold
              text-cview-primary sm:text-lg
            ">
              {job.match}%
            </span>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              onClick={() => setIsAnalysisOpen((prev) => !prev)}
              aria-expanded={isAnalysisOpen}
              className={`
                flex min-h-10 shrink-0 items-center
                justify-center gap-1.5 rounded-lg
                border px-3.5 py-2 text-xs font-bold
                transition-colors sm:px-4
                focus-visible:outline-none
                focus-visible:ring-2
                focus-visible:ring-cview-green
                focus-visible:ring-offset-2
                ${
                  isAnalysisOpen
                    ? 'border-[#1E5631] bg-[#1E5631]/10 text-[#1E5631]'
                    : 'border-[#1E5631]/30 bg-[#E6FADD] text-[#1E5631] hover:bg-[#d5f4c6]'
                }
              `}
            >
              <span>Phân tích chi tiết</span>
              <span aria-hidden="true" className="text-[10px]">
                {isAnalysisOpen ? '▲' : '▼'}
              </span>
            </button>

            <button
              type="button"
              onClick={() => onViewDetails?.(job)}
              className="
                flex min-h-10 shrink-0
                items-center justify-center
                rounded-lg bg-cview-primary
                px-4 py-2 text-xs font-bold
                text-white transition-colors
                hover:bg-cview-green
                focus-visible:outline-none
                focus-visible:ring-2
                focus-visible:ring-cview-green
                focus-visible:ring-offset-2
                sm:px-5
              "
            >
              Xem chi tiết công việc
            </button>
          </div>
        </div>
      </div>

      {/* Inline Toggle Panel: Giải thích điểm số chi tiết */}
      {isAnalysisOpen && (
        <div className="mt-4 space-y-3 border-t border-[#E5EDE2] pt-4">
          <div className="rounded-xl border border-[#DCE8D8] bg-[#F7FBF5] p-3.5">
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Lý do chấm điểm ({job.match}%)
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-gray-700 sm:text-sm">
              {analysis.scoreReason}
            </p>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-3.5">
              <h4 className="text-xs font-extrabold uppercase tracking-wide text-emerald-800">
                Điểm mạnh
              </h4>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-gray-700">
                {analysis.strengths.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="mt-0.5 font-bold text-emerald-600">✓</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-amber-100 bg-amber-50/60 p-3.5">
              <h4 className="text-xs font-extrabold uppercase tracking-wide text-amber-800">
                Điểm yếu
              </h4>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-gray-700">
                {analysis.weaknesses.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="mt-0.5 font-bold text-amber-600">!</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-blue-100 bg-blue-50/50 p-3.5">
              <h4 className="text-xs font-extrabold uppercase tracking-wide text-blue-800">
                Lời khuyên cải thiện CV
              </h4>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-gray-700">
                {analysis.advice.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="mt-0.5 font-bold text-blue-600">→</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </article>
  )
}
