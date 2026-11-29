import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { apiRequest } from '../services/api'
import JobFiltersSidebar from '../components/jobs/JobFiltersSidebar'
import JobCardList from '../components/jobs/JobCardList'
import JobDetailModal, {
  JobAlertsAndFooter,
} from '../components/jobs/JobDetailModal'
import {
  POPULAR_SEARCHES,
  buildAppliedChips,
  mapJobSearchItem,
  matchesExperienceFilter,
} from '../components/jobs/jobHelpers'

const initialFilters = {
  keyword: '',
  city: '',
  domain_id: '',
  employmentType: '',
  workMode: '',
  salary: '',
  experience: '',
}

const JOBS_PER_PAGE = 6

export default function JobsPage() {
  const [searchParams] = useSearchParams()

  const [filters, setFilters] = useState(() => ({
    ...initialFilters,
    keyword: searchParams.get('keyword') || '',
  }))
  const [sortBy, setSortBy] = useState('newest')
  const [currentPage, setCurrentPage] = useState(1)
  const [selectedJob, setSelectedJob] = useState(null)
  const [savedJobIds, setSavedJobIds] = useState([])

  // Real data state from Backend API
  const [jobs, setJobs] = useState([])
  const [totalJobs, setTotalJobs] = useState(0)
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState('')
  const [domains, setDomains] = useState([])

  // Tải danh mục lĩnh vực từ Backend API
  useEffect(() => {
    apiRequest('/jobs/catalogs/domains')
      .then((data) => {
        if (Array.isArray(data)) {
          setDomains(data)
        }
      })
      .catch((err) => console.warn('Không tải được danh mục domains:', err))
  }, [])

  // Tìm kiếm việc làm từ Backend API (/jobs/search)
  useEffect(() => {
    let isMounted = true

    const queryParams = new URLSearchParams()

    if (filters.keyword.trim()) {
      queryParams.append('keyword', filters.keyword.trim())
    }

    if (filters.city) queryParams.append('city', filters.city)
    if (filters.domain_id) queryParams.append('domain_id', filters.domain_id)

    if (filters.employmentType) {
      queryParams.append('job_type', filters.employmentType)
    }

    if (filters.workMode) {
      queryParams.append('workplace_type', filters.workMode)
    }

    if (filters.salary) {
      if (filters.salary === 'under10') {
        queryParams.append('salary_min', '0')
      } else if (filters.salary === '10to15') {
        queryParams.append('salary_min', '10000000')
      } else if (filters.salary === '15to20') {
        queryParams.append('salary_min', '15000000')
      } else if (filters.salary === 'over20') {
        queryParams.append('salary_min', '20000000')
      }
    }

    queryParams.append('page', String(currentPage))
    queryParams.append('limit', String(JOBS_PER_PAGE))

    apiRequest(`/jobs/search?${queryParams.toString()}`)
      .then((res) => {
        if (!isMounted) return

        setErrorMsg('')
        const rawItems = res.items || []

        const mapped = rawItems
          .filter((item) =>
            matchesExperienceFilter(item.experience_years_min, filters.experience)
          )
          .map((item, idx) => mapJobSearchItem(item, idx))

        setJobs(mapped)
        setTotalJobs(
          filters.experience ? mapped.length : (res.total ?? mapped.length)
        )
      })
      .catch((err) => {
        if (!isMounted) return
        console.error('Lỗi khi tải danh sách việc làm từ Backend:', err)
        setJobs([])
        setTotalJobs(0)
        setErrorMsg(
          err?.message || 'Không thể kết nối tới máy chủ để tải danh sách việc làm.'
        )
      })
      .finally(() => {
        if (isMounted) setLoading(false)
      })

    return () => {
      isMounted = false
    }
  }, [filters, currentPage])

  const updateFilter = (name, value) => {
    setLoading(true)
    setFilters((prev) => ({
      ...prev,
      [name]: value,
    }))
    setCurrentPage(1)
  }

  const toggleFilter = (name, value) => {
    updateFilter(name, String(filters[name]) === String(value) ? '' : value)
  }

  const toggleSaveJob = (jobId) => {
    setSavedJobIds((prev) =>
      prev.includes(jobId) ? prev.filter((id) => id !== jobId) : [...prev, jobId]
    )
  }

  const totalPages = Math.max(1, Math.ceil(totalJobs / JOBS_PER_PAGE))

  const goToPage = (page) => {
    if (page >= 1 && page <= totalPages) {
      setLoading(true)
      setCurrentPage(page)
      window.scrollTo({ top: 200, behavior: 'smooth' })
    }
  }

  const clearFilters = () => {
    setLoading(true)
    setFilters(initialFilters)
    setCurrentPage(1)
  }

  const appliedChips = buildAppliedChips(filters, domains, updateFilter)

  const displayedJobs = [...jobs].sort((a, b) => {
    if (sortBy === 'salary_desc') return (b.salary || 0) - (a.salary || 0)
    return 0
  })

  const startIndex = totalJobs === 0 ? 0 : (currentPage - 1) * JOBS_PER_PAGE + 1
  const endIndex = Math.min(totalJobs, (currentPage - 1) * JOBS_PER_PAGE + displayedJobs.length)

  return (
    <div className="min-h-screen w-full bg-[#fff9ed] text-[#332b2a]">
      {/* 1. SEARCH HERO (1848:950) */}
      <section className="w-full bg-[#fff9ed]">
        <div className="mx-auto flex max-w-[1380px] flex-col items-start gap-2.5 px-6 pb-8 pt-5 md:px-10 lg:px-[100px]">
          <h1 className="font-serif text-[clamp(1.85rem,3.2vw,2.6rem)] font-bold leading-[1.2] text-[#332b2a]">
            Trang tìm kiếm việc làm
          </h1>

          <p className="text-[13px] font-normal leading-[1.55] text-[#746d69] sm:text-[13.5px]">
            Một công việc phù hợp. Một khởi đầu đầy hứng khởi. Tìm cơ hội tiếp theo cùng CView.
          </p>

          {/* Search Bar by Keyword & Location */}
          <form
            onSubmit={(event) => {
              event.preventDefault()
              setCurrentPage(1)
            }}
            className="mt-1.5 flex w-full flex-col gap-2.5 rounded-[24px] bg-white p-2.5 shadow-[0_4px_18px_rgba(51,43,42,0.04)] sm:flex-row sm:items-center sm:gap-4 sm:rounded-[40px] sm:py-2.5 sm:pl-5 sm:pr-2.5"
          >
            {/* Keyword Input */}
            <div className="flex min-w-0 flex-1 items-center gap-2.5">
              <svg
                viewBox="0 0 20 20"
                fill="none"
                aria-hidden="true"
                className="h-4 w-4 shrink-0 text-[#332b2a]"
              >
                <circle cx="9" cy="9" r="5.8" stroke="currentColor" strokeWidth="1.6" />
                <path
                  d="m13.5 13.5 3.6 3.6"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                />
              </svg>

              <input
                type="text"
                value={filters.keyword}
                onChange={(e) => updateFilter('keyword', e.target.value)}
                placeholder="Nhập vị trí, kỹ năng hoặc tên công việc..."
                aria-label="Từ khóa tìm kiếm việc làm"
                className="min-w-0 flex-1 bg-transparent text-[13.5px] font-medium text-[#332b2a] placeholder-[#9b948e] outline-none"
              />
            </div>

            <div className="hidden h-5 w-px bg-[#eee9e3] sm:block" />

            {/* Location Dropdown */}
            <div className="relative flex items-center gap-2.5 sm:w-[240px] md:w-[270px]">
              <svg
                viewBox="0 0 20 20"
                fill="none"
                aria-hidden="true"
                className="h-4 w-4 shrink-0 text-[#332b2a]"
              >
                <path
                  d="M10 17.2s5.2-4.8 5.2-9A5.2 5.2 0 1 0 4.8 8.2c0 4.2 5.2 9 5.2 9Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                />
                <circle cx="10" cy="8.2" r="1.9" stroke="currentColor" strokeWidth="1.5" />
              </svg>

              <select
                value={filters.city}
                onChange={(e) => updateFilter('city', e.target.value)}
                aria-label="Chọn địa điểm làm việc"
                className="min-w-0 flex-1 appearance-none bg-transparent pr-5 text-[13px] font-normal text-[#332b2a] outline-none cursor-pointer"
              >
                <option value="">Tất cả địa điểm</option>
                <option value="TP. Hồ Chí Minh">TP. Hồ Chí Minh</option>
                <option value="Hà Nội">Hà Nội</option>
                <option value="Đà Nẵng">Đà Nẵng</option>
                <option value="Cần Thơ">Cần Thơ</option>
                <option value="Hải Phòng">Hải Phòng</option>
                <option value="Bình Dương">Bình Dương</option>
              </select>

              <svg
                viewBox="0 0 16 16"
                fill="none"
                aria-hidden="true"
                className="pointer-events-none absolute right-1 h-3.5 w-3.5 text-[#332b2a]"
              >
                <path
                  d="m4.5 6.5 3.5 3.5 3.5-3.5"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>

            <button
              type="submit"
              className="inline-flex shrink-0 items-center justify-center rounded-[26px] bg-[#332b2a] px-5 py-2.5 text-[12px] font-medium text-white transition hover:bg-[#4a3f3d]"
            >
              <span>Tìm việc &nbsp;→</span>
            </button>
          </form>

          {/* Popular Searches Row */}
          <div className="mt-0.5 flex flex-wrap items-center gap-2.5">
            <span className="text-[11px] font-medium text-[#746d69]">
              Tìm kiếm phổ biến:
            </span>

            {POPULAR_SEARCHES.map((item) => {
              const isActive =
                filters.keyword.trim().toLowerCase() === item.toLowerCase()

              return (
                <button
                  key={item}
                  type="button"
                  onClick={() =>
                    updateFilter('keyword', isActive ? '' : item)
                  }
                  className={`rounded-[18px] border px-3 py-1 text-[10.5px] transition ${
                    isActive
                      ? 'border-[#332b2a] bg-[#332b2a] text-white'
                      : 'border-[#e0dad3] bg-transparent text-[#746d69] hover:border-[#332b2a] hover:text-[#332b2a]'
                  }`}
                >
                  {item}
                </button>
              )
            })}
          </div>
        </div>
      </section>

      {/* 2. JOB SEARCH AND FILTERS (1848:981) */}
      <section className="w-full bg-[#edeaff]">
        <div className="mx-auto flex max-w-[1380px] flex-col items-start gap-6 px-6 py-8 md:px-10 lg:flex-row lg:px-[100px]">
          <JobFiltersSidebar
            filters={filters}
            domains={domains}
            updateFilter={updateFilter}
            toggleFilter={toggleFilter}
            clearFilters={clearFilters}
          />

          <JobCardList
            totalJobs={totalJobs}
            sortBy={sortBy}
            setSortBy={setSortBy}
            appliedChips={appliedChips}
            loading={loading}
            errorMsg={errorMsg}
            displayedJobs={displayedJobs}
            savedJobIds={savedJobIds}
            toggleSaveJob={toggleSaveJob}
            setSelectedJob={setSelectedJob}
            onRetry={() => updateFilter('keyword', filters.keyword)}
            clearFilters={clearFilters}
            startIndex={startIndex}
            endIndex={endIndex}
            currentPage={currentPage}
            totalPages={totalPages}
            goToPage={goToPage}
          />
        </div>
      </section>

      {/* 3. JOB ALERTS BANNER & FOOTER */}
      <JobAlertsAndFooter />

      {/* 4. JOB DETAIL MODAL */}
      <JobDetailModal
        selectedJob={selectedJob}
        onClose={() => setSelectedJob(null)}
      />
    </div>
  )
}
