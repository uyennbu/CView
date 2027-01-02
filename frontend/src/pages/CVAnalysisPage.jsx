import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import CVUpload from '../components/CVUpload'
import CVAnalysisFilters from '../components/CVAnalysisFilters'
import { DEFAULT_CV_FILTERS } from '../constants/cvFilters'
import CVLoadingOverlay from '../components/CVLoadingOverlay'
import CVAnalysisOverview from '../components/analysis/CVAnalysisOverview'
import { useAuth } from '../context/AuthContext'
import { analyzeResume, uploadResume } from '../services/resumeService'

const EXPERIENCE_YEARS_MAP = {
  NO_EXPERIENCE: 0,
  UNDER_1: 0.5,
  '1_TO_2': 1.5,
  '2_TO_5': 3.5,
  OVER_5: 6,
}

function buildAnalyzeTargets(filters) {
  const targets = { top_k: 20 }
  const domainId = Number(filters.industry)
  if (Number.isInteger(domainId) && domainId > 0) {
    targets.target_domain_id = domainId
  }
  if (filters.location) {
    targets.target_city = filters.location
  }
  if (filters.workplaceType) {
    targets.target_workplace_type = filters.workplaceType
  }
  if (filters.employmentType) {
    targets.target_job_type = filters.employmentType
  }
  if (filters.experienceLevel && filters.experienceLevel in EXPERIENCE_YEARS_MAP) {
    targets.target_experience_years = EXPERIENCE_YEARS_MAP[filters.experienceLevel]
  }
  if (filters.timeRange) {
    targets.time_range = filters.timeRange
  }
  return targets
}

export default function CVAnalysisPage() {
  const { isAuthenticated, user } = useAuth()
  const navigate = useNavigate()

  const [filters, setFilters] = useState(() => ({ ...DEFAULT_CV_FILTERS }))
  const [isLoading, setIsLoading] = useState(false)
  const [loadingMode, setLoadingMode] = useState('upload')
  const [loadingFileName, setLoadingFileName] = useState('')
  const [error, setError] = useState('')
  const [analysisResult, setAnalysisResult] = useState(null)
  const [uploadMeta, setUploadMeta] = useState(null)

  // Khóa cuộn nền trong lúc overlay loading đang hiển thị
  useEffect(() => {
    if (!isLoading) return undefined
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = prevOverflow
    }
  }, [isLoading])

  const handleResetFilters = () => {
    setFilters({ ...DEFAULT_CV_FILTERS })
  }

  const handleAnalyze = async (file) => {
    if (!file || isLoading) return
    if (!isAuthenticated) {
      navigate('/login', { state: { from: '/cv-analysis' } })
      return
    }
    if (!user?.roles?.includes('CANDIDATE')) {
      setError('Chỉ tài khoản Ứng viên mới có thể sử dụng tính năng phân tích CV.')
      return
    }

    setError('')
    setLoadingFileName(file.name || '')
    setLoadingMode('upload')
    setIsLoading(true)

    try {
      const uploadRes = await uploadResume(file)
      setUploadMeta(uploadRes)

      setLoadingMode('analyze')
      const targets = buildAnalyzeTargets(filters)
      const analyzeRes = await analyzeResume(uploadRes.resume.resume_id, targets)
      setAnalysisResult(analyzeRes)
    } catch (err) {
      if (!err?.isSessionExpired) {
        setError(err.message || 'Không thể phân tích CV. Vui lòng thử lại.')
      }
    } finally {
      setIsLoading(false)
      setLoadingMode('upload')
      setLoadingFileName('')
    }
  }

  const handleReset = () => {
    setAnalysisResult(null)
    setUploadMeta(null)
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <main className="relative w-full overflow-x-clip">
      <div
        className="
          mx-auto w-full max-w-[1140px]
          px-4 pb-6 pt-3
          sm:px-6 sm:pb-8 sm:pt-4
          lg:px-12 lg:pb-10 lg:pt-5
        "
      >
        {!analysisResult ? (
          <>
            <section
              className="
                mx-auto mb-5 w-full max-w-2xl
                text-center
                sm:mb-6
              "
            >
              <h1
                className="
                  break-words text-2xl font-extrabold
                  uppercase leading-tight tracking-tight
                  text-cview-dark
                  sm:text-3xl
                  md:text-4xl
                "
              >
                Phân tích CV
              </h1>

              <p
                className="
                  mx-auto mt-2 max-w-xl
                  text-xs leading-relaxed text-cview-dark
                  sm:mt-2.5 sm:text-sm
                  md:text-base
                "
              >
                Phân tích độ phù hợp của CV với các công việc đang có,
                gợi ý cách cải thiện CV, nâng cao cơ hội nghề nghiệp.
              </p>
            </section>

            <section className="mx-auto grid w-full max-w-[1200px] grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
              <div className="lg:col-span-5">
                <CVUpload onAnalyze={handleAnalyze} isLoading={isLoading} />

                {error && (
                  <p
                    role="alert"
                    className="mt-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-center text-xs font-medium text-red-600 sm:text-sm"
                  >
                    {error}
                  </p>
                )}
              </div>

              <div className="lg:col-span-7">
                <CVAnalysisFilters
                  value={filters}
                  onChange={setFilters}
                  onReset={handleResetFilters}
                  disabled={isLoading}
                />
              </div>
            </section>
          </>
        ) : (
          <section className="w-full min-w-0">
            <CVAnalysisOverview
              analysisResult={analysisResult}
              uploadMeta={uploadMeta}
            />

            <div className="mt-8 flex justify-center pb-4">
              <button
                type="button"
                onClick={handleReset}
                className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-red-600 px-6 py-3 text-sm font-bold text-white shadow-md transition hover:bg-red-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2 active:scale-[0.98]"
              >
                <svg
                  className="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
                  <path d="M3 3v5h5" />
                </svg>
                Phân tích CV khác
              </button>
            </div>
          </section>
        )}
      </div>

      <CVLoadingOverlay
        open={isLoading}
        mode={loadingMode}
        fileName={loadingFileName}
      />
    </main>
  )
}