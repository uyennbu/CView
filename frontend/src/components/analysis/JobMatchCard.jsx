
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { explainMatchedJob } from '../../services/resumeService'

function parseJobAnalysis(raw) {
  if (!raw) return null
  if (typeof raw === 'object') {
    return {
      scoreReason: raw.score_reasoning || raw.scoreReason || raw.score_reason || '',
      strengths: Array.isArray(raw.strengths) ? raw.strengths : [],
      weaknesses: Array.isArray(raw.weaknesses) ? raw.weaknesses : [],
      advice: Array.isArray(raw.improvements)
        ? raw.improvements
        : Array.isArray(raw.advice)
          ? raw.advice
          : (Array.isArray(raw.recommendations) ? raw.recommendations : []),
    }
  }
  if (typeof raw === 'string') {
    const trimmed = raw.trim()
    if (!trimmed) return null
    try {
      const parsed = JSON.parse(trimmed)
      if (parsed && typeof parsed === 'object') {
        return parseJobAnalysis(parsed)
      }
    } catch {
      return {
        scoreReason: trimmed,
        strengths: [],
        weaknesses: [],
        advice: [],
      }
    }
  }
  return null
}

const statusStyle = {
  match: 'border-[#1E5631]/20 bg-[#E6FADD] text-[#1E5631]',
  partial: 'border-amber-200 bg-amber-50 text-amber-800',
  missing: 'border-slate-200 bg-slate-100 text-slate-600',
}

// Đảm bảo dữ liệu luôn là mảng hợp lệ
const safeArray = (value) => {
  return Array.isArray(value) ? value : []
}

// Tạo key ưu tiên theo ID hoặc thuộc tính định danh
const getItemKey = (item, index, prefix = 'item') => {
  if (typeof item === 'string') {
    return `${prefix}-${item}`
  }

  if (item && typeof item === 'object') {
    return (
      item.id ??
      item.key ??
      item.name ??
      item.label ??
      item.title ??
      `${prefix}-${index}`
    )
  }

  return `${prefix}-${index}`
}

function MetaItem({ label, children }) {
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap text-xs text-[#46513E] sm:text-sm">
      <span className="font-semibold text-[#1A241E]">{label}:</span>
      <span>{children}</span>
    </span>
  )
}

function InsightList({ items, type }) {
  const positive = type === 'positive'
  const advice = type === 'advice'
  const safeItems = safeArray(items)

  if (safeItems.length === 0) {
    return (
      <p className="text-xs italic text-slate-400 sm:text-sm">
        Chưa có dữ liệu phân tích.
      </p>
    )
  }

  return (
    <ul className="space-y-1.5">
      {safeItems.map((item, index) => {
        const content =
          typeof item === 'string'
            ? item
            : item?.content ?? item?.description ?? item?.title ?? ''

        return (
          <li
            key={getItemKey(item, index, type)}
            className="flex items-start gap-2 text-xs leading-relaxed text-[#26352B] sm:text-sm"
          >
            <span
              className={`mt-px shrink-0 font-bold ${
                positive ? 'text-[#1E5631]' : advice ? 'text-amber-600' : 'text-red-600'
              }`}
            >
              {positive ? '✓' : advice ? '→' : '×'}
            </span>

            <span>{content}</span>
          </li>
        )
      })}
    </ul>
  )
}

