
import MatchingJobs from './MatchingJobs'

const defaultDetectedSkills = [
  'bi', 'desktop', 'financial modeling', 'looker', 'microsoft',
  'microsoft sql server', 'netsuite', 'numpy', 'oracle', 'python',
  'sap erp', 'sql', 'sql server', 'tableau', 'vba',
]

const defaultStrengths = [
  'Nền tảng tài chính vững chắc kết hợp kỹ năng phân tích dữ liệu hiện đại, tạo lợi thế khi ứng tuyển các vị trí phân tích.',
  'Kinh nghiệm thực tế giúp thể hiện khả năng vận dụng kiến thức và phối hợp trong môi trường làm việc.',
  'CV có các kỹ năng chuyên môn và công cụ phù hợp với nhóm công việc mục tiêu.',
]

const defaultWeaknesses = [
  'Một số mục kinh nghiệm chưa thể hiện rõ kết quả bằng số liệu định lượng.',
  'Kết quả học tập hoặc chứng chỉ chuyên môn cần được trình bày cụ thể hơn để tăng độ tin cậy.',
  'Nội dung CV nên làm rõ cấp độ thành thạo và thời gian sử dụng các kỹ năng quan trọng.',
]

const defaultRecommendations = [
  'Bổ sung chức danh công việc mong muốn ngay đầu CV và điều chỉnh nội dung theo từng vị trí ứng tuyển.',
  'Hoàn thiện phần học vấn, chứng chỉ và các thành tích có thể kiểm chứng; ưu tiên thông tin liên quan trực tiếp đến vị trí mục tiêu.',
  'Viết lại phần kinh nghiệm theo cấu trúc hành động – kết quả, bổ sung số liệu và công cụ đã sử dụng.',
]

// Đảm bảo dữ liệu luôn là mảng trước khi render
const safeArray = (value, fallback = []) => {
  return Array.isArray(value) ? value : fallback
}

// Tạo key ổn định cho từng nội dung
const getItemKey = (item, index) => {
  if (typeof item === 'string') {
    return item
  }

  if (item && typeof item === 'object') {
    return (
      item.id ??
      item.key ??
      item.title ??
      item.name ??
      `insight-${index}`
    )
  }

  return `insight-${index}`
}

function ScoreBadge({ score }) {
  const numericScore = Number(score)
  const displayScore = Number.isFinite(numericScore)
    ? numericScore.toFixed(1)
    : '—'

  return (
    <div className="flex h-[58px] w-[58px] shrink-0 flex-col items-center justify-center rounded-full bg-[#2875F0] text-white shadow-sm sm:h-[64px] sm:w-[64px]">
      <span className="text-xl font-extrabold leading-none sm:text-2xl">
        {displayScore}
      </span>

      <span className="mt-1 text-[8px] font-semibold uppercase tracking-wide">
        Điểm phù hợp
      </span>
    </div>
  )
}

function InsightPanel({ title, icon, items, tone }) {
  const tones = {
    positive: 'border-[#A7F3C0] bg-[#F0FCF4] text-[#168344]',
    negative: 'border-[#FFC7C7] bg-[#FFF4F4] text-[#D93636]',
    advice: 'border-[#FFE3A1] bg-[#FFFBED] text-[#B7791F]',
  }

  const marks = {
    positive: '✓',
    negative: '×',
    advice: '→',
  }

  // Phòng vệ khi dữ liệu API trả về null hoặc không phải mảng
  const safeItems = safeArray(items)

  return (
    <section
      className={`min-w-0 rounded-lg border p-3 sm:p-4 ${
        tones[tone] || tones.positive
      }`}
    >
      <h3 className="mb-2 flex items-center gap-1.5 text-xs font-extrabold sm:text-sm">
        <span aria-hidden="true">{icon}</span>
        {title}
      </h3>

      {safeItems.length > 0 ? (
        <ul className="space-y-2">
          {safeItems.map((item, index) => {
            const content =
              typeof item === 'string'
                ? item
                : item?.content ?? item?.description ?? item?.title ?? ''

            return (
              <li
                key={getItemKey(item, index)}
                className="flex min-w-0 items-start gap-2 text-[11px] leading-relaxed text-[#38443B] sm:text-xs"
              >
                <span
                  className={`shrink-0 font-bold ${
                    tone === 'positive'
                      ? 'text-[#20A45A]'
                      : tone === 'negative'
                        ? 'text-[#E34C4C]'
                        : 'text-[#D99A20]'
                  }`}
                >
                  {marks[tone] || '•'}
                </span>

                <span>{content}</span>
              </li>
            )
          })}
        </ul>
      ) : (
        <p className="text-[11px] italic leading-relaxed text-gray-400 sm:text-xs">
          Chưa có dữ liệu.
        </p>
      )}
    </section>
  )
}

