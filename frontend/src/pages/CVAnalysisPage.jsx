import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import CVUpload from '../components/CVUpload'
import CVAnalysisFilters from '../components/CVAnalysisFilters'
import { DEFAULT_CV_FILTERS } from '../constants/cvFilters'
import CVLoadingOverlay from '../components/CVLoadingOverlay'
import CVAnalysisOverview from '../components/analysis/CVAnalysisOverview'
import { useAuth } from '../context/AuthContext'
import { analyzeResume, listMyResumes, openMyResumeFile, uploadResume } from '../services/resumeService'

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
  const [searchParams, setSearchParams] = useSearchParams()
  const isCandidate = isAuthenticated && user?.roles?.includes('CANDIDATE')

  const [filters, setFilters] = useState(() => ({ ...DEFAULT_CV_FILTERS }))
  const [isLoading, setIsLoading] = useState(false)
  const [loadingMode, setLoadingMode] = useState('upload')
  const [loadingFileName, setLoadingFileName] = useState('')
  const [error, setError] = useState('')
  const [analysisResult, setAnalysisResult] = useState(null)
  const [uploadMeta, setUploadMeta] = useState(null)
  const [cvSourceMode, setCvSourceMode] = useState(() =>
    searchParams.get('resumeId') ? 'existing' : 'upload'
  )
  const [savedResumes, setSavedResumes] = useState([])
  const [loadingSavedResumes, setLoadingSavedResumes] = useState(false)
  const [selectedResumeId, setSelectedResumeId] = useState(() => searchParams.get('resumeId') || '')
  const autoTriggeredRef = useRef(false)

  // Khóa cuộn nền trong lúc overlay loading đang hiển thị
  useEffect(() => {
    if (!isLoading) return undefined
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = prevOverflow
    }
  }, [isLoading])

  useEffect(() => {
    if (!isCandidate) {
      const timer = setTimeout(() => setSavedResumes([]), 0)
      return () => clearTimeout(timer)
    }
    let active = true
    const timer = setTimeout(() => {
      if (!active) return
      setLoadingSavedResumes(true)
      listMyResumes({ page: 1, limit: 50 })
        .then((res) => {
          if (!active) return
          const items = Array.isArray(res?.items) ? res.items : Array.isArray(res) ? res : []
          setSavedResumes(items)
          const paramResumeId = searchParams.get('resumeId')
          if (paramResumeId && items.some((r) => r.resume_id === paramResumeId)) {
            setSelectedResumeId(paramResumeId)
            setCvSourceMode('existing')
          } else if (items.length > 0 && !selectedResumeId) {
            setSelectedResumeId(items[0].resume_id)
          }
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingSavedResumes(false)
        })
    }, 0)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [isCandidate]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleAnalyzeExisting = useCallback(
    async (resumeIdToAnalyze, resumeObj = null) => {
      if (!resumeIdToAnalyze || isLoading) return
      if (!isAuthenticated) {
        navigate('/login', { state: { from: '/cv-analysis' } })
        return
      }
      if (!user?.roles?.includes('CANDIDATE')) {
        setError('Chỉ tài khoản Ứng viên mới có thể sử dụng tính năng phân tích CV.')
        return
      }

      const matchedCv = resumeObj || savedResumes.find((r) => r.resume_id === resumeIdToAnalyze) || null
      setError('')
      setLoadingFileName(matchedCv?.file_name || matchedCv?.title || 'CV đã tải lên')
      setLoadingMode('analyze')
      setIsLoading(true)

      try {
        if (matchedCv) {
          setUploadMeta({ resume: matchedCv })
        }
        const targets = buildAnalyzeTargets(filters)
        const analyzeRes = await analyzeResume(resumeIdToAnalyze, targets)
        setAnalysisResult(analyzeRes)
      } catch (err) {
        if (!err?.isSessionExpired && !err?.isServerError) {
          setError(err.message || 'Không thể phân tích CV. Vui lòng thử lại.')
        }
      } finally {
        setIsLoading(false)
        setLoadingMode('upload')
        setLoadingFileName('')
      }
    },
    [filters, isAuthenticated, isLoading, navigate, savedResumes, user]
  )

  useEffect(() => {
    const paramResumeId = searchParams.get('resumeId')
    const shouldAuto = searchParams.get('autoAnalyze') === '1'
    if (!isCandidate || !paramResumeId || !shouldAuto || autoTriggeredRef.current) return undefined
    if (loadingSavedResumes) return undefined

    const matched = savedResumes.find((r) => r.resume_id === paramResumeId) || null
    const timer = setTimeout(() => {
      if (autoTriggeredRef.current) return
      autoTriggeredRef.current = true
      setSearchParams({ resumeId: paramResumeId }, { replace: true })
      handleAnalyzeExisting(paramResumeId, matched)
    }, 0)
    return () => clearTimeout(timer)
  }, [handleAnalyzeExisting, isCandidate, loadingSavedResumes, savedResumes, searchParams, setSearchParams])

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
      if (!err?.isSessionExpired && !err?.isServerError) {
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
                {isCandidate && (
                  <div className="mb-3 flex gap-1.5 rounded-2xl border border-[#DCE8D8] bg-white p-1.5 shadow-2xs">
                    <button
                      type="button"
                      onClick={() => setCvSourceMode('upload')}
                      className={`flex-1 rounded-xl px-3 py-2 text-xs font-bold transition ${
                        cvSourceMode === 'upload'
                          ? 'bg-[#1E5631] text-white shadow-xs'
                          : 'text-[#514844] hover:bg-[#F2FAEF]'
                      }`}
                    >
                      Tải lên CV mới
                    </button>
                    <button
                      type="button"
                      onClick={() => setCvSourceMode('existing')}
                      className={`flex-1 rounded-xl px-3 py-2 text-xs font-bold transition ${
                        cvSourceMode === 'existing'
                          ? 'bg-[#1E5631] text-white shadow-xs'
                          : 'text-[#514844] hover:bg-[#F2FAEF]'
                      }`}
                    >
                      Chọn CV đã tải lên ({savedResumes.length})
                    </button>
                  </div>
                )}

                {isCandidate && cvSourceMode === 'existing' ? (
                  <div className="rounded-3xl border border-[#DCE8D8] bg-white p-5 shadow-sm">
                    <h2 className="text-sm font-extrabold text-[#1A241E]">
                      Chọn CV đã tải lên trước đó
                    </h2>
                    <p className="mt-1 text-xs text-[#786D66]">
                      Chọn một CV đã lưu để phân tích lại theo bộ lọc hiện tại mà không cần tải lại file.
                    </p>

                    <div className="mt-4 max-h-72 space-y-2.5 overflow-y-auto pr-1">
                      {loadingSavedResumes ? (
                        <p className="py-6 text-center text-xs text-[#786D66]">
                          Đang tải danh sách CV...
                        </p>
                      ) : savedResumes.length === 0 ? (
                        <div className="rounded-2xl border border-dashed border-[#DCE8D8] bg-[#F8FCF9] p-5 text-center">
                          <p className="text-xs text-[#786D66]">
                            Bạn chưa có CV nào đã tải lên trước đó.
                          </p>
                          <button
                            type="button"
                            onClick={() => setCvSourceMode('upload')}
                            className="mt-3 rounded-full bg-[#1E5631] px-4 py-1.5 text-xs font-semibold text-white"
                          >
                            Tải lên CV ngay
                          </button>
                        </div>
                      ) : (
                        savedResumes.map((cv) => {
                          const isSelected = selectedResumeId === cv.resume_id
                          return (
                            <div
                              key={cv.resume_id}
                              onClick={() => setSelectedResumeId(cv.resume_id)}
                              className={`flex cursor-pointer items-center justify-between gap-2.5 rounded-2xl border p-3 transition ${
                                isSelected
                                  ? 'border-[#1E5631] bg-[#F2FAEF]'
                                  : 'border-[#EEE8E2] bg-[#FFFCF7] hover:border-[#1E5631]/40'
                              }`}
                            >
                              <div className="flex min-w-0 flex-1 items-center gap-2.5">
                                <input
                                  type="radio"
                                  name="selected_saved_cv"
                                  checked={isSelected}
                                  onChange={() => setSelectedResumeId(cv.resume_id)}
                                  className="h-4 w-4 shrink-0 accent-[#1E5631]"
                                />
                                <div className="min-w-0">
                                  <p className="truncate text-xs font-bold text-[#1A241E]">
                                    {cv.file_name || cv.title || 'CV đã tải lên.pdf'}
                                  </p>
                                  <p className="mt-0.5 text-[11px] text-[#786D66]">
                                    {cv.created_at
                                      ? new Date(cv.created_at).toLocaleDateString('vi-VN')
                                      : '—'}
                                    {cv.file_size_kb ? ` · ${cv.file_size_kb} KB` : ''}
                                  </p>
                                </div>
                              </div>
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation()
                                  openMyResumeFile(cv.resume_id).catch((err) =>
                                    setError(err?.message || 'Không thể mở file CV.')
                                  )
                                }}
                                className="shrink-0 rounded-full border border-[#1E5631]/25 bg-white px-2.5 py-1 text-[11px] font-semibold text-[#1E5631] hover:bg-[#E6FADD]"
                              >
                                Xem CV
                              </button>
                            </div>
                          )
                        })
                      )}
                    </div>

                    {savedResumes.length > 0 && (
                      <button
                        type="button"
                        disabled={isLoading || !selectedResumeId}
                        onClick={() => handleAnalyzeExisting(selectedResumeId)}
                        className="mt-4 w-full rounded-full bg-[#1E5631] px-5 py-3 text-xs font-bold text-white shadow-md transition hover:bg-[#174426] disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
                      >
                        {isLoading ? 'Đang phân tích...' : 'Phân tích CV đã chọn'}
                      </button>
                    )}
                  </div>
                ) : (
                  <CVUpload onAnalyze={handleAnalyze} isLoading={isLoading} />
                )}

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
              onReset={handleReset}
            />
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