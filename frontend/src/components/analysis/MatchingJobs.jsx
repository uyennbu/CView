import { useMemo, useState } from 'react'
import JobMatchCard from './JobMatchCard'

const WORKPLACE_FILTERS = [
  { key: 'ALL', label: 'Tất cả' },
  { key: 'ON_SITE', label: 'Tại văn phòng' },
  { key: 'HYBRID', label: 'Linh hoạt' },
  { key: 'REMOTE', label: 'Từ xa' },
]

export default function MatchingJobs({ analysisId, matchedResults = [] }) {
  const [activeCategory, setActiveCategory] = useState('ALL')

  // Đảm bảo dữ liệu đầu vào luôn là một mảng hợp lệ.
  const safeJobs = useMemo(
    () => (Array.isArray(matchedResults) ? matchedResults.filter(Boolean) : []),
    [matchedResults]
  )

  // Lọc công việc theo hình thức làm việc (workplace_type).
  const filteredJobs = useMemo(() => {
    if (activeCategory === 'ALL') {
      return safeJobs
    }

    return safeJobs.filter(
      (job) => job.category === activeCategory
    )
  }, [safeJobs, activeCategory])

  return (
    <section className="w-full min-w-0">
      {/* Tiêu đề danh sách */}
      <div className="mb-3 flex items-center justify-between gap-3 px-1">
        <h2 className="text-base font-extrabold text-[#1E5631] sm:text-lg">
          Danh sách việc làm phù hợp nhất
        </h2>

        <span className="shrink-0 rounded-full border border-[#1E5631]/20 bg-[#E6FADD] px-3 py-1 text-xs font-semibold text-[#1E5631]">
          {safeJobs.length} công việc
        </span>
      </div>

      {/* Bộ lọc hình thức làm việc */}
      <div className="mb-4 flex gap-2 overflow-x-auto pb-1">
        {WORKPLACE_FILTERS.map((cat) => {
          const active = activeCategory === cat.key

          return (
            <button
              key={cat.key}
              type="button"
              onClick={() => setActiveCategory(cat.key)}
              aria-pressed={active}
              className={`shrink-0 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${active
                  ? 'border-[#1E5631] bg-[#1E5631] text-white'
                  : 'border-[#1E5631]/20 bg-white text-[#46513E] hover:border-[#1E5631]/40 hover:bg-[#F2FAEF] hover:text-[#1E5631]'
                }`}
            >
              {cat.label}
            </button>
          )
        })}
      </div>

      {/* Danh sách công việc */}
      <div className="space-y-4">
        {filteredJobs.length > 0 ? (
          filteredJobs.map((job, index) => {
            const jobKey =
              job.id ??
              job.jobId ??
              `${job.company ?? 'company'}-${job.title ?? 'job'}-${index}`

            return (
              <JobMatchCard
                key={jobKey}
                analysisId={analysisId}
                job={{
                  ...job,
                  rank: index + 1,
                }}
              />
            )
          })
        ) : (
          <div className="rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-6 text-center text-sm text-[#46513E]">
            {safeJobs.length === 0
              ? 'Hiện chưa có dữ liệu công việc phù hợp.'
              : 'Chưa có công việc trong danh mục này.'}
          </div>
        )}
      </div>
    </section>
  )
}
