import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAppliedJobs } from '../../hooks/useAppliedJobs'
import { useSavedJobs } from '../../hooks/useSavedJobs'
import ApplyJobModal from '../jobs/ApplyJobModal'
import JobDetailModal from '../jobs/JobDetailModal'
import JobMatchCard from './JobMatchCard'

const WORKPLACE_FILTERS = [
  { key: 'ALL', label: 'Tất cả' },
  { key: 'ON_SITE', label: 'Tại văn phòng' },
  { key: 'HYBRID', label: 'Linh hoạt' },
  { key: 'REMOTE', label: 'Từ xa' },
]

const MIN_SCORE_FILTERS = [
  { value: 0, label: 'Không có' },
  { value: 30, label: '30' },
  { value: 60, label: '60' },
  { value: 80, label: '80' },
  { value: 90, label: '90' },
]

export default function MatchingJobs({ analysisId, matchedResults = [] }) {
  const navigate = useNavigate()
  const [activeCategory, setActiveCategory] = useState('ALL')
  const [minScore, setMinScore] = useState(0)
  const { isSaved, isSaving, toggleSave, saveError } = useSavedJobs()
  const { isCandidate, isApplied, markApplied } = useAppliedJobs()
  const [applyTargetJob, setApplyTargetJob] = useState(null)
  const [detailJobId, setDetailJobId] = useState(null)

  const handleOpenApply = (job, targetJobId) => {
    if (!isCandidate) {
      navigate('/login')
      return
    }
    setApplyTargetJob({
      id: targetJobId,
      title: job.title,
      company: job.company,
    })
  }

  // Đảm bảo dữ liệu đầu vào luôn là một mảng hợp lệ.
  const safeJobs = useMemo(
    () => (Array.isArray(matchedResults) ? matchedResults.filter(Boolean) : []),
    [matchedResults]
  )

  // Lọc công việc theo hình thức làm việc (workplace_type) và điểm tối thiểu.
  const filteredJobs = useMemo(() => {
    return safeJobs.filter((job) => {
      if (activeCategory !== 'ALL' && job.category !== activeCategory) {
        return false
      }
      if (minScore > 0 && Number(job.match ?? 0) < minScore) {
        return false
      }
      return true
    })
  }, [safeJobs, activeCategory, minScore])

  return (
    <section className="w-full min-w-0">
      {/* Tiêu đề danh sách */}
      <div className="mb-3 flex items-center justify-between gap-3 px-1">
        <h2 className="text-base font-extrabold text-[#1E5631] sm:text-lg">
          Danh sách việc làm phù hợp nhất
        </h2>

        <span className="shrink-0 rounded-full border border-[#1E5631]/20 bg-[#E6FADD] px-3 py-1 text-xs font-semibold text-[#1E5631]">
          {filteredJobs.length === safeJobs.length
            ? `${safeJobs.length} công việc`
            : `${filteredJobs.length} / ${safeJobs.length} công việc`}
        </span>
      </div>

      {/* Bộ lọc hình thức làm việc & điểm tối thiểu */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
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

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs font-semibold text-[#46513E]">
            Điểm tối thiểu:
          </span>
          {MIN_SCORE_FILTERS.map((opt) => {
            const active = minScore === opt.value
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => setMinScore(opt.value)}
                aria-pressed={active}
                className={`shrink-0 rounded-full border px-3 py-1 text-xs font-semibold transition ${active
                    ? 'border-[#1E5631] bg-[#1E5631] text-white'
                    : 'border-[#1E5631]/20 bg-white text-[#46513E] hover:border-[#1E5631]/40 hover:bg-[#F2FAEF] hover:text-[#1E5631]'
                  }`}
              >
                {opt.label}
              </button>
            )
          })}
        </div>
      </div>

      {/* Danh sách công việc */}
      {saveError && (
        <div
          role="alert"
          className="mb-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-medium text-red-700"
        >
          {saveError}
        </div>
      )}

      <div className="space-y-4">
        {filteredJobs.length > 0 ? (
          filteredJobs.map((job, index) => {
            const jobKey =
              job.id ??
              job.jobId ??
              `${job.company ?? 'company'}-${job.title ?? 'job'}-${index}`
            const targetJobId = job.jobId || job.id

            return (
              <JobMatchCard
                key={jobKey}
                analysisId={analysisId}
                isSaved={isSaved(targetJobId)}
                isSaving={isSaving(targetJobId)}
                onToggleSave={() => toggleSave(targetJobId)}
                isApplied={isApplied(targetJobId)}
                onApply={() => handleOpenApply(job, targetJobId)}
                onViewDetail={(id) => setDetailJobId(id)}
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
      {applyTargetJob && (
        <ApplyJobModal
          job={applyTargetJob}
          onClose={() => setApplyTargetJob(null)}
          onSuccess={(jobId) => markApplied(jobId)}
        />
      )}
      <JobDetailModal
        jobId={detailJobId}
        onClose={() => setDetailJobId(null)}
      />
    </section>
  )
}
