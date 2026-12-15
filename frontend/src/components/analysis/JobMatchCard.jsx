
import { useState } from 'react'
import { explainMatchedJob } from '../../services/resumeService'

const statusStyle = {
  match: 'border-[#B8EBCB] bg-[#E6F9ED] text-[#368B57]',
  partial: 'border-[#F8D978] bg-[#FFF4C9] text-[#A77912]',
  missing: 'border-[#D9E1EA] bg-[#F0F3F7] text-[#8290A0]',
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

function MetaItem({ icon, children }) {
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap text-[10px] text-slate-500 sm:text-[11px]">
      <span aria-hidden="true">{icon}</span>
      {children}
    </span>
  )
}

function InsightList({ items, type }) {
  const positive = type === 'positive'
  const safeItems = safeArray(items)

  if (safeItems.length === 0) {
    return (
      <p className="text-[10px] italic text-slate-400 sm:text-[11px]">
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
            className="flex items-start gap-1.5 text-[10px] leading-relaxed text-slate-700 sm:text-[11px]"
          >
            <span
              className={`mt-px shrink-0 font-bold ${positive ? 'text-[#35A96A]' : 'text-[#E34C4C]'
                }`}
            >
              {positive ? '✓' : '×'}
            </span>

            <span>{content}</span>
          </li>
        )
      })}
    </ul>
  )
}

