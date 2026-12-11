import { useState } from 'react'
import { explainMatchedJob } from '../../services/resumeService'

const companyColors = [
  'bg-emerald-100 text-emerald-700',
  'bg-blue-100 text-blue-700',
  'bg-rose-100 text-rose-600',
  'bg-violet-100 text-violet-700',
  'bg-orange-100 text-orange-700',
]

export default function JobMatchCard({ job, index = 0, analysisId, onViewDetails }) {
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false)
  const [aiFeedback, setAiFeedback] = useState(job.aiFeedback || '')
  const [loadingExplain, setLoadingExplain] = useState(false)
  const color = companyColors[index % companyColors.length]

  const handleToggleAnalysis = async () => {
    const nextOpen = !isAnalysisOpen
    setIsAnalysisOpen(nextOpen)
    if (nextOpen && !aiFeedback && analysisId && job.id && !loadingExplain) {
      setLoadingExplain(true)
      try {
        const res = await explainMatchedJob(analysisId, job.id)
        setAiFeedback(res.ai_feedback || '')
      } catch {
        setAiFeedback('Không thể tải giải thích AI lúc này. Vui lòng thử lại sau.')
      } finally {
        setLoadingExplain(false)
      }
    }
  }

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
              onClick={handleToggleAnalysis}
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
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
            <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-3">
              <span className="text-[11px] font-semibold text-emerald-700">Kỹ năng</span>
              <p className="mt-0.5 text-base font-extrabold text-emerald-900">
                {Math.round(job.skillScore)}%
              </p>
            </div>
            <div className="rounded-xl border border-blue-100 bg-blue-50/50 p-3">
              <span className="text-[11px] font-semibold text-blue-700">Kinh nghiệm</span>
              <p className="mt-0.5 text-base font-extrabold text-blue-900">
                {Math.round(job.experienceScore)}%
              </p>
            </div>
            <div className="rounded-xl border border-violet-100 bg-violet-50/50 p-3">
              <span className="text-[11px] font-semibold text-violet-700">Học vấn</span>
              <p className="mt-0.5 text-base font-extrabold text-violet-900">
                {Math.round(job.educationScore)}%
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-[#DCE8D8] bg-[#F7FBF5] p-3.5">
            <h4 className="text-xs font-extrabold uppercase tracking-wide text-[#1E5631]">
              Đánh giá chi tiết từ AI ({job.match}%)
            </h4>
            <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-gray-700 sm:text-sm">
              {loadingExplain ? 'Đang tạo giải thích chi tiết từ AI...' : aiFeedback}
            </p>
          </div>

          {job.missingSkills.length > 0 && (
            <div className="rounded-xl border border-amber-100 bg-amber-50/60 p-3.5">
              <h4 className="text-xs font-extrabold uppercase tracking-wide text-amber-800">
                Kỹ năng còn thiếu so với JD
              </h4>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {job.missingSkills.map((skill) => (
                  <span
                    key={skill}
                    className="rounded-md bg-white px-2 py-1 text-xs font-semibold text-amber-800 ring-1 ring-amber-200"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </article>
  )
}
