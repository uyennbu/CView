import { useMemo, useState } from 'react'
import JobMatchCard from './JobMatchCard'

const WORKPLACE_FILTERS = [
  { key: 'ALL', label: 'Tất cả' },
  { key: 'ON_SITE', label: 'Tại văn phòng' },
  { key: 'HYBRID', label: 'Hybrid' },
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
        <h2 className="text-sm font-extrabold text-[#1A241E] sm:text-base">
          💼 Danh sách việc làm phù hợp nhất
        </h2>

        <span className="shrink-0 rounded-full bg-[#EEF4FF] px-2.5 py-1 text-[10px] font-semibold text-[#3478E5]">
          {safeJobs.length} công việc
        </span>
      </div>

      {/* Bộ lọc hình thức làm việc */}
      <div className="mb-3 flex gap-2 overflow-x-auto pb-1">
        {WORKPLACE_FILTERS.map((cat) => {
          const active = activeCategory === cat.key

          return (
            <button
              key={cat.key}
              type="button"
              onClick={() => setActiveCategory(cat.key)}
              aria-pressed={active}
              className={`shrink-0 rounded-full border px-3 py-1.5 text-[10px] font-semibold transition ${active
                  ? 'border-[#3478F6] bg-[#3478F6] text-white'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-[#3478F6]'
                }`}
            >
              {cat.label}
            </button>
          )
        })}
      </div>

      {/* Danh sách công việc */}
      <div className="space-y-3">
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
          <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500">
            {safeJobs.length === 0
              ? 'Hiện chưa có dữ liệu công việc phù hợp.'
              : 'Chưa có công việc trong danh mục này.'}
          </div>
        )}
      </div>
    </section>
  )
}
