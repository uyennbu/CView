import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAppliedJobs } from '../../hooks/useAppliedJobs'
import { useSavedJobs } from '../../hooks/useSavedJobs'
import { getJobDetail } from '../../services/resumeService'
import ApplyJobModal from './ApplyJobModal'

function splitLines(text) {
  if (typeof text === 'string') {
    return text
      .split('\n')
      .map((s) => s.trim().replace(/^[-*•]\s*/, ''))
      .filter(Boolean)
  }
  return Array.isArray(text) ? text : []
}

function mapJobDetail(item) {
  const salaryText = item.is_salary_negotiable
    ? 'Thỏa thuận'
    : item.salary_min && item.salary_max
      ? `${(item.salary_min / 1000000).toFixed(0)} - ${(item.salary_max / 1000000).toFixed(0)} triệu`
      : item.salary_min
        ? `Từ ${(item.salary_min / 1000000).toFixed(0)} triệu`
        : 'Thỏa thuận'

  return {
    id: item.job_id,
    title: item.title,
    company: item.company_name || 'Doanh nghiệp CView',
    city: item.address?.city || 'Toàn quốc',
    employmentType: item.job_type,
    workMode: item.workplace_type,
    salary: item.salary_min,
    salaryText,
    tags: (item.skills || []).map((s) => s.skill_name),
    description: item.job_description,
    requirements: splitLines(item.requirements),
    benefits: splitLines(item.benefits),
    deadline: item.deadline
      ? new Date(item.deadline).toLocaleDateString('vi-VN')
      : 'Không giới hạn',
  }
}

