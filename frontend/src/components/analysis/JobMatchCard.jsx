
import { useState } from 'react'

const demoAnalysis = {
  scoreReason:
    'Hồ sơ của bạn có mức độ tương thích cao với vị trí này nhờ sự trùng khớp giữa các kỹ năng chuyên môn, kinh nghiệm và yêu cầu tuyển dụng. Điểm số được tổng hợp từ mức độ đáp ứng các tiêu chí quan trọng trong mô tả công việc.',

  strengths: [
    'Có nền tảng và kinh nghiệm liên quan đến một số kỹ năng cốt lõi của vị trí.',
    'Khả năng vận dụng công cụ chuyên môn và xử lý công việc theo quy trình phù hợp với yêu cầu tuyển dụng.',
    'Có tiềm năng phối hợp với các bộ phận liên quan và tiếp tục phát triển chuyên môn.',
  ],

  weaknesses: [
    'Chưa thể hiện đầy đủ kinh nghiệm thực tế với một số công nghệ hoặc công cụ được đề cập trong mô tả công việc.',
    'Thiếu ví dụ cụ thể về dự án, quy mô công việc và kết quả định lượng.',
    'Một số kỹ năng cần được bổ sung để đáp ứng toàn diện hơn yêu cầu của vị trí.',
  ],

  advice: [
    'Bổ sung dự án cá nhân hoặc sản phẩm thực hành liên quan trực tiếp đến các kỹ năng còn thiếu trong mô tả tuyển dụng.',
    'Mô tả rõ vai trò, công cụ sử dụng và kết quả đạt được trong từng kinh nghiệm làm việc.',
    'Điều chỉnh CV theo từ khóa của vị trí ứng tuyển và ưu tiên những minh chứng có thể kiểm chứng.',
  ],
}

const statusStyle = {
  match: 'border-[#B8EBCB] bg-[#E6F9ED] text-[#368B57]',
  partial: 'border-[#F8D978] bg-[#FFF4C9] text-[#A77912]',
  missing: 'border-[#D9E1EA] bg-[#F0F3F7] text-[#8290A0]',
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

  return (
    <ul className="space-y-1.5">
      {items.map((item, index) => (
        <li
          key={index}
          className="flex items-start gap-1.5 text-[10px] leading-relaxed text-slate-700 sm:text-[11px]"
        >
          <span
            className={`mt-px shrink-0 font-bold ${
              positive ? 'text-[#35A96A]' : 'text-[#E34C4C]'
            }`}
          >
            {positive ? '✓' : '×'}
          </span>

          <span>{item}</span>
        </li>
      ))}
    </ul>
  )
}

export default function JobMatchCard({ job, onViewDetails }) {
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false)

  const score = Number(job.match) || 0
  const analysis = job.analysis || demoAnalysis

  const evidence =
    job.skillEvidence ||
    (job.tags || []).map((label, index) => ({
      label,
      status: index < 2 ? 'match' : 'partial',
    }))

  return (
    <article className="w-full min-w-0 rounded-xl border border-[#DCE5F0] bg-white p-3 shadow-sm transition hover:border-[#8CB5FF] hover:shadow-md sm:p-4">
      {/* Tên công việc và điểm matching */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="break-words text-[13px] font-extrabold leading-snug text-[#202B3A] sm:text-sm">
            #{job.rank || 1}. {job.title}
          </h3>

          <p className="mt-1 flex items-center gap-1 text-[10px] leading-relaxed text-slate-500 sm:text-[11px]">
            <span aria-hidden="true">🏢</span>
            <span className="break-words">{job.company}</span>
          </p>
        </div>

        <span className="shrink-0 rounded-md border border-[#B8D5FF] bg-[#EAF3FF] px-2.5 py-1.5 text-xs font-extrabold tabular-nums text-[#2868C7] sm:text-sm">
          {score} / 100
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

        <div className="flex flex-wrap gap-1.5">
          {evidence.map((skill, index) => (
            <span
              key={`${skill.label}-${index}`}
              className={`rounded border px-2 py-1 text-[9px] font-medium sm:text-[10px] ${
                statusStyle[skill.status] || statusStyle.match
              }`}
            >
              {skill.status === 'match'
                ? '✓'
                : skill.status === 'partial'
                  ? '≋'
                  : '×'}{' '}
              {skill.label}
            </span>
          ))}
        </div>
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
            {isAnalysisOpen ? '🔽' : '🔼'}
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
          {/* Lý giải điểm số */}
          <section className="rounded-md border-l-[3px] border-[#3478F6] bg-[#EEF5FF] p-3">
            <h4 className="text-[11px] font-extrabold text-[#2D5FAD] sm:text-xs">
              📊 Lý giải điểm số ({score}/100):
            </h4>

            <p className="mt-1 text-[10px] leading-relaxed text-slate-700 sm:text-[11px]">
              {analysis.scoreReason}
            </p>
          </section>

          {/* Điểm mạnh và điểm yếu */}
          <div className="mt-2.5 grid grid-cols-1 gap-2.5 md:grid-cols-2">
            <section className="rounded-lg border border-[#A8F0C3] bg-[#F0FCF4] p-3">
              <h4 className="mb-2 text-[11px] font-extrabold text-[#21834B] sm:text-xs">
                ✓ Điểm Mạnh Với Vị Trí Này
              </h4>

              <InsightList
                items={analysis.strengths || []}
                type="positive"
              />
            </section>

            <section className="rounded-lg border border-[#FFC5C5] bg-[#FFF4F4] p-3">
              <h4 className="mb-2 text-[11px] font-extrabold text-[#D13F3F] sm:text-xs">
                × Điểm Yếu / Kỹ Năng Thiếu
              </h4>

              <InsightList
                items={analysis.weaknesses || []}
                type="negative"
              />
            </section>
          </div>

          {/* Gợi ý cải thiện */}
          <section className="mt-2.5 rounded-lg border border-[#FFE39A] bg-[#FFFBED] p-3">
            <h4 className="mb-2 text-[11px] font-extrabold text-[#B7791F] sm:text-xs">
              💡 Gợi Ý Cải Thiện Để Ứng Tuyển Thành Công Công Việc Này:
            </h4>

            <ul className="space-y-1.5">
              {(analysis.advice || []).map((item, index) => (
                <li
                  key={index}
                  className="text-[10px] leading-relaxed text-[#75521E] sm:text-[11px]"
                >
                  {item}
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </article>
  )
}