export default function CVAnalysisOverview({
  score = 80.3,
  education = '2 - Đại học / Cử nhân (Bachelor)',
  experience = '4 năm',
  suitableJobs = 13,

  // Cho phép nhận dữ liệu thực tế từ API
  detectedSkills = defaultDetectedSkills,
  strengths = defaultStrengths,
  weaknesses = defaultWeaknesses,
  recommendations = defaultRecommendations,
}) {
  const safeSkills = safeArray(detectedSkills)
  const safeStrengths = safeArray(strengths)
  const safeWeaknesses = safeArray(weaknesses)
  const safeRecommendations = safeArray(recommendations)

  return (
    <div className="w-full min-w-0 space-y-5">
      {/* Tổng quan CV */}
      <section className="rounded-xl border border-[#E1E8EF] bg-white p-4 shadow-sm sm:p-5">
        <header className="flex items-center justify-between gap-3 border-b border-[#E8EDF2] pb-3">
          <div className="min-w-0">
            <h1 className="text-sm font-extrabold text-[#1A241E] sm:text-base">
              🎯 Đánh Giá Tổng Quan Hồ Sơ CV
            </h1>

            <p className="mt-1 text-[10px] leading-relaxed text-slate-500 sm:text-xs">
              Học vấn: {education} | Kinh nghiệm: {experience} | Tìm thấy{' '}
              {suitableJobs ?? 0} việc làm phù hợp
            </p>
          </div>

          <ScoreBadge score={score} />
        </header>

        {/* Nhận xét tổng quan */}
        <div className="mt-3 rounded-md border-l-[3px] border-[#3478F6] bg-[#EFF6FF] px-3 py-3 text-[11px] italic leading-relaxed text-[#365987] sm:px-4 sm:text-xs">
          Đây là kết quả đánh giá mức độ tương thích giữa hồ sơ và nhóm vị trí tuyển dụng. CV có nền tảng chuyên môn cùng các kỹ năng liên quan; để tăng khả năng cạnh tranh, bạn nên làm rõ thành tựu, phạm vi công việc và kết quả đạt được bằng dữ liệu cụ thể.
        </div>

        {/* Kỹ năng */}
        <section className="mt-4">
          <h2 className="mb-2 text-xs font-extrabold text-[#27352B] sm:text-sm">
            💡 Kỹ Năng Hệ Thống Nhận Diện Được Từ CV:
          </h2>

          {safeSkills.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {safeSkills.map((skill, index) => {
                const skillName =
                  typeof skill === 'string'
                    ? skill
                    : skill?.name ?? skill?.label ?? ''

                return (
                  <span
                    key={getItemKey(skill, index)}
                    className="rounded border border-[#A7EBC1] bg-[#E9FFF1] px-2 py-1 text-[10px] font-medium text-[#26804B]"
                  >
                    {skillName}
                  </span>
                )
              })}
            </div>
          ) : (
            <p className="text-xs italic text-gray-400">
              Chưa nhận diện được kỹ năng từ CV.
            </p>
          )}
        </section>

        {/* Điểm mạnh và điểm yếu */}
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
          <InsightPanel
            title="Điểm Mạnh Của CV"
            icon="🌟"
            items={safeStrengths}
            tone="positive"
          />

          <InsightPanel
            title="Điểm Yếu & Khoảng Trống"
            icon="⚠️"
            items={safeWeaknesses}
            tone="negative"
          />
        </div>

        {/* Lời khuyên */}
        <div className="mt-3">
          <InsightPanel
            title="Lời Khuyên Cải Thiện Hồ Sơ & Lộ Trình Học Tập"
            icon="🚀"
            items={safeRecommendations}
            tone="advice"
          />
        </div>
      </section>

      {/* Danh sách việc làm */}
      <MatchingJobs />
    </div>
  )
}
