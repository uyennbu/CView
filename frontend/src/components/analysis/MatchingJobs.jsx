import { useMemo, useState } from 'react'
import { getJobDetail } from '../../services/resumeService'
import JobMatchCard from './JobMatchCard'
import { JobDetailMatchModal } from './JobMatchModals'

function formatSalary(job) {
  if (job.is_salary_negotiable || (!job.salary_min && !job.salary_max)) {
    return 'Thoả thuận'
  }
  const toTrieu = (val) => Math.round(Number(val) / 1_000_000)
  if (job.salary_min && job.salary_max) {
    return `${toTrieu(job.salary_min)}–${toTrieu(job.salary_max)} triệu/tháng`
  }
  if (job.salary_min) return `Từ ${toTrieu(job.salary_min)} triệu/tháng`
  return `Đến ${toTrieu(job.salary_max)} triệu/tháng`
}

function getInitials(companyName = '') {
  const words = companyName.trim().split(/\s+/).filter(Boolean)
  if (words.length >= 2) return (words[0][0] + words[1][0]).toUpperCase()
  return (companyName.trim().slice(0, 2) || 'CV').toUpperCase()
}

export default function MatchingJobs({ analysisId, matchedResults = [] }) {
  const [activeCategory, setActiveCategory] = useState('Tất cả')
  const [selectedJobDetail, setSelectedJobDetail] = useState(null)

  const jobs = useMemo(
    () =>
      matchedResults.map((item) => ({
        id: item.job_post_id,
        logo: getInitials(item.company_name),
        title: item.job_title,
        position: item.position,
        company: item.company_name,
        location: item.city || item.workplace_type || 'Toàn quốc',
        salary: formatSalary(item),
        match: Math.round(Number(item.overall_score || 0)),
        skillScore: Number(item.skill_score || 0),
        experienceScore: Number(item.experience_score || 0),
        educationScore: Number(item.education_score || 0),
        missingSkills: Array.isArray(item.missing_skills) ? item.missing_skills : [],
        aiFeedback: item.ai_feedback || '',
        category: item.workplace_type || 'ON_SITE',
        tags: [
          item.position,
          ...(Array.isArray(item.missing_skills) ? item.missing_skills.slice(0, 3) : []),
        ].filter(Boolean),
      })),
    [matchedResults],
  )

  const categories = useMemo(() => {
    const unique = Array.from(new Set(jobs.map((j) => j.category).filter(Boolean)))
    return ['Tất cả', ...unique]
  }, [jobs])

  const handleViewDetails = async (job) => {
    setSelectedJobDetail({ ...job, loadingDetail: true })
    try {
      const detail = await getJobDetail(job.id)
      setSelectedJobDetail({
        ...job,
        loadingDetail: false,
        description: detail.job_description,
        requirements: detail.requirements,
        benefits: detail.benefits,
        experience: `${detail.experience_years_min ?? 0} năm`,
        deadline: detail.deadline ? new Date(detail.deadline).toLocaleDateString('vi-VN') : '',
        tags: Array.isArray(detail.skills) && detail.skills.length > 0
          ? detail.skills.map((s) => s.skill_name)
          : job.tags,
      })
    } catch {
      setSelectedJobDetail({ ...job, loadingDetail: false })
    }
  }

  const filteredJobs = useMemo(() => {
    if (activeCategory === 'Tất cả') return jobs
    return jobs.filter((job) => job.category === activeCategory)
  }, [jobs, activeCategory])

  return (
    <section
      className="
        mt-5 w-full min-w-0 overflow-hidden
        rounded-2xl border border-[#E5EDE2]
        bg-white/95 p-3 shadow-sm
        sm:mt-8 sm:p-5
        lg:p-6
      "
    >
      <div
        className="
          flex min-w-0 flex-col gap-2
          sm:flex-row sm:items-end sm:justify-between
          sm:gap-4
        "
      >
        <div className="min-w-0">
          <h2
            className="
              break-words text-lg font-extrabold
              leading-snug text-cview-dark
              sm:text-xl lg:text-2xl
            "
          >
            Công việc{' '}
            <span className="text-cview-green">phù hợp với bạn</span>
          </h2>

          <p
            className="
              mt-1 max-w-2xl text-xs
              leading-relaxed text-gray-500
              sm:text-sm
            "
          >
            Dựa trên kỹ năng, kinh nghiệm và mức độ phù hợp trong CV của bạn.
          </p>
        </div>

        <span
          className="
            inline-flex w-fit shrink-0
            items-center rounded-full
            bg-cview-mint px-3 py-1.5
            text-[11px] font-semibold
            text-cview-primary
            sm:text-xs
          "
        >
          {filteredJobs.length} công việc được đề xuất
        </span>
      </div>

      <div
        className="
          mt-4 flex w-full min-w-0
          gap-2 overflow-x-auto overscroll-x-contain
          pb-2
        "
        aria-label="Lọc công việc theo hình thức"
      >
        {categories.map((category) => {
          const isActive = activeCategory === category
          return (
            <button
              key={category}
              type="button"
              onClick={() => setActiveCategory(category)}
              aria-pressed={isActive}
              className={`
                min-h-9 shrink-0 whitespace-nowrap
                rounded-full border px-3 py-2
                text-[11px] font-semibold
                transition-colors duration-200
                sm:px-4 sm:text-xs
                focus-visible:outline-none
                focus-visible:ring-2
                focus-visible:ring-cview-green
                focus-visible:ring-offset-2
                ${
                  isActive
                    ? 'border-cview-green bg-cview-green text-white'
                    : 'border-[#DCE8D8] bg-white text-gray-600 hover:border-cview-green hover:text-cview-primary'
                }
              `}
            >
              {category}
            </button>
          )
        })}
      </div>

      <div className="mt-3 flex min-w-0 flex-col gap-3 sm:mt-4 sm:gap-4">
        {filteredJobs.length > 0 ? (
          filteredJobs.map((job, idx) => (
            <div key={job.id} className="w-full min-w-0">
              <JobMatchCard
                job={job}
                index={idx}
                analysisId={analysisId}
                onViewDetails={handleViewDetails}
              />
            </div>
          ))
        ) : (
          <div className="rounded-xl bg-gray-50 px-4 py-8 text-center sm:py-10">
            <p className="text-xs font-semibold leading-relaxed text-gray-600 sm:text-sm">
              Hiện chưa có công việc phù hợp nào trong hệ thống.
            </p>
          </div>
        )}
      </div>

      <JobDetailMatchModal
        job={selectedJobDetail}
        onClose={() => setSelectedJobDetail(null)}
      />
    </section>
  )
}
