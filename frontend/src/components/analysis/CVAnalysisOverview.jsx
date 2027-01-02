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
    <div className="flex h-[64px] min-w-[118px] shrink-0 flex-col items-center justify-center rounded-2xl border border-[#1E5631]/20 bg-[#E6FADD] px-4 text-center sm:h-[68px]">
      <span className="text-xl font-extrabold leading-none text-[#1E5631] sm:text-2xl">
        {displayScore}
      </span>
      <span className="mt-1 text-[11px] font-semibold text-[#1E5631]/85">
        Điểm trung bình
      </span>
    </div>
  )
}

function InsightPanel({ title, items, tone }) {
  const tones = {
    positive: 'border-[#1E5631]/20 bg-[#F2FAEF] text-[#1E5631]',
    negative: 'border-red-200 bg-red-50/70 text-red-700',
    advice: 'border-amber-200 bg-amber-50/70 text-amber-800',
  }

  const marks = {
    positive: '✓',
    negative: '×',
    advice: '→',
  }

  const safeItems = safeArray(items)

  return (
    <section
      className={`min-w-0 rounded-2xl border p-4 sm:p-5 ${tones[tone] || tones.positive}`}
    >
      <h3 className="mb-2.5 text-sm font-bold sm:text-base">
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
                className="flex min-w-0 items-start gap-2 text-xs leading-relaxed text-[#26352B] sm:text-sm"
              >
                <span
                  className={`shrink-0 font-bold ${tone === 'positive'
                    ? 'text-[#1E5631]'
                    : tone === 'negative'
                      ? 'text-red-600'
                      : 'text-amber-600'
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
        <p className="text-xs italic leading-relaxed text-gray-400 sm:text-sm">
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

function formatDetectedEducation(raw) {
  if (!raw) return 'Chưa xác định'
  const str = String(raw).trim()
  if (!str) return 'Chưa xác định'
  const mapped = EDU_LABEL_MAP[str.toUpperCase()]
  if (mapped) return mapped
  return str
    .replace(/^\d+\s*-\s*/, '')
    .replace(/\([^)]*\)/g, '')
    .replace(/\([^)]*$/g, '')
    .split('/')[0]
    .trim() || 'Chưa xác định'
}

export default function CVAnalysisOverview({
  analysisResult = null,
  uploadMeta = null,
  onReset,
}) {
  const evaluation = analysisResult?.evaluation || {}
  const score = evaluation.overall_score ?? null
  const aiSummary = evaluation.ai_summary || ''
  const rawEducation =
    uploadMeta?.detected_education ||
    uploadMeta?.parsed_education_level ||
    uploadMeta?.education_level
  const education = formatDetectedEducation(rawEducation)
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
  const scannedJobs = analysisResult?.total_jobs_scanned ?? suitableJobs

  return (
    <div className="w-full min-w-0 space-y-5">
      {/* Tổng quan CV */}
      <section className="rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-5 shadow-sm sm:p-6">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#1E5631]/10 pb-4">
          <div className="min-w-0 flex-1">
            <h1 className="text-lg font-extrabold text-[#1E5631] sm:text-xl">
              Đánh giá tổng quan
            </h1>

            <p className="mt-1.5 text-xs leading-relaxed text-[#46513E] sm:text-sm">
              Học vấn: {education} · Kinh nghiệm: {experience}
            </p>
          </div>

          <div className="flex shrink-0 items-center gap-3">
            <div className="flex h-[64px] min-w-[118px] flex-col items-center justify-center rounded-2xl border border-[#1E5631]/20 bg-white px-4 text-center sm:h-[68px]">
              <span className="text-xl font-extrabold leading-none text-[#1E5631] sm:text-2xl">
                {scannedJobs}
              </span>
              <span className="mt-1 text-[11px] font-semibold text-[#46513E]">
                Việc đã phân tích
              </span>
            </div>

            <ScoreBadge score={scannedJobs === 0 ? null : score} />
          </div>
        </header>

        {/* Nhận xét tổng quan */}
        <div className="mt-4 rounded-2xl border-l-4 border-[#1E5631] bg-[#F2FAEF] px-4 py-3.5 text-xs leading-relaxed text-[#1A241E] sm:text-sm">
          {aiSummary || 'Chưa có nhận xét tổng quan từ AI cho phiên phân tích này.'}
        </div>

        {/* Kỹ năng */}
        <section className="mt-5">
          <h2 className="mb-2.5 text-sm font-bold text-[#1A241E] sm:text-base">
            Kỹ năng nhận diện được
          </h2>

          {safeSkills.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {safeSkills.map((skillName, index) => (
                <span
                  key={getItemKey(skillName, index)}
                  className="rounded-full border border-[#1E5631]/20 bg-[#E6FADD] px-3 py-1 text-xs font-semibold text-[#1E5631]"
                >
                  {skillName}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-xs italic text-gray-400 sm:text-sm">
              Chưa nhận diện được kỹ năng từ CV.
            </p>
          )}
        </section>

        {/* Điểm mạnh và điểm yếu */}
        <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2">
          <InsightPanel
            title="Điểm mạnh"
            items={safeStrengths}
            tone="positive"
          />

          <InsightPanel
            title="Điểm yếu"
            items={safeWeaknesses}
            tone="negative"
          />
        </div>

        {/* Lời khuyên */}
        <div className="mt-4">
          <InsightPanel
            title="Lời khuyên cải thiện"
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

      {/* Nút phân tích CV khác */}
      {typeof onReset === 'function' && (
        <div className="flex justify-center pt-2 pb-4">
          <button
            type="button"
            onClick={() => {
              window.scrollTo({ top: 0, behavior: 'smooth' })
              onReset()
            }}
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
      )}
    </div>
  )
}