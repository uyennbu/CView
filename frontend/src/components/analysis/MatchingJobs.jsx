
import { useMemo, useState } from 'react'
import JobMatchCard from './JobMatchCard'
import { JobDetailMatchModal } from './JobMatchModals'

const sampleJobs = [
  {
    id: 1,
    logo: 'X',
    title: 'Fullstack Developer (NodeJS/PHP/Go) – E-Commerce',
    company: 'XIPAT FLEXIBLE SOLUTIONS COMPANY LIMITED',
    location: 'Hà Nội',
    salary: 'Thỏa thuận',
    experience: '5 năm',
    education: 'Đại học trở lên',
    match: 100,
    category: 'Technology',
    tags: ['python', 'sql', 'react', 'php', 'api'],
    skillEvidence: [
      { label: 'python', status: 'match' },
      { label: 'sql', status: 'match' },
      { label: 'react', status: 'partial' },
      { label: 'php', status: 'partial' },
      { label: 'api', status: 'missing' },
    ],
  },
  {
    id: 2,
    logo: 'M',
    title: 'Marketing Executive (Campaign Planning, Data)',
    company: 'CÔNG TY TNHH MARKETING VIỆT NAM',
    location: 'Hà Nội',
    salary: 'Thỏa thuận',
    experience: '2 năm',
    education: 'Đại học trở lên',
    match: 99.1,
    category: 'Business',
    tags: ['marketing', 'campaign', 'data', 'excel'],
    skillEvidence: [
      { label: 'marketing', status: 'match' },
      { label: 'campaign', status: 'match' },
      { label: 'data', status: 'match' },
      { label: 'excel', status: 'partial' },
    ],
  },
  {
    id: 3,
    logo: 'A',
    title: 'Data Analyst',
    company: 'ANALYTICS SOLUTIONS',
    location: 'Hà Nội',
    salary: '15–20 triệu/tháng',
    experience: '1–3 năm',
    education: 'Đại học',
    match: 96,
    category: 'Business',
    tags: ['sql', 'power bi', 'excel'],
    skillEvidence: [
      { label: 'sql', status: 'match' },
      { label: 'power bi', status: 'match' },
      { label: 'excel', status: 'partial' },
    ],
  },
]

const categories = [
  'Tất cả',
  'Technology',
  'Research',
  'Business',
]

export default function MatchingJobs({
  jobs = sampleJobs,
  onViewDetails,
}) {
  const [activeCategory, setActiveCategory] = useState('Tất cả')
  const [selectedJobDetail, setSelectedJobDetail] = useState(null)

  const filteredJobs = useMemo(
    () =>
      activeCategory === 'Tất cả'
        ? jobs
        : jobs.filter((job) => job.category === activeCategory),
    [jobs, activeCategory]
  )

  const handleViewDetails = (job) => {
    if (onViewDetails) {
      onViewDetails(job)
    } else {
      setSelectedJobDetail(job)
    }
  }

  return (
    <section className="w-full min-w-0">
      {/* Tiêu đề danh sách */}
      <div className="mb-3 flex items-center justify-between gap-3 px-1">
        <h2 className="text-sm font-extrabold text-[#1A241E] sm:text-base">
          💼 Danh Sách Việc Làm Phù Hợp Nhất (Ranked Jobs)
        </h2>

        <span className="shrink-0 rounded-full bg-[#EEF4FF] px-2.5 py-1 text-[10px] font-semibold text-[#3478E5]">
          {jobs.length === sampleJobs.length ? '13' : jobs.length} công việc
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
              className={`shrink-0 rounded-full border px-3 py-1.5 text-[10px] font-semibold transition ${
                active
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
          filteredJobs.map((job, index) => (
            <JobMatchCard
              key={job.id}
              job={{
                ...job,
                rank: index + 1,
              }}
              onViewDetails={handleViewDetails}
            />
          ))
        ) : (
          <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500">
            Chưa có công việc trong danh mục này.
          </div>
        )}
      </div>

      <p className="mt-3 text-[10px] text-slate-400">
        * Dữ liệu công việc hiển thị hiện là dữ liệu minh họa phục vụ kiểm thử giao diện.
      </p>

      <JobDetailMatchModal
        job={selectedJobDetail}
        onClose={() => setSelectedJobDetail(null)}
      />
    </section>
  )
}
