import { useState } from 'react'
import DeleteAccountSection from './DeleteAccountSection'
import ConfirmDeleteModal from '../ConfirmDeleteModal'
import JobDetailModal from '../jobs/JobDetailModal'
import { updateMyCandidateProfile } from '../../services/candidateService'
import { deleteMyAnalysis, deleteMyResume, openMyResumeFile } from '../../services/resumeService'
import { getAnalysisAverageScore } from '../../utils/analysisHelpers'
import CandidateAnalysisDashboard from './CandidateAnalysisDashboard'

function getInitials(name = '') {
  return name
    .trim()
    .split(/\s+/)
    .slice(-2)
    .map((word) => word[0])
    .join('')
    .toUpperCase() || 'U'
}

export function AccountIcon({ name, className = 'h-5 w-5' }) {
  const paths = {
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8M8 17h8" /></>,
    bookmark: <path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4z" />,
    briefcase: <><rect x="3" y="7" width="18" height="14" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2" /></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
  }

  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

function Field({ label, value = '', placeholder, type = 'text', onChange, readOnly = false }) {
  return (
    <label className="block min-w-0">
      <span className="mb-2 block text-xs font-medium text-[#514844]">
        {label}
      </span>
      <input
        type={type}
        readOnly={readOnly}
        {...(onChange ? { value, onChange } : { defaultValue: value })}
        placeholder={placeholder || label}
        className={`h-11 w-full rounded-xl border border-[#E8DED6] px-3 text-sm text-[#332B29] outline-none transition placeholder:text-[#B3AAA4] focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10 ${readOnly ? 'bg-[#FAF6F2] text-[#786D66]' : 'bg-white'}`}
      />
    </label>
  )
}

function SectionCard({ number, title, children, className = '' }) {
  return (
    <section className={`rounded-[20px] border border-[#EEE8E2] bg-white p-5 sm:p-6 ${className}`}>
      <div className="mb-5 flex items-center gap-2">
        <span className="text-sm font-bold text-[#1E5631]">{number}</span>
        <h3 className="text-base font-semibold text-[#332B29]">{title}</h3>
      </div>
      {children}
    </section>
  )
}

function EmptyState({ icon, title, description, action, onAction }) {
  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center rounded-2xl border border-dashed border-[#E5DCD4] bg-[#FFFCF7] px-5 py-10 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E8F4EC] text-[#1E5631]">
        <AccountIcon name={icon} className="h-7 w-7" />
      </div>
      <h3 className="text-base font-semibold text-[#332B29]">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-[#867B74]">
        {description}
      </p>
      {action && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#1E5631] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#174426]"
        >
          {action}
          <AccountIcon name="arrow" className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}

const JOB_TYPE_LABELS = {
  FULL_TIME: 'Toàn thời gian',
  PART_TIME: 'Bán thời gian',
  INTERNSHIP: 'Thực tập',
  CONTRACT: 'Hợp đồng',
  FREELANCE: 'Tự do',
}

const WORKPLACE_LABELS = {
  ON_SITE: 'Tại văn phòng',
  REMOTE: 'Từ xa',
  HYBRID: 'Linh hoạt',
}

function formatFilterSummary(item, domainMap = {}) {
  const parts = []
  if (item.target_domain_id != null) {
    parts.push(`Lĩnh vực: ${domainMap[item.target_domain_id] || `#${item.target_domain_id}`}`)
  }
  if (item.target_city) {
    parts.push(`Địa điểm: ${item.target_city}`)
  }
  if (item.target_experience_years != null) {
    parts.push(`Kinh nghiệm: ${item.target_experience_years} năm`)
  }
  if (item.target_workplace_type) {
    parts.push(`Hình thức: ${WORKPLACE_LABELS[item.target_workplace_type] || item.target_workplace_type}`)
  }
  if (item.target_job_type) {
    parts.push(`Loại hình: ${JOB_TYPE_LABELS[item.target_job_type] || item.target_job_type}`)
  }
  if (item.target_position_title) {
    parts.push(`Vị trí: ${item.target_position_title}`)
  }
  return parts.length > 0 ? parts.join(' · ') : 'Không áp dụng bộ lọc (tất cả việc làm)'
}

function AnalysisDetailModal({ analysis, domainMap, onClose, onOpenResume, onViewJobDetail }) {
  if (!analysis) return null
  const evaluation = analysis.evaluation || null
  const avgScore = getAnalysisAverageScore(analysis)
  const matchedResults = Array.isArray(analysis.matched_results)
    ? analysis.matched_results
    : []

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Chi tiết phiên phân tích CV"
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-5 shadow-2xl sm:p-7"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#EEE8E2] pb-4">
          <div>
            <h3 className="text-lg font-extrabold text-[#1E5631]">
              Chi tiết phiên phân tích CV
            </h3>
            <p className="mt-1 text-xs text-[#786D66]">
              Thời gian: {new Date(analysis.created_at).toLocaleString('vi-VN')} · Đã quét{' '}
              {analysis.total_jobs_scanned} công việc
            </p>
            <p className="mt-1 text-xs text-[#514844]">
              <span className="font-semibold">Bộ lọc:</span>{' '}
              {formatFilterSummary(analysis, domainMap)}
            </p>
          </div>

          <div className="flex items-center gap-2.5">
            {analysis.resume_id && (
              <button
                type="button"
                onClick={() => onOpenResume?.(analysis.resume_id)}
                className="rounded-full border border-[#1E5631]/25 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF]"
              >
                Xem CV
              </button>
            )}
            <span className="rounded-2xl border border-[#1E5631]/20 bg-[#E6FADD] px-3.5 py-1.5 text-sm font-extrabold text-[#1E5631]">
              Điểm TB: {avgScore !== null ? `${avgScore.toFixed(1)}` : '—'}
            </span>
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng chi tiết"
              className="flex h-9 w-9 items-center justify-center rounded-full border border-[#EEE8E2] bg-white text-sm font-bold text-[#514844] transition hover:bg-[#F2FAEF]"
            >
              ✕
            </button>
          </div>
        </div>

        {/* Nhận xét chung của CV */}
        <div className="mt-5 space-y-4">
          <h4 className="text-sm font-bold text-[#332B29]">
            Nhận xét chung của CV
          </h4>

          {evaluation ? (
            <div className="space-y-3">
              <div className="rounded-2xl border-l-4 border-[#1E5631] bg-[#F2FAEF] p-4 text-xs leading-relaxed text-[#1A241E] sm:text-sm">
                {evaluation.ai_summary}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {Array.isArray(evaluation.strengths) && evaluation.strengths.length > 0 && (
                  <div className="rounded-2xl border border-[#1E5631]/20 bg-[#F2FAEF] p-4">
                    <p className="mb-2 text-xs font-bold text-[#1E5631] sm:text-sm">
                      Điểm mạnh
                    </p>
                    <ul className="space-y-1.5 text-xs text-[#26352B]">
                      {evaluation.strengths.map((s, i) => (
                        <li key={i}>✓ {s}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {Array.isArray(evaluation.weaknesses) && evaluation.weaknesses.length > 0 && (
                  <div className="rounded-2xl border border-red-200 bg-red-50/70 p-4">
                    <p className="mb-2 text-xs font-bold text-red-700 sm:text-sm">
                      Điểm yếu
                    </p>
                    <ul className="space-y-1.5 text-xs text-[#26352B]">
                      {evaluation.weaknesses.map((w, i) => (
                        <li key={i}>× {w}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {Array.isArray(evaluation.recommendations) && evaluation.recommendations.length > 0 && (
                <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
                  <p className="mb-2 text-xs font-bold text-amber-800 sm:text-sm">
                    Lời khuyên cải thiện
                  </p>
                  <ul className="space-y-1.5 text-xs text-[#26352B]">
                    {evaluation.recommendations.map((r, i) => (
                      <li key={i}>→ {r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="rounded-xl border border-dashed border-[#E5DCD4] bg-white px-4 py-4 text-xs italic text-[#867B74]">
              Phiên phân tích này được thực hiện trước khi bật lưu trữ nhận xét tổng quan.
            </p>
          )}
        </div>

        {/* Danh sách việc làm + điểm fit */}
        <div className="mt-6">
          <h4 className="mb-3 text-sm font-bold text-[#332B29]">
            Danh sách việc làm phù hợp ({matchedResults.length})
          </h4>

          {matchedResults.length === 0 ? (
            <p className="rounded-xl border border-dashed border-[#E5DCD4] bg-white px-4 py-5 text-center text-xs text-[#867B74]">
              Không có công việc phù hợp trong phiên phân tích này.
            </p>
          ) : (
            <div className="space-y-2.5">
              {matchedResults.map((job, idx) => (
                <div
                  key={job.job_post_id || job.match_id || idx}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-white p-3.5"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-[#1A241E]">
                      #{idx + 1}. {job.job_title || job.position}
                    </p>
                    <p className="mt-0.5 truncate text-xs text-[#786D66]">
                      {job.company_name} · {job.city || 'Toàn quốc'}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-2.5">
                    <span className="rounded-full bg-[#E6FADD] px-3 py-1 text-xs font-bold tabular-nums text-[#1E5631]">
                      {Number(job.overall_score ?? 0).toFixed(1)} / 100
                    </span>
                    <button
                      type="button"
                      onClick={() => onViewJobDetail?.(job.job_post_id)}
                      className="rounded-full border border-[#1E5631]/25 bg-white px-3 py-1 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF] cursor-pointer"
                    >
                      Xem việc →
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export function CandidateOverviewTab({
  navigate,
  analyses = [],
  resumes = [],
  savedJobs = [],
  analysesTotal = 0,
  resumesTotal = 0,
  savedJobsTotal = 0,
  domainMap = {},
  loadingData,
  onResumeDeleted,
  onAnalysisDeleted,
}) {
  const [selectedAnalysisId, setSelectedAnalysisId] = useState(null)
  const [detailJobId, setDetailJobId] = useState(null)
  const [resumePage, setResumePage] = useState(1)
  const [deletingResumeId, setDeletingResumeId] = useState(null)
  const [deletingAnalysisId, setDeletingAnalysisId] = useState(null)
  const [pendingDelete, setPendingDelete] = useState(null)
  const [deleteError, setDeleteError] = useState('')
  const [fileError, setFileError] = useState('')
  const resumePageSize = 5
  const selectedAnalysis =
    analyses.find((item) => item.analysis_id === selectedAnalysisId) || null

  const handleOpenResume = (resumeId) => {
    setFileError('')
    openMyResumeFile(resumeId).catch((err) => {
      setFileError(err?.message || 'Không thể mở file CV.')
    })
  }

  const requestDeleteResume = (cv) => {
    if (!cv?.resume_id || deletingResumeId) return
    const label = cv.file_name || cv.title || 'CV này'
    setDeleteError('')
    setPendingDelete({
      type: 'resume',
      item: cv,
      title: 'Xác nhận xóa CV',
      description: `Bạn có chắc muốn xóa "${label}"? Các lịch sử phân tích gắn với CV này cũng sẽ bị xóa.`,
    })
  }

  const requestDeleteAnalysis = (item) => {
    if (!item?.analysis_id || deletingAnalysisId) return
    setDeleteError('')
    setPendingDelete({
      type: 'analysis',
      item,
      title: 'Xác nhận xóa lịch sử phân tích CV',
      description: 'Bạn có chắc muốn xóa phiên lịch sử phân tích CV này? Hành động này không thể hoàn tác.',
    })
  }

  const handleConfirmDelete = async () => {
    if (!pendingDelete) return
    setDeleteError('')
    if (pendingDelete.type === 'resume') {
      const cv = pendingDelete.item
      setDeletingResumeId(cv.resume_id)
      try {
        await deleteMyResume(cv.resume_id)
        onResumeDeleted?.(cv.resume_id)
        setPendingDelete(null)
      } catch (err) {
        setDeleteError(err?.message || 'Không thể xóa CV. Vui lòng thử lại.')
      } finally {
        setDeletingResumeId(null)
      }
      return
    }
    if (pendingDelete.type === 'analysis') {
      const item = pendingDelete.item
      setDeletingAnalysisId(item.analysis_id)
      try {
        await deleteMyAnalysis(item.analysis_id)
        if (selectedAnalysisId === item.analysis_id) {
          setSelectedAnalysisId(null)
        }
        onAnalysisDeleted?.(item.analysis_id)
        setPendingDelete(null)
      } catch (err) {
        setDeleteError(err?.message || 'Không thể xóa lịch sử phân tích CV. Vui lòng thử lại.')
      } finally {
        setDeletingAnalysisId(null)
      }
    }
  }

  const totalResumesPages = Math.max(1, Math.ceil(resumes.length / resumePageSize))
  const safeResumePage = Math.min(resumePage, totalResumesPages)
  const paginatedResumes = resumes.slice(
    (safeResumePage - 1) * resumePageSize,
    safeResumePage * resumePageSize
  )

  const totalMatched = analyses.reduce((sum, item) => sum + (item.matched_jobs_count || 0), 0)
  const statistics = [
    { label: 'CV đã phân tích', value: loadingData ? '...' : String(analysesTotal || analyses.length), icon: 'file' },
    { label: 'Việc làm đã lưu', value: loadingData ? '...' : String(savedJobsTotal || savedJobs.length), icon: 'bookmark' },
    { label: 'Công việc phù hợp', value: loadingData ? '...' : String(totalMatched), icon: 'briefcase' },
  ]

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Tổng quan</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Theo dõi hồ sơ và hoạt động tìm việc của bạn.
        </p>
      </div>

      {fileError && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700"
        >
          <span>{fileError}</span>
          <button
            type="button"
            onClick={() => setFileError('')}
            className="shrink-0 font-bold text-red-700 hover:underline"
          >
            Đóng
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {statistics.map((item) => (
          <div key={item.label} className="rounded-[18px] bg-white p-5 shadow-sm">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F4EC] text-[#1E5631]">
              <AccountIcon name={item.icon} />
            </div>
            <p className="mt-4 text-2xl font-bold text-[#332B29]">{item.value}</p>
            <p className="mt-1 text-xs text-[#867B74]">{item.label}</p>
          </div>
        ))}
      </div>

      <CandidateAnalysisDashboard
        analyses={analyses}
        onSelectAnalysis={(analysisId) => setSelectedAnalysisId(analysisId)}
      />

      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-[#332B29]">
              CV đã tải lên ({resumesTotal || resumes.length})
            </h3>
            <p className="mt-1 text-xs text-[#93877F]">
              Xem lại các tệp CV PDF đã tải lên hoặc gửi sang trang Phân tích CV để phân tích lại.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/cv-analysis')}
            className="rounded-full bg-[#E6FADD] px-4 py-2 text-xs font-semibold text-[#1E5631] transition hover:bg-[#D5F5C7]"
          >
            + Tải CV mới
          </button>
        </div>

        {resumes.length === 0 ? (
          <EmptyState
            icon="file"
            title="Chưa có CV nào được tải lên"
            description="Tải lên CV PDF của bạn để bắt đầu phân tích độ phù hợp với việc làm."
            action="Tải lên CV"
            onAction={() => navigate('/cv-analysis')}
          />
        ) : (
          <>
            <div className="space-y-2.5">
              {paginatedResumes.map((cv) => (
                <div
                  key={cv.resume_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-3.5"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-[#1A241E]">
                      {cv.file_name || cv.title || 'CV đã tải lên.pdf'}
                    </p>
                    <p className="mt-0.5 text-xs text-[#786D66]">
                      Tải lên: {cv.created_at ? new Date(cv.created_at).toLocaleString('vi-VN') : '—'}
                      {cv.file_size_kb ? ` · ${cv.file_size_kb} KB` : ''}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleOpenResume(cv.resume_id)}
                      className="rounded-full border border-[#1E5631]/25 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF]"
                    >
                      Xem CV
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        navigate(`/cv-analysis?resumeId=${encodeURIComponent(cv.resume_id)}&autoAnalyze=1`)
                      }
                      className="rounded-full bg-[#1E5631] px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#174426]"
                    >
                      Phân tích lại
                    </button>
                    <button
                      type="button"
                      disabled={deletingResumeId === cv.resume_id}
                      onClick={() => requestDeleteResume(cv)}
                      className="rounded-full border border-red-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-red-600 transition hover:bg-red-50 disabled:opacity-50"
                    >
                      {deletingResumeId === cv.resume_id ? 'Đang xóa...' : 'Xóa'}
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {resumes.length > resumePageSize && (
              <div className="mt-3 flex items-center justify-between border-t border-[#EEE8E2] pt-3 text-xs text-[#786D66]">
                <span>
                  Trang {safeResumePage} / {totalResumesPages}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={safeResumePage <= 1}
                    onClick={() => setResumePage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45"
                  >
                    Trước
                  </button>
                  <button
                    type="button"
                    disabled={safeResumePage >= totalResumesPages}
                    onClick={() => setResumePage((p) => Math.min(totalResumesPages, p + 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </section>

      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-[#332B29]">Lịch sử phân tích CV</h3>
            <p className="mt-1 text-xs text-[#93877F]">
              Những CV bạn đã tải lên và phân tích.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/cv-analysis')}
            className="rounded-full bg-[#E6FADD] px-4 py-2.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#D5F5C7]"
          >
            Phân tích CV mới
          </button>
        </div>

        {analyses.length === 0 ? (
          <EmptyState
            icon="file"
            title="Chưa có lịch sử phân tích CV"
            description="Các kết quả phân tích CV của bạn sẽ được hiển thị tại đây sau khi bạn tải lên và phân tích CV."
            action="Bắt đầu phân tích"
            onAction={() => navigate('/cv-analysis')}
          />
        ) : (
          <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
            {analyses.map((item) => {
              const avgScore = getAnalysisAverageScore(item)
              return (
                <article
                  key={item.analysis_id}
                  className="flex flex-col justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-4 transition hover:border-[#1E5631]/35"
                >
                  <div className="space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-xs font-semibold text-[#867B74]">
                        {new Date(item.created_at).toLocaleString('vi-VN')}
                      </p>
                      <span className="shrink-0 rounded-full bg-[#E6FADD] px-2.5 py-0.5 text-xs font-bold tabular-nums text-[#1E5631]">
                        Điểm TB: {avgScore !== null ? avgScore.toFixed(1) : '—'}
                      </span>
                    </div>

                    <p className="text-xs leading-relaxed text-[#514844]">
                      <span className="font-semibold text-[#332B29]">Bộ lọc:</span>{' '}
                      {formatFilterSummary(item, domainMap)}
                    </p>

                    <p className="text-xs text-[#786D66]">
                      Số công việc đã quét:{' '}
                      <span className="font-semibold text-[#332B29]">
                        {item.total_jobs_scanned}
                      </span>{' '}
                      · Phù hợp:{' '}
                      <span className="font-semibold text-[#1E5631]">
                        {item.matched_jobs_count}
                      </span>
                    </p>
                  </div>

                  <div className="flex flex-wrap justify-end gap-2 border-t border-[#EEE8E2] pt-2.5">
                    {item.resume_id && (
                      <button
                        type="button"
                        onClick={() => handleOpenResume(item.resume_id)}
                        className="rounded-full border border-[#1E5631]/25 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF]"
                      >
                        Xem CV
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setSelectedAnalysisId(item.analysis_id)}
                      className="rounded-full bg-[#1E5631] px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-[#174426]"
                    >
                      Xem chi tiết →
                    </button>
                    <button
                      type="button"
                      disabled={deletingAnalysisId === item.analysis_id}
                      onClick={() => requestDeleteAnalysis(item)}
                      className="rounded-full border border-red-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-red-600 transition hover:bg-red-50 disabled:opacity-50"
                    >
                      {deletingAnalysisId === item.analysis_id ? 'Đang xóa...' : 'Xóa'}
                    </button>
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <AnalysisDetailModal
        analysis={selectedAnalysis}
        domainMap={domainMap}
        onClose={() => setSelectedAnalysisId(null)}
        onOpenResume={handleOpenResume}
        onViewJobDetail={(id) => setDetailJobId(id)}
      />

      <JobDetailModal
        jobId={detailJobId}
        onClose={() => setDetailJobId(null)}
      />

      <ConfirmDeleteModal
        open={Boolean(pendingDelete)}
        title={pendingDelete?.title}
        description={pendingDelete?.description}
        error={deleteError}
        loading={Boolean(deletingResumeId || deletingAnalysisId)}
        onConfirm={handleConfirmDelete}
        onClose={() => {
          if (deletingResumeId || deletingAnalysisId) return
          setPendingDelete(null)
          setDeleteError('')
        }}
      />
    </div>
  )
}

export function CandidateSavedJobsTab({ navigate, savedJobs = [], appliedJobs = [] }) {
  const [detailJobId, setDetailJobId] = useState(null)
  const [fileError, setFileError] = useState('')
  const [appliedPage, setAppliedPage] = useState(1)
  const [savedPage, setSavedPage] = useState(1)
  const pageSize = 5

  const totalAppliedPages = Math.max(1, Math.ceil(appliedJobs.length / pageSize))
  const safeAppliedPage = Math.min(appliedPage, totalAppliedPages)
  const paginatedApplied = appliedJobs.slice(
    (safeAppliedPage - 1) * pageSize,
    safeAppliedPage * pageSize
  )

  const totalSavedPages = Math.max(1, Math.ceil(savedJobs.length / pageSize))
  const safeSavedPage = Math.min(savedPage, totalSavedPages)
  const paginatedSaved = savedJobs.slice(
    (safeSavedPage - 1) * pageSize,
    safeSavedPage * pageSize
  )

  const handleOpenCv = (resumeId) => {
    if (!resumeId) return
    setFileError('')
    openMyResumeFile(resumeId).catch((err) => {
      setFileError(err?.message || 'Không thể mở file CV đã gửi.')
    })
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Việc làm đã lưu & đã ứng tuyển</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Theo dõi các công việc bạn đã ứng tuyển và những cơ hội nghề nghiệp bạn đã lưu.
        </p>
      </div>

      {fileError && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700"
        >
          <span>{fileError}</span>
          <button
            type="button"
            onClick={() => setFileError('')}
            className="shrink-0 font-bold text-red-700 hover:underline"
          >
            Đóng
          </button>
        </div>
      )}

      {/* Mục 1: Danh sách các việc làm đã ứng tuyển */}
      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div>
            <h3 className="font-semibold text-[#332B29]">1. Việc làm đã ứng tuyển</h3>
            <p className="mt-0.5 text-xs text-[#867B74]">
              Xem lại chi tiết công việc và CV bạn đã gửi cho từng đơn ứng tuyển.
            </p>
          </div>
          <span className="shrink-0 rounded-full bg-[#E6FADD] px-3 py-1 text-xs font-bold text-[#1E5631]">
            {appliedJobs.length} đơn
          </span>
        </div>

        {appliedJobs.length === 0 ? (
          <EmptyState
            icon="briefcase"
            title="Bạn chưa ứng tuyển công việc nào"
            description="Khi bạn nộp đơn ứng tuyển, trạng thái và CV đã gửi sẽ được lưu tại đây."
            action="Tìm việc làm"
            onAction={() => navigate('/jobs')}
          />
        ) : (
          <>
            <div className="space-y-3">
              {paginatedApplied.map((app) => (
                <div
                  key={app.application_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-4"
                >
                  <div className="min-w-0 flex-1">
                    <h4 className="text-sm font-semibold text-[#332B29]">{app.title}</h4>
                    <p className="mt-1 text-xs text-[#867B74]">
                      {app.company_name} · {app.city || app.workplace_type || 'Toàn quốc'}
                      {app.applied_at ? ` · Nộp ngày ${new Date(app.applied_at).toLocaleDateString('vi-VN')}` : ''}
                    </p>
                    <p className="mt-1 truncate text-xs text-[#514844]">
                      CV đã gửi:{' '}
                      <span className="font-semibold text-[#1E5631]">
                        {app.resume_file_name || app.resume_title || 'CV đã tải lên'}
                      </span>
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {app.resume_id && (
                      <button
                        type="button"
                        onClick={() => handleOpenCv(app.resume_id)}
                        className="rounded-full border border-[#1E5631]/25 bg-white px-3.5 py-2 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF] cursor-pointer"
                      >
                        Xem CV đã gửi
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setDetailJobId(app.job_post_id)}
                      className="rounded-full bg-[#1E5631] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#174426] cursor-pointer"
                    >
                      Xem chi tiết
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {appliedJobs.length > pageSize && (
              <div className="mt-3 flex items-center justify-between border-t border-[#EEE8E2] pt-3 text-xs text-[#786D66]">
                <span>
                  Trang {safeAppliedPage} / {totalAppliedPages}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={safeAppliedPage <= 1}
                    onClick={() => setAppliedPage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45 cursor-pointer"
                  >
                    Trước
                  </button>
                  <button
                    type="button"
                    disabled={safeAppliedPage >= totalAppliedPages}
                    onClick={() => setAppliedPage((p) => Math.min(totalAppliedPages, p + 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45 cursor-pointer"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </section>

      {/* Mục 2: Danh sách việc làm đã lưu */}
      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div>
            <h3 className="font-semibold text-[#332B29]">2. Việc làm đã lưu</h3>
            <p className="mt-0.5 text-xs text-[#867B74]">
              Quản lý những cơ hội nghề nghiệp bạn quan tâm.
            </p>
          </div>
          <span className="shrink-0 rounded-full bg-[#F2FAEF] px-3 py-1 text-xs font-bold text-[#1E5631]">
            {savedJobs.length} tin
          </span>
        </div>

        {savedJobs.length === 0 ? (
          <EmptyState
            icon="bookmark"
            title="Bạn chưa lưu công việc nào"
            description="Khi tìm thấy công việc phù hợp, hãy lưu lại để dễ dàng xem và ứng tuyển sau."
            action="Khám phá việc làm"
            onAction={() => navigate('/jobs')}
          />
        ) : (
          <>
            <div className="space-y-3">
              {paginatedSaved.map((job) => (
                <div
                  key={job.job_post_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-4"
                >
                  <div className="min-w-0 flex-1">
                    <h4 className="text-sm font-semibold text-[#332B29]">{job.title}</h4>
                    <p className="mt-1 text-xs text-[#867B74]">
                      {job.company_name} · {job.city || job.workplace_type || 'Toàn quốc'}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDetailJobId(job.job_post_id)}
                    className="rounded-full bg-[#1E5631] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#174426] cursor-pointer"
                  >
                    Xem chi tiết
                  </button>
                </div>
              ))}
            </div>

            {savedJobs.length > pageSize && (
              <div className="mt-3 flex items-center justify-between border-t border-[#EEE8E2] pt-3 text-xs text-[#786D66]">
                <span>
                  Trang {safeSavedPage} / {totalSavedPages}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={safeSavedPage <= 1}
                    onClick={() => setSavedPage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45 cursor-pointer"
                  >
                    Trước
                  </button>
                  <button
                    type="button"
                    disabled={safeSavedPage >= totalSavedPages}
                    onClick={() => setSavedPage((p) => Math.min(totalSavedPages, p + 1))}
                    className="rounded-lg border border-[#EEE8E2] px-3 py-1 font-semibold hover:bg-[#F2FAEF] disabled:opacity-45 cursor-pointer"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </section>

      <JobDetailModal
        jobId={detailJobId}
        onClose={() => setDetailJobId(null)}
      />
    </div>
  )
}

export function CandidateSettingsTab({ profile, user, onProfileUpdated }) {
  const buildFormState = (prof) => ({
    full_name: prof?.full_name || user?.full_name || user?.username || '',
    email: prof?.email || user?.email || '',
    phone_number: prof?.phone_number || '',
    current_job_title: prof?.current_job_title || '',
    years_of_experience: String(prof?.years_of_experience ?? 0),
    education_level: prof?.education_level || 'BACHELOR',
    education_major: prof?.education_major || '',
    education_school: prof?.education_school || '',
    skills: Array.isArray(prof?.skills) ? prof.skills : [],
    social_links: {
      facebook: prof?.social_links?.facebook || '',
      linkedin: prof?.social_links?.linkedin || '',
      github: prof?.social_links?.github || '',
      youtube: prof?.social_links?.youtube || '',
      blog: prof?.social_links?.blog || '',
    },
    email_job_alerts_enabled: prof?.email_job_alerts_enabled ?? true,
    web_job_alerts_enabled: prof?.web_job_alerts_enabled ?? true,
    street_address: prof?.address?.street_address || '',
    city: prof?.address?.city || '',
  })

  const [formData, setFormData] = useState(() => buildFormState(profile))
  const [skillInput, setSkillInput] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState({ type: '', text: '' })

  const updateField = (field) => (event) => {
    setFormData((prev) => ({ ...prev, [field]: event.target.value }))
  }

  const updateSocialField = (key) => (event) => {
    const val = event.target.value
    setFormData((prev) => ({
      ...prev,
      social_links: {
        ...prev.social_links,
        [key]: val,
      },
    }))
  }

  const handleAddSkill = () => {
    const clean = skillInput.trim()
    if (!clean) return
    setFormData((prev) => {
      const exists = prev.skills.some((s) => s.toLowerCase() === clean.toLowerCase())
      if (exists) return prev
      return { ...prev, skills: [...prev.skills, clean] }
    })
    setSkillInput('')
  }

  const handleRemoveSkill = (skillToRemove) => {
    setFormData((prev) => ({
      ...prev,
      skills: prev.skills.filter((s) => s !== skillToRemove),
    }))
  }

  const handleSave = async () => {
    setSaving(true)
    setSaveMsg({ type: '', text: '' })
    try {
      const hasStreet = Boolean(formData.street_address.trim())
      const hasCity = Boolean(formData.city.trim())
      if (hasStreet !== hasCity) {
        setSaveMsg({
          type: 'error',
          text: 'Vui lòng nhập đầy đủ cả Địa chỉ chi tiết và Tỉnh/Thành phố để cập nhật địa chỉ.',
        })
        setSaving(false)
        return
      }
      const payload = {
        full_name: formData.full_name.trim() || undefined,
        phone_number: formData.phone_number.trim() || undefined,
        current_job_title: formData.current_job_title.trim(),
        years_of_experience: Number(formData.years_of_experience) || 0,
        education_level: formData.education_level || undefined,
        education_major: formData.education_major.trim(),
        education_school: formData.education_school.trim(),
        skills: formData.skills,
        social_links: formData.social_links,
        email_job_alerts_enabled: Boolean(formData.email_job_alerts_enabled),
        web_job_alerts_enabled: Boolean(formData.web_job_alerts_enabled),
        ...(hasStreet && hasCity
          ? {
              address: {
                street_address: formData.street_address.trim(),
                city: formData.city.trim(),
                country: 'Việt Nam',
              },
            }
          : {}),
      }
      const updated = await updateMyCandidateProfile(payload)
      onProfileUpdated?.(updated)
      setSaveMsg({ type: 'success', text: 'Đã cập nhật hồ sơ thành công.' })
    } catch (err) {
      setSaveMsg({ type: 'error', text: err.message || 'Không thể lưu hồ sơ.' })
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setFormData(buildFormState(profile))
    setSaveMsg({ type: '', text: '' })
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Cài đặt tài khoản</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Quản lý thông tin cá nhân và hồ sơ nghề nghiệp trên CView.
        </p>
      </div>

      <SectionCard number="01" title="Thông tin cá nhân">
        <div className="mb-5 flex flex-wrap items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#E6FADD] text-lg font-bold text-[#1E5631]">
            {getInitials(formData.full_name)}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field label="Họ và tên" value={formData.full_name} onChange={updateField('full_name')} />
          <Field label="Email liên hệ" value={formData.email} type="email" readOnly />
          <Field label="Số điện thoại" value={formData.phone_number} onChange={updateField('phone_number')} />
          <Field label="Địa chỉ (Số nhà, đường)" value={formData.street_address} onChange={updateField('street_address')} />
          <Field label="Tỉnh / Thành phố" value={formData.city} onChange={updateField('city')} />
        </div>
      </SectionCard>

      <SectionCard number="02" title="Công việc và học vấn">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field
            label="Nghề nghiệp hiện tại"
            value={formData.current_job_title}
            placeholder="Ví dụ: Sinh viên / Backend Developer"
            onChange={updateField('current_job_title')}
          />
          <Field
            label="Số năm kinh nghiệm"
            type="number"
            value={formData.years_of_experience}
            onChange={updateField('years_of_experience')}
          />
          <label className="block min-w-0">
            <span className="mb-2 block text-xs font-medium text-[#514844]">
              Bằng cấp / Trình độ học vấn
            </span>
            <select
              value={formData.education_level}
              onChange={updateField('education_level')}
              className="h-11 w-full rounded-xl border border-[#E8DED6] bg-white px-3 text-sm text-[#332B29] outline-none transition focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10"
            >
              <option value="HIGH_SCHOOL">Trung học phổ thông</option>
              <option value="ASSOCIATE">Cao đẳng</option>
              <option value="BACHELOR">Đại học / Cử nhân / Kỹ sư</option>
              <option value="MASTER">Thạc sĩ</option>
              <option value="DOCTORATE">Tiến sĩ</option>
              <option value="OTHER">Khác</option>
            </select>
          </label>
          <Field
            label="Ngành học"
            value={formData.education_major}
            placeholder="Ví dụ: Khoa học máy tính"
            onChange={updateField('education_major')}
          />
          <Field
            label="Trường"
            value={formData.education_school}
            placeholder="Ví dụ: ĐH Bách Khoa Hà Nội"
            onChange={updateField('education_school')}
          />
        </div>

        <div className="mt-4">
          <label
            htmlFor="candidate-skill-input"
            className="mb-2 block text-xs font-medium text-[#514844]"
          >
            Kỹ năng
          </label>
          <div className="flex gap-2">
            <input
              id="candidate-skill-input"
              type="text"
              value={skillInput}
              onChange={(e) => setSkillInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault()
                  handleAddSkill()
                }
              }}
              placeholder="Nhập kỹ năng rồi nhấn Enter hoặc Thêm (VD: Python, React)"
              className="h-11 flex-1 rounded-xl border border-[#E8DED6] bg-white px-3 text-sm text-[#332B29] outline-none transition placeholder:text-[#B3AAA4] focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10"
            />
            <button
              type="button"
              onClick={handleAddSkill}
              className="rounded-xl bg-[#E6FADD] px-4 text-xs font-semibold text-[#1E5631] transition hover:bg-[#D5F5C7]"
            >
              Thêm
            </button>
          </div>

          {formData.skills.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {formData.skills.map((skill) => (
                <span
                  key={skill}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#1E5631]/20 bg-[#E6FADD] px-3 py-1 text-xs font-medium text-[#1E5631]"
                >
                  {skill}
                  <button
                    type="button"
                    onClick={() => handleRemoveSkill(skill)}
                    aria-label={`Xóa kỹ năng ${skill}`}
                    className="rounded-full text-[#1E5631]/70 transition hover:text-[#1E5631]"
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>
      </SectionCard>

      <SectionCard number="03" title="Mạng xã hội và liên kết">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field
            label="Facebook"
            type="url"
            value={formData.social_links.facebook}
            placeholder="https://facebook.com/username"
            onChange={updateSocialField('facebook')}
          />
          <Field
            label="LinkedIn"
            type="url"
            value={formData.social_links.linkedin}
            placeholder="https://linkedin.com/in/username"
            onChange={updateSocialField('linkedin')}
          />
          <Field
            label="GitHub"
            type="url"
            value={formData.social_links.github}
            placeholder="https://github.com/username"
            onChange={updateSocialField('github')}
          />
          <Field
            label="YouTube"
            type="url"
            value={formData.social_links.youtube}
            placeholder="https://youtube.com/@channel"
            onChange={updateSocialField('youtube')}
          />
          <Field
            label="Blog cá nhân"
            type="url"
            value={formData.social_links.blog}
            placeholder="https://yourblog.com"
            onChange={updateSocialField('blog')}
          />
        </div>

        <div className="mt-6 space-y-3 border-t border-[#EEE8E2] pt-5">
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#E5ECE6] bg-[#F8FCF9] px-4 py-3.5">
            <div>
              <p className="text-sm font-semibold text-[#18271E]">
                Nhận thông báo việc làm mới phù hợp trên Web
              </p>
              <p className="mt-0.5 text-xs text-[#6B7B70]">
                Hiển thị thông báo trên CView khi có tin tuyển dụng mới phù hợp với kỹ năng, chủ đề CV đã phân tích và lịch sử tìm kiếm.
              </p>
            </div>
            <label className="relative inline-flex cursor-pointer items-center">
              <input
                type="checkbox"
                checked={Boolean(formData.web_job_alerts_enabled)}
                onChange={(e) =>
                  setFormData((prev) => ({
                    ...prev,
                    web_job_alerts_enabled: e.target.checked,
                  }))
                }
                className="peer sr-only"
                aria-label="Bật hoặc tắt nhận thông báo việc làm mới phù hợp trên web"
              />
              <span className="h-6 w-11 rounded-full bg-gray-300 transition peer-checked:bg-[#1E5631] after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:shadow-xs after:transition-all peer-checked:after:translate-x-5" />
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#E5ECE6] bg-[#F8FCF9] px-4 py-3.5">
            <div>
              <p className="text-sm font-semibold text-[#18271E]">
                Nhận email thông báo việc làm mới phù hợp
              </p>
              <p className="mt-0.5 text-xs text-[#6B7B70]">
                Gửi email khi có tin tuyển dụng mới phù hợp với hồ sơ, kỹ năng, chủ đề CV đã phân tích và lịch sử tìm kiếm của bạn.
              </p>
            </div>
            <label className="relative inline-flex cursor-pointer items-center">
              <input
                type="checkbox"
                checked={Boolean(formData.email_job_alerts_enabled)}
                onChange={(e) =>
                  setFormData((prev) => ({
                    ...prev,
                    email_job_alerts_enabled: e.target.checked,
                  }))
                }
                className="peer sr-only"
                aria-label="Bật hoặc tắt nhận email thông báo việc làm mới phù hợp"
              />
              <span className="h-6 w-11 rounded-full bg-gray-300 transition peer-checked:bg-[#1E5631] after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:shadow-xs after:transition-all peer-checked:after:translate-x-5" />
            </label>
          </div>
        </div>

        {saveMsg.text && (
          <p
            role="alert"
            className={`mt-4 rounded-xl px-4 py-2.5 text-xs font-medium ${
              saveMsg.type === 'success'
                ? 'bg-[#D9F0E6] text-[#1E5631]'
                : 'bg-red-50 text-red-600'
            }`}
          >
            {saveMsg.text}
          </p>
        )}

        <div className="mt-5 flex flex-wrap justify-end gap-3 border-t border-[#EEE8E2] pt-5">
          <button
            type="button"
            onClick={handleReset}
            disabled={saving}
            className="rounded-full bg-[#F2FAEF] px-6 py-3 text-xs font-medium text-[#1E5631] transition hover:bg-[#E2F5DC]"
          >
            Hủy thay đổi
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="rounded-full bg-[#1E5631] px-7 py-3 text-xs font-semibold text-white transition hover:bg-[#174426] disabled:opacity-50"
          >
            {saving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </div>
      </SectionCard>

      <DeleteAccountSection />
    </div>
  )
}