export default function JobMatchCard({
  job,
  analysisId,
  isSaved = false,
  isSaving = false,
  onToggleSave,
  isApplied = false,
  onApply,
}) {
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false)
  const [loadingExplain, setLoadingExplain] = useState(false)
  const [explainError, setExplainError] = useState('')
  const [fetchedAnalysis, setFetchedAnalysis] = useState(null)

  // Phòng vệ khi job không có dữ liệu
  if (!job) return null

  // Chuẩn hóa điểm matching
  const numericScore = Number(job.match)
  const score = Number.isFinite(numericScore) ? numericScore : 0
  const displayScore = score.toFixed(1)

  const analysis = fetchedAnalysis || parseJobAnalysis(job.analysis)

  const handleToggleAnalysis = async () => {
    const nextOpen = !isAnalysisOpen
    setIsAnalysisOpen(nextOpen)
    if (nextOpen && !analysis && analysisId && (job.jobId || job.id) && !loadingExplain) {
      setLoadingExplain(true)
      setExplainError('')
      try {
        const res = await explainMatchedJob(analysisId, job.jobId || job.id)
        const parsed = parseJobAnalysis(res?.ai_feedback)
        if (parsed) {
          setFetchedAnalysis(parsed)
        } else {
          setExplainError('Không nhận được nội dung giải thích từ máy chủ.')
        }
      } catch (err) {
        setExplainError(err?.message || 'Không thể tải phân tích AI cho công việc này.')
      } finally {
        setLoadingExplain(false)
      }
    }
  }

  // Chuẩn hóa dữ liệu đối sánh kỹ năng
  const evidence = safeArray(
    job.skillEvidence ??
    safeArray(job.tags).map((label, index) => ({
      label,
      status: index < 2 ? 'match' : 'partial',
    }))
  )

  return (
    <article className="w-full min-w-0 rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-4 shadow-sm transition hover:border-[#1E5631]/35 hover:shadow-md sm:p-5">
      {/* Tên công việc và điểm matching */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="break-words text-base font-extrabold leading-snug text-[#1A241E] sm:text-lg">
            #{job.rank || 1}. {job.title || 'Chưa cập nhật tên công việc'}
          </h3>

          <p className="mt-1 text-xs font-medium leading-relaxed text-[#46513E] sm:text-sm">
            {job.company || 'Chưa cập nhật công ty'}
          </p>
        </div>

        <span className="shrink-0 rounded-2xl border border-[#1E5631]/20 bg-[#E6FADD] px-3.5 py-1.5 text-xs font-extrabold tabular-nums text-[#1E5631] sm:text-sm">
          {displayScore} / 100
        </span>
      </div>

      {/* Thông tin công việc */}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 border-b border-dashed border-[#1E5631]/15 pb-3">
        <MetaItem label="Địa điểm">
          {job.location || 'Chưa cập nhật'}
        </MetaItem>

        <MetaItem label="Mức lương">
          {job.salary || 'Thỏa thuận'}
        </MetaItem>

        <MetaItem label="Kinh nghiệm">
          {job.experience || 'Không yêu cầu'}
        </MetaItem>

        <MetaItem label="Bằng cấp">
          {job.education || 'Không yêu cầu'}
        </MetaItem>
      </div>

      {/* Kỹ năng */}
      <div className="mt-3">
        <p className="mb-2 text-xs font-bold text-[#1A241E] sm:text-sm">
          Kỹ năng
        </p>

        {(() => {
          const matchedList = Array.isArray(job.matchedSkills) && job.matchedSkills.length > 0
            ? job.matchedSkills
            : evidence.filter((s) => typeof s === 'string' || s?.status === 'match').map((s) => (typeof s === 'string' ? s : s?.label ?? s?.name ?? '')).filter(Boolean)
          const missingList = Array.isArray(job.missingSkills) && job.missingSkills.length > 0
            ? job.missingSkills
            : evidence.filter((s) => s && typeof s === 'object' && s.status === 'missing').map((s) => s?.label ?? s?.name ?? '').filter(Boolean)

          if (matchedList.length === 0 && missingList.length === 0) {
            return (
              <p className="text-xs italic text-slate-500 sm:text-sm">
                Không yêu cầu kỹ năng bắt buộc.
              </p>
            )
          }

          return (
            <div className="flex flex-wrap gap-2">
              {matchedList.map((label, index) => (
                <span
                  key={getItemKey(label, index, 'matched')}
                  className={`rounded-full border px-3 py-1 text-xs font-medium ${statusStyle.match}`}
                >
                  ✓ {label}
                </span>
              ))}
              {missingList.map((label, index) => (
                <span
                  key={getItemKey(label, index, 'missing')}
                  className={`rounded-full border px-3 py-1 text-xs font-medium ${statusStyle.missing}`}
                >
                  × {label}
                </span>
              ))}
            </div>
          )
        })()}
      </div>

      {/* Các nút chức năng */}
      <div className="mt-4 flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-between">
        <button
          type="button"
          onClick={handleToggleAnalysis}
          aria-expanded={isAnalysisOpen}
          className="inline-flex min-h-9 items-center justify-center self-start rounded-full border border-[#1E5631]/25 bg-white px-4 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF]"
        >
          {isAnalysisOpen
            ? 'Thu gọn giải thích'
            : 'Xem giải thích chi tiết'}
        </button>

        <div className="flex flex-wrap items-center gap-2">
          {(job?.jobId || job?.id) && typeof onApply === 'function' && (
            <button
              type="button"
              disabled={isApplied}
              onClick={onApply}
              className={`inline-flex min-h-9 items-center justify-center rounded-full px-4 py-1.5 text-xs font-semibold transition ${
                isApplied
                  ? 'border border-emerald-200 bg-emerald-50 text-emerald-700 cursor-default'
                  : 'bg-[#1E5631] text-white hover:bg-[#174426] cursor-pointer'
              }`}
            >
              {isApplied ? '✓ Đã ứng tuyển' : 'Ứng tuyển'}
            </button>
          )}

          {(job?.jobId || job?.id) && typeof onToggleSave === 'function' && (
            <button
              type="button"
              disabled={isSaving}
              onClick={onToggleSave}
              aria-pressed={isSaved}
              className={`inline-flex min-h-9 items-center justify-center rounded-full border px-4 py-1.5 text-xs font-semibold transition disabled:opacity-50 ${
                isSaved
                  ? 'border-[#1E5631] bg-[#E6FADD] text-[#1E5631]'
                  : 'border-[#1E5631]/25 bg-white text-[#1E5631] hover:bg-[#F2FAEF]'
              }`}
            >
              {isSaving ? 'Đang xử lý...' : isSaved ? 'Đã lưu' : 'Lưu việc làm'}
            </button>
          )}

          {job?.jobId || job?.id ? (
            <Link
              to={`/jobs?jobId=${encodeURIComponent(job.jobId || job.id)}`}
              style={{ color: '#FFFFFF' }}
              className="inline-flex min-h-9 items-center justify-center rounded-full bg-[#1E5631] px-4 py-1.5 text-xs font-semibold !text-white transition hover:bg-[#174426]"
            >
              Xem chi tiết công việc →
            </Link>
          ) : (
            <button
              type="button"
              disabled
              className="inline-flex min-h-9 items-center justify-center rounded-full bg-[#1E5631] px-4 py-1.5 text-xs font-semibold text-white opacity-50"
            >
              Xem chi tiết công việc
            </button>
          )}
        </div>
      </div>

      {/* Khu vực giải thích chi tiết */}
      {isAnalysisOpen && (
        <div className="mt-4 rounded-2xl border border-[#1E5631]/10 bg-white p-3.5 sm:p-4">
          {loadingExplain ? (
            <div className="rounded-xl border border-[#1E5631]/10 bg-[#F8FAFC] px-3 py-5 text-center text-xs font-medium text-slate-500 sm:text-sm">
              Đang tạo phân tích chi tiết bằng AI...
            </div>
          ) : explainError ? (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-4 text-center text-xs font-medium text-red-600 sm:text-sm">
              {explainError}
            </div>
          ) : analysis ? (
            <>
              {/* Lý giải điểm số */}
              <section className="rounded-2xl border-l-4 border-[#1E5631] bg-[#F2FAEF] p-3.5">
                <h4 className="text-xs font-bold text-[#1E5631] sm:text-sm">
                  Lý giải điểm số ({displayScore}/100)
                </h4>

                <p className="mt-1.5 text-xs leading-relaxed text-[#26352B] sm:text-sm">
                  {analysis.scoreReason ||
                    'Chưa có nội dung lý giải điểm số cho vị trí này.'}
                </p>
              </section>

              {/* Điểm mạnh và điểm yếu */}
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                <section className="rounded-2xl border border-[#1E5631]/20 bg-[#F2FAEF] p-3.5">
                  <h4 className="mb-2 text-xs font-bold text-[#1E5631] sm:text-sm">
                    Điểm mạnh
                  </h4>

                  <InsightList
                    items={analysis.strengths}
                    type="positive"
                  />
                </section>

                <section className="rounded-2xl border border-red-200 bg-red-50/70 p-3.5">
                  <h4 className="mb-2 text-xs font-bold text-red-700 sm:text-sm">
                    Điểm yếu
                  </h4>

                  <InsightList
                    items={analysis.weaknesses}
                    type="negative"
                  />
                </section>
              </div>

              {/* Gợi ý cải thiện */}
              <section className="mt-3 rounded-2xl border border-amber-200 bg-amber-50/70 p-3.5">
                <h4 className="mb-2 text-xs font-bold text-amber-800 sm:text-sm">
                  Lời khuyên cải thiện
                </h4>

                <InsightList
                  items={analysis.advice}
                  type="advice"
                />
              </section>
            </>
          ) : (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-3 py-4 text-center">
              <p className="text-xs font-semibold text-slate-600 sm:text-sm">
                Chưa có phân tích AI cho công việc này.
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Hệ thống chưa nhận được kết quả phân tích từ máy chủ.
              </p>
            </div>
          )}
        </div>
      )}
    </article>
  )
}