export default function JobMatchCard({ job, onViewDetails }) {
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false)

  // Phòng vệ khi job không có dữ liệu
  if (!job) return null

  // Chuẩn hóa điểm matching
  const numericScore = Number(job.match)
  const score = Number.isFinite(numericScore) ? numericScore : 0
  const displayScore = score.toFixed(1)

  // Chỉ sử dụng phân tích thực tế từ API, không tự động thay bằng dữ liệu mẫu
  const analysis =
    job.analysis && typeof job.analysis === 'object'
      ? job.analysis
      : null

  // Chuẩn hóa dữ liệu đối sánh kỹ năng
  const evidence = safeArray(
    job.skillEvidence ??
    safeArray(job.tags).map((label, index) => ({
      label,
      status: index < 2 ? 'match' : 'partial',
    }))
  )

  return (
    <article className="w-full min-w-0 rounded-xl border border-[#DCE5F0] bg-white p-3 shadow-sm transition hover:border-[#8CB5FF] hover:shadow-md sm:p-4">
      {/* Tên công việc và điểm matching */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="break-words text-[13px] font-extrabold leading-snug text-[#202B3A] sm:text-sm">
            #{job.rank || 1}. {job.title || 'Chưa cập nhật tên công việc'}
          </h3>

          <p className="mt-1 flex items-center gap-1 text-[10px] leading-relaxed text-slate-500 sm:text-[11px]">
            <span aria-hidden="true">🏢</span>
            <span className="break-words">
              {job.company || 'Chưa cập nhật công ty'}
            </span>
          </p>
        </div>

        <span className="shrink-0 rounded-md border border-[#B8D5FF] bg-[#EAF3FF] px-2.5 py-1.5 text-xs font-extrabold tabular-nums text-[#2868C7] sm:text-sm">
          {displayScore} / 100
        </span>
      </div>

      {/* Thông tin công việc */}
      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-dashed border-slate-200 pb-2.5">
        <MetaItem icon="📍">
          {job.location || 'Chưa cập nhật'}
        </MetaItem>

        <MetaItem icon="💰">
          {job.salary || 'Thỏa thuận'}
        </MetaItem>

        <MetaItem icon="⏱️">
          Kinh nghiệm: {job.experience || 'Không yêu cầu'}
        </MetaItem>

        <MetaItem icon="🎓">
          Bằng cấp: {job.education || 'Không yêu cầu'}
        </MetaItem>
      </div>

      {/* Đối sánh kỹ năng */}
      <div className="mt-2.5">
        <p className="mb-2 text-[10px] font-semibold text-slate-600 sm:text-[11px]">
          Đối sánh kỹ năng (Skill Graph Evidence):
        </p>

        {evidence.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            {evidence.map((skill, index) => {
              const label =
                typeof skill === 'string'
                  ? skill
                  : skill?.label ?? skill?.name ?? ''

              const status =
                typeof skill === 'object' && skill
                  ? skill.status
                  : 'match'

              return (
                <span
                  key={getItemKey(skill, index, 'skill')}
                  className={`rounded border px-2 py-1 text-[9px] font-medium sm:text-[10px] ${statusStyle[status] || statusStyle.match
                    }`}
                >
                  {status === 'match'
                    ? '✓'
                    : status === 'partial'
                      ? '≋'
                      : status === 'missing'
                        ? '×'
                        : '✓'}{' '}
                  {label}
                </span>
              )
            })}
          </div>
        ) : (
          <p className="text-[10px] italic text-slate-400">
            Chưa có dữ liệu đối sánh kỹ năng.
          </p>
        )}
      </div>

      {/* Các nút chức năng */}
      <div className="mt-3 flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-between">
        <button
          type="button"
          onClick={() => setIsAnalysisOpen((value) => !value)}
          aria-expanded={isAnalysisOpen}
          className="inline-flex min-h-8 items-center justify-center gap-1.5 self-start rounded-md border border-[#A8D5FF] bg-[#F0F8FF] px-3 py-1.5 text-[10px] font-bold text-[#2674C8] transition hover:bg-[#E1F0FF] sm:text-[11px]"
        >
          <span aria-hidden="true">
            {isAnalysisOpen ? '🔼' : '🔽'}
          </span>

          {isAnalysisOpen
            ? 'Thu Gọn Giải Thích'
            : 'Xem Giải Thích Chi Tiết (AI)'}
        </button>

        <button
          type="button"
          onClick={() => onViewDetails?.(job)}
          className="inline-flex min-h-8 items-center justify-center rounded-md border border-[#B8D5FF] bg-[#F5F9FF] px-3 py-1.5 text-[10px] font-bold text-[#2868C7] transition hover:bg-[#E8F1FF] sm:text-[11px]"
        >
          Xem Tin Tuyển Dụng & Ứng Tuyển ↗
        </button>
      </div>

      {/* Khu vực giải thích chi tiết */}
      {isAnalysisOpen && (
        <div className="mt-3 rounded-lg bg-[#F7F9FC] p-2.5 sm:p-3.5">
          {analysis ? (
            <>
              {/* Lý giải điểm số */}
              <section className="rounded-md border-l-[3px] border-[#3478F6] bg-[#EEF5FF] p-3">
                <h4 className="text-[11px] font-extrabold text-[#2D5FAD] sm:text-xs">
                  📊 Lý giải điểm số ({displayScore}/100):
                </h4>

                <p className="mt-1 text-[10px] leading-relaxed text-slate-700 sm:text-[11px]">
                  {analysis.scoreReason ||
                    'Chưa có nội dung lý giải điểm số cho vị trí này.'}
                </p>
              </section>

              {/* Điểm mạnh và điểm yếu */}
              <div className="mt-2.5 grid grid-cols-1 gap-2.5 md:grid-cols-2">
                <section className="rounded-lg border border-[#A8F0C3] bg-[#F0FCF4] p-3">
                  <h4 className="mb-2 text-[11px] font-extrabold text-[#21834B] sm:text-xs">
                    ✓ Điểm Mạnh Với Vị Trí Này
                  </h4>

                  <InsightList
                    items={analysis.strengths}
                    type="positive"
                  />
                </section>

                <section className="rounded-lg border border-[#FFC5C5] bg-[#FFF4F4] p-3">
                  <h4 className="mb-2 text-[11px] font-extrabold text-[#D13F3F] sm:text-xs">
                    × Điểm Yếu / Kỹ Năng Thiếu
                  </h4>

                  <InsightList
                    items={analysis.weaknesses}
                    type="negative"
                  />
                </section>
              </div>

              {/* Gợi ý cải thiện */}
              <section className="mt-2.5 rounded-lg border border-[#FFE39A] bg-[#FFFBED] p-3">
                <h4 className="mb-2 text-[11px] font-extrabold text-[#B7791F] sm:text-xs">
                  💡 Gợi Ý Cải Thiện Để Ứng Tuyển Thành Công Công Việc Này:
                </h4>

                <InsightList
                  items={analysis.advice}
                  type="negative"
                />
              </section>
            </>
          ) : (
            <div className="rounded-md border border-dashed border-slate-300 bg-white px-3 py-4 text-center">
              <p className="text-xs font-semibold text-slate-600">
                Chưa có phân tích AI cho công việc này.
              </p>
              <p className="mt-1 text-[10px] text-slate-400">
                Hệ thống chưa nhận được kết quả phân tích từ máy chủ.
              </p>
            </div>
          )}
        </div>
      )}
    </article>
  )
}
