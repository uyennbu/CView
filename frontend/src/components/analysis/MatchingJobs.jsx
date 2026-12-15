import { useMemo, useState } from 'react'
import JobMatchCard from './JobMatchCard'
import { JobDetailMatchModal } from './JobMatchModals'

const categories = [
  'Tất cả',
  'Technology',
  'Research',
  'Business',
]

export default function MatchingJobs({ matchedResults = [], onViewDetails }) {
  const [activeCategory, setActiveCategory] = useState('Tất cả')
  const [selectedJobDetail, setSelectedJobDetail] = useState(null)

  // Đảm bảo dữ liệu đầu vào luôn là một mảng hợp lệ.
  const safeJobs = useMemo(
    () => (Array.isArray(matchedResults) ? matchedResults.filter(Boolean) : []),
    [matchedResults]
  )

  // Lọc công việc theo danh mục.
  const filteredJobs = useMemo(() => {
    if (activeCategory === 'Tất cả') {
      return safeJobs
    }

    return safeJobs.filter(
      (job) => job.category === activeCategory
    )
  }, [safeJobs, activeCategory])

  // Xử lý khi người dùng xem chi tiết công việc.
  const handleViewDetails = (job) => {
    if (typeof onViewDetails === 'function') {
      onViewDetails(job)
      return
    }

    setSelectedJobDetail(job)
  }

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

      {/* Bộ lọc danh mục */}
      <div className="mb-3 flex gap-2 overflow-x-auto pb-1">
        {categories.map((category) => {
          const active = activeCategory === category

          return (
            <button
              key={category}
              type="button"
              onClick={() => setActiveCategory(category)}
              aria-pressed={active}
              className={`shrink-0 rounded-full border px-3 py-1.5 text-[10px] font-semibold transition ${active
                  ? 'border-[#3478F6] bg-[#3478F6] text-white'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-[#3478F6]'
                }`}
            >
              {category}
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
                job={{
                  ...job,
                  rank: index + 1,
                }}
                onViewDetails={handleViewDetails}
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

      {/* Modal chi tiết công việc */}
      {!onViewDetails && (
        <JobDetailMatchModal
          job={selectedJobDetail}
          onClose={() => setSelectedJobDetail(null)}
        />
      )}
    </section>
  )
}
