import MatchingJobs from './MatchingJobs'

// Đảm bảo dữ liệu luôn là mảng trước khi render
const safeArray = (value, fallback = []) => {
  return Array.isArray(value) ? value : fallback
}

// Tạo key ổn định cho từng nội dung
const getItemKey = (item, index) => {
  if (typeof item === 'string') {
    return `${item}-${index}`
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

function formatSalary(item) {
  if (item?.is_salary_negotiable) return 'Thỏa thuận'
  const min = Number(item?.salary_min)
  const max = Number(item?.salary_max)
  const toMillion = (val) => (val >= 1000000 ? Math.round(val / 1000000) : val)
  if (min > 0 && max > 0) return `${toMillion(min)}–${toMillion(max)} triệu`
  if (min > 0) return `Từ ${toMillion(min)} triệu`
  if (max > 0) return `Đến ${toMillion(max)} triệu`
  return 'Thỏa thuận'
}

function ScoreBadge({ score }) {
  const numericScore = score === null || score === undefined ? Number.NaN : Number(score)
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

  const safeItems = safeArray(items)

  return (
    <section
      className={`min-w-0 rounded-lg border p-3 sm:p-4 ${tones[tone] || tones.positive}`}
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
                  className={`shrink-0 font-bold ${tone === 'positive'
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

const EDU_LABEL_MAP = {
  HIGH_SCHOOL: 'THPT',
  ASSOCIATE: 'Cao đẳng',
  BACHELOR: 'Đại học',
  MASTER: 'Thạc sĩ',
  DOCTORATE: 'Tiến sĩ',
  NONE: 'Không yêu cầu',
}

function formatJobExperience(years) {
  if (years == null || Number.isNaN(Number(years)) || Number(years) <= 0) {
    return 'Không yêu cầu'
  }
  return `Từ ${Number(years)} năm`
}

function formatJobEducation(level) {
  if (!level) return 'Không yêu cầu'
  return EDU_LABEL_MAP[String(level).toUpperCase()] || 'Không yêu cầu'
}

export default function CVAnalysisOverview({
  analysisResult = null,
  uploadMeta = null,
  onReset,
}) {
  const evaluation = analysisResult?.evaluation || {}
  const score = evaluation.overall_score ?? null
  const aiSummary = evaluation.ai_summary || ''
  const education =
    uploadMeta?.detected_education ||
    uploadMeta?.parsed_education_level ||
    uploadMeta?.education_level ||
    'Chưa xác định'
  const yearsExp =
    uploadMeta?.detected_years_experience ??
    uploadMeta?.parsed_years_experience
  const experience =
    yearsExp !== undefined && yearsExp !== null
      ? `${yearsExp} năm`
      : 'Chưa xác định'

  const dbSkills = safeArray(uploadMeta?.resume?.skills ?? uploadMeta?.extracted_skills)
    .map((s) => (typeof s === 'string' ? s : s?.skill_name || s?.raw_skill_text || ''))
    .filter(Boolean)
  const rawExtractedSkills = safeArray(uploadMeta?.extracted_skills_raw)
    .filter((s) => typeof s === 'string' && s.trim())
  const seenSkillKeys = new Set()
  const safeSkills = [...dbSkills, ...rawExtractedSkills].filter((skill) => {
    const key = skill.trim().toLowerCase()
    if (!key || seenSkillKeys.has(key)) return false
    seenSkillKeys.add(key)
    return true
  })

  const safeStrengths = safeArray(evaluation.strengths)
  const safeWeaknesses = safeArray(evaluation.weaknesses)
  const safeRecommendations = safeArray(evaluation.recommendations)

  const mappedMatchedResults = safeArray(analysisResult?.matched_results).map((item) => ({
    id: item.job_post_id || item.match_id,
    jobId: item.job_post_id,
    title: item.job_title || item.position || 'Chưa cập nhật vị trí',
    company: item.company_name || 'Doanh nghiệp CView',
    location: item.city || 'Toàn quốc',
    salary: formatSalary(item),
    experience: formatJobExperience(item.experience_years_min),
    education: formatJobEducation(item.required_education),
    match: Number(item.overall_score ?? 0),
    category: item.workplace_type || 'Tất cả',
    matchedSkills: safeArray(item.matched_skills),
    missingSkills: safeArray(item.missing_skills),
    skillEvidence: [
      ...safeArray(item.matched_skills).map((skill) => ({
        label: skill,
        status: 'match',
      })),
      ...safeArray(item.missing_skills).map((skill) => ({
        label: skill,
        status: 'missing',
      })),
    ],
    analysis: item.ai_feedback || null,
  }))

  const suitableJobs = analysisResult?.matched_jobs_count ?? mappedMatchedResults.length

  return (
    <div className="w-full min-w-0 space-y-5">
      {/* Tổng quan CV */}
      <section className="rounded-xl border border-[#E1E8EF] bg-white p-4 shadow-sm sm:p-5">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E8EDF2] pb-3">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-sm font-extrabold text-[#1A241E] sm:text-base">
                🎯 Đánh Giá Tổng Quan Hồ Sơ CV
              </h1>
              {typeof onReset === 'function' && (
                <button
                  type="button"
                  onClick={onReset}
                  className="rounded-full border border-[#DCE5F0] bg-[#F8FAFC] px-3 py-1 text-[11px] font-semibold text-[#334155] transition hover:bg-[#E2E8F0]"
                >
                  Phân tích CV khác
                </button>
              )}
            </div>

            <p className="mt-1 text-[10px] leading-relaxed text-slate-500 sm:text-xs">
              Học vấn: {education} | Kinh nghiệm: {experience} | Tìm thấy{' '}
              {suitableJobs} việc làm phù hợp
            </p>
          </div>

          <ScoreBadge score={score} />
        </header>

        {/* Nhận xét tổng quan */}
        <div className="mt-3 rounded-md border-l-[3px] border-[#3478F6] bg-[#EFF6FF] px-3 py-3 text-[11px] italic leading-relaxed text-[#365987] sm:px-4 sm:text-xs">
          {aiSummary || 'Chưa có nhận xét tổng quan từ AI cho phiên phân tích này.'}
        </div>

        {/* Kỹ năng */}
        <section className="mt-4">
          <h2 className="mb-2 text-xs font-extrabold text-[#27352B] sm:text-sm">
            💡 Kỹ Năng Hệ Thống Nhận Diện Được Từ CV:
          </h2>

          {safeSkills.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {safeSkills.map((skillName, index) => (
                <span
                  key={getItemKey(skillName, index)}
                  className="rounded border border-[#A7EBC1] bg-[#E9FFF1] px-2 py-1 text-[10px] font-medium text-[#26804B]"
                >
                  {skillName}
                </span>
              ))}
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
      <MatchingJobs
        analysisId={analysisResult?.analysis_id}
        matchedResults={mappedMatchedResults}
      />
    </div>
  )
}