export default function JobDetailModal({ jobId, onClose }) {
  const navigate = useNavigate()
  const { isSaved, isSaving, toggleSave } = useSavedJobs()
  const { isCandidate, isApplied, markApplied } = useAppliedJobs()

  const [job, setJob] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [applyTargetJob, setApplyTargetJob] = useState(null)

  useEffect(() => {
    if (!jobId) return undefined
    let active = true
    const timer = setTimeout(() => {
      if (!active) return
      setLoading(true)
      setError('')
      setJob(null)
      getJobDetail(jobId)
        .then((data) => {
          if (!active) return
          if (data?.job_id) {
            setJob(mapJobDetail(data))
          } else {
            setError('Không tìm thấy thông tin công việc.')
          }
        })
        .catch((err) => {
          if (!active) return
          setError(err?.message || 'Không thể tải chi tiết công việc.')
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }, 0)

    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [jobId])

  if (!jobId) return null

  const handleOpenApply = () => {
    if (!job) return
    if (!isCandidate) {
      navigate('/login')
      return
    }
    setApplyTargetJob({
      id: job.id,
      title: job.title,
      company: job.company,
    })
  }

  return (
    <>
      <div
        className="fixed inset-0 z-[110] flex items-center justify-center overflow-y-auto bg-black/50 p-2 backdrop-blur-sm sm:p-4"
        onClick={onClose}
      >
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="shared-job-modal-title"
          onClick={(event) => event.stopPropagation()}
          className="relative my-auto max-h-[92dvh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-[#FEFFFA] p-4 shadow-2xl sm:rounded-3xl sm:p-6 md:p-8"
        >
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng chi tiết công việc"
            className="absolute right-4 top-4 flex h-9 w-9 items-center justify-center rounded-full bg-[#E6FADD] text-xl text-[#1E5631] transition hover:bg-[#D1EFC5] cursor-pointer sm:right-5 sm:top-5"
          >
            ×
          </button>

          {loading ? (
            <div className="py-16 text-center text-sm font-medium text-[#6E635C]">
              Đang tải chi tiết công việc...
            </div>
          ) : error ? (
            <div className="py-10 text-center">
              <div
                role="alert"
                className="mx-auto max-w-md rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700"
              >
                {error}
              </div>
              <button
                type="button"
                onClick={onClose}
                className="mt-5 rounded-full bg-[#1E5631] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#174426] cursor-pointer"
              >
                Đóng
              </button>
            </div>
          ) : job ? (
            <>
              <div className="pr-10">
                <span className="text-xs font-semibold text-[#43A047] sm:text-sm">
                  CHI TIẾT CÔNG VIỆC
                </span>
                <h2
                  id="shared-job-modal-title"
                  className="mt-2 break-words text-xl font-extrabold leading-tight text-[#1A241E] sm:text-2xl"
                >
                  {job.title}
                </h2>
                <p className="mt-1 break-words text-sm font-medium text-gray-600">
                  {job.company}
                </p>
              </div>

              <div className="mt-5 flex flex-wrap gap-2">
                <span className="rounded-full bg-[#E6FADD] px-3 py-1.5 text-xs font-bold text-[#1E5631]">
                  💰 {job.salaryText}
                </span>
                <span className="rounded-full bg-gray-100 px-3 py-1.5 text-xs font-medium text-gray-700">
                  📍 {job.city}
                </span>
                <span className="rounded-full bg-gray-100 px-3 py-1.5 text-xs font-medium text-gray-700">
                  💼 {job.employmentType}
                </span>
                <span className="rounded-full bg-gray-100 px-3 py-1.5 text-xs font-medium text-gray-700">
                  🏢 {job.workMode}
                </span>
              </div>

              <div className="mt-6 space-y-6 sm:mt-7">
                <div>
                  <h3 className="font-bold text-[#1E5631]">Mô tả công việc</h3>
                  <p className="mt-2 whitespace-pre-line break-words text-sm leading-relaxed text-gray-600">
                    {job.description || 'Thông tin đang được cập nhật.'}
                  </p>
                </div>

                <div>
                  <h3 className="font-bold text-[#1E5631]">Yêu cầu ứng viên</h3>
                  <ul className="mt-2 list-disc space-y-1.5 break-words pl-5 text-sm leading-relaxed text-gray-600">
                    {(job.requirements || []).map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                </div>

                {job.benefits && job.benefits.length > 0 && (
                  <div>
                    <h3 className="font-bold text-[#1E5631]">Quyền lợi</h3>
                    <ul className="mt-2 list-disc space-y-1.5 break-words pl-5 text-sm leading-relaxed text-gray-600">
                      {job.benefits.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {job.tags && job.tags.length > 0 && (
                  <div>
                    <h3 className="font-bold text-[#1E5631]">Kỹ năng yêu cầu</h3>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {job.tags.map((tag, idx) => (
                        <span
                          key={idx}
                          className="break-words rounded-full bg-[#F0F5EE] px-3 py-1 text-xs font-medium text-[#42634A]"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-between rounded-xl bg-[#F0F5EE] p-4">
                  <div>
                    <p className="text-xs text-gray-500">Hạn chót ứng tuyển</p>
                    <p className="mt-0.5 text-sm font-bold text-[#1E5631]">
                      {job.deadline}
                    </p>
                  </div>
                </div>
              </div>

              <div className="mt-7 flex flex-col gap-2.5 sm:mt-8 sm:flex-row">
                <button
                  type="button"
                  disabled={isApplied(job.id)}
                  onClick={handleOpenApply}
                  className={`w-full rounded-full py-3 font-bold transition ${
                    isApplied(job.id)
                      ? 'border border-emerald-200 bg-emerald-50 text-emerald-700 cursor-default'
                      : 'bg-[#1E5631] text-white hover:bg-[#174426] cursor-pointer'
                  }`}
                >
                  {isApplied(job.id) ? '✓ Đã ứng tuyển' : 'Ứng tuyển ngay'}
                </button>

                <button
                  type="button"
                  disabled={isSaving(job.id)}
                  onClick={() => toggleSave(job.id)}
                  aria-pressed={isSaved(job.id)}
                  className={`w-full rounded-full border py-3 font-bold transition cursor-pointer disabled:opacity-50 ${
                    isSaved(job.id)
                      ? 'border-[#1E5631] bg-[#E6FADD] text-[#1E5631]'
                      : 'border-[#1E5631]/30 bg-white text-[#1E5631] hover:bg-[#F2FAEF]'
                  }`}
                >
                  {isSaving(job.id)
                    ? 'Đang xử lý...'
                    : isSaved(job.id)
                      ? 'Đã lưu việc làm'
                      : 'Lưu việc làm'}
                </button>

                <button
                  type="button"
                  onClick={onClose}
                  className="w-full rounded-full bg-[#FF4B6E] py-3 font-bold text-white transition hover:bg-[#ed3d60] cursor-pointer"
                >
                  Đóng chi tiết
                </button>
              </div>
            </>
          ) : null}
        </div>
      </div>

      {applyTargetJob && (
        <ApplyJobModal
          job={applyTargetJob}
          onClose={() => setApplyTargetJob(null)}
          onSuccess={(appliedId) => markApplied(appliedId)}
        />
      )}
    </>
  )
}
