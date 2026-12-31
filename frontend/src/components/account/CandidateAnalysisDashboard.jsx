import { useMemo } from 'react'
import { getAnalysisAverageScore } from '../../utils/analysisHelpers'

function formatShortDate(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })
}

function ScoreTrendChart({ points = [] }) {
  const width = 420
  const height = 160
  const padL = 32
  const padR = 16
  const padT = 16
  const padB = 28
  const innerW = width - padL - padR
  const innerH = height - padT - padB

  if (points.length === 0) {
    return (
      <div className="flex h-[160px] items-center justify-center rounded-xl border border-dashed border-[#E5DCD4] bg-[#FFFCF7] text-xs text-[#867B74]">
        Chưa có dữ liệu điểm trung bình.
      </div>
    )
  }

  const coords = points.map((pt, idx) => {
    const x =
      points.length === 1
        ? padL + innerW / 2
        : padL + (idx / (points.length - 1)) * innerW
    const clamped = Math.max(0, Math.min(100, pt.score))
    const y = padT + innerH - (clamped / 100) * innerH
    return { ...pt, x, y }
  })

  const linePoints = coords.map((c) => `${c.x},${c.y}`).join(' ')
  const areaPoints = `${coords[0].x},${padT + innerH} ${linePoints} ${coords[coords.length - 1].x},${padT + innerH}`

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="h-[160px] w-full overflow-visible"
      role="img"
      aria-label="Biểu đồ điểm trung bình theo thời gian"
    >
      {[0, 50, 100].map((tick) => {
        const y = padT + innerH - (tick / 100) * innerH
        return (
          <g key={tick}>
            <line
              x1={padL}
              y1={y}
              x2={width - padR}
              y2={y}
              stroke="#EEE8E2"
              strokeDasharray="3 3"
            />
            <text
              x={padL - 6}
              y={y + 3}
              textAnchor="end"
              className="fill-[#9C9189] text-[10px]"
            >
              {tick}
            </text>
          </g>
        )
      })}

      {coords.length > 1 && (
        <>
          <polygon points={areaPoints} fill="#E6FADD" opacity="0.65" />
          <polyline
            fill="none"
            stroke="#1E5631"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={linePoints}
          />
        </>
      )}

      {coords.map((c, idx) => (
        <g key={`${c.label}-${idx}`}>
          <circle
            cx={c.x}
            cy={c.y}
            r="4"
            fill="#1E5631"
            stroke="#FFFFFF"
            strokeWidth="1.5"
          />
          <text
            x={c.x}
            y={Math.max(padT + 8, c.y - 8)}
            textAnchor="middle"
            className="fill-[#1E5631] text-[10px] font-bold"
          >
            {c.score.toFixed(0)}
          </text>
          <text
            x={c.x}
            y={height - 6}
            textAnchor="middle"
            className="fill-[#867B74] text-[9px]"
          >
            {c.label}
          </text>
        </g>
      ))}
    </svg>
  )
}

function FrequencyBarChart({ bars = [] }) {
  const width = 420
  const height = 160
  const padL = 28
  const padR = 12
  const padT = 18
  const padB = 28
  const innerW = width - padL - padR
  const innerH = height - padT - padB

  if (bars.length === 0) {
    return (
      <div className="flex h-[160px] items-center justify-center rounded-xl border border-dashed border-[#E5DCD4] bg-[#FFFCF7] text-xs text-[#867B74]">
        Chưa có lượt phân tích nào.
      </div>
    )
  }

  const maxCount = Math.max(1, ...bars.map((b) => b.count))
  const slotW = innerW / bars.length
  const barW = Math.min(34, Math.max(12, slotW * 0.55))

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="h-[160px] w-full overflow-visible"
      role="img"
      aria-label="Biểu đồ số lượt phân tích theo thời gian"
    >
      <line
        x1={padL}
        y1={padT + innerH}
        x2={width - padR}
        y2={padT + innerH}
        stroke="#EEE8E2"
      />
      {bars.map((b, idx) => {
        const barH = Math.max(6, (b.count / maxCount) * innerH)
        const x = padL + idx * slotW + (slotW - barW) / 2
        const y = padT + innerH - barH
        return (
          <g key={b.label}>
            <rect
              x={x}
              y={y}
              width={barW}
              height={barH}
              rx="6"
              fill="#43A948"
              opacity="0.85"
            />
            <text
              x={x + barW / 2}
              y={y - 5}
              textAnchor="middle"
              className="fill-[#1E5631] text-[10px] font-bold"
            >
              {b.count}
            </text>
            <text
              x={x + barW / 2}
              y={height - 6}
              textAnchor="middle"
              className="fill-[#867B74] text-[9px]"
            >
              {b.label}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

export default function CandidateAnalysisDashboard({
  analyses = [],
  onSelectAnalysis,
}) {
  const { scorePoints, frequencyBars, topJobs } = useMemo(() => {
    const ordered = [...analyses].sort(
      (a, b) => new Date(a.created_at) - new Date(b.created_at)
    )

    const points = ordered
      .map((item) => {
        const avg = getAnalysisAverageScore(item)
        if (avg === null) return null
        return {
          label: formatShortDate(item.created_at),
          score: avg,
        }
      })
      .filter(Boolean)
      .slice(-10)

    const dayMap = new Map()
    ordered.forEach((item) => {
      const dayLabel = formatShortDate(item.created_at) || 'N/A'
      dayMap.set(dayLabel, (dayMap.get(dayLabel) || 0) + 1)
    })
    const bars = Array.from(dayMap.entries())
      .map(([label, count]) => ({ label, count }))
      .slice(-8)

    const allMatched = []
    analyses.forEach((analysis) => {
      const results = Array.isArray(analysis?.matched_results)
        ? analysis.matched_results
        : []
      results.forEach((job) => {
        allMatched.push({
          analysisId: analysis.analysis_id,
          analysisDate: formatShortDate(analysis.created_at),
          jobPostId: job.job_post_id,
          title: job.job_title || job.position || 'Chưa cập nhật vị trí',
          company: job.company_name || 'Doanh nghiệp CView',
          score: Number(job.overall_score ?? 0),
        })
      })
    })
    allMatched.sort((a, b) => b.score - a.score)

    return {
      scorePoints: points,
      frequencyBars: bars,
      topJobs: allMatched.slice(0, 10),
    }
  }, [analyses])

  return (
    <div className="space-y-5">
      {/* 2 biểu đồ thống kê */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="rounded-[20px] border border-[#EEE8E2] bg-white p-5">
          <h3 className="text-sm font-semibold text-[#332B29]">
            Điểm trung bình theo thời gian
          </h3>
          <p className="mt-0.5 text-xs text-[#93877F]">
            Xu hướng điểm phù hợp qua các lượt phân tích CV
          </p>
          <div className="mt-3">
            <ScoreTrendChart points={scorePoints} />
          </div>
        </section>

        <section className="rounded-[20px] border border-[#EEE8E2] bg-white p-5">
          <h3 className="text-sm font-semibold text-[#332B29]">
            Số lượt phân tích theo thời gian
          </h3>
          <p className="mt-0.5 text-xs text-[#93877F]">
            Thống kê tần suất tải và phân tích CV theo ngày
          </p>
          <div className="mt-3">
            <FrequencyBarChart bars={frequencyBars} />
          </div>
        </section>
      </div>

      {/* Top 10 công việc đã fit cao nhất */}
      <section className="rounded-[20px] border border-[#EEE8E2] bg-white p-5 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-semibold text-[#332B29]">
              Top 10 công việc phù hợp cao nhất
            </h3>
            <p className="mt-0.5 text-xs text-[#93877F]">
              Tổng hợp từ tất cả các lượt phân tích CV của bạn
            </p>
          </div>
        </div>

        {topJobs.length === 0 ? (
          <p className="rounded-xl border border-dashed border-[#E5DCD4] bg-[#FFFCF7] px-4 py-6 text-center text-xs text-[#867B74]">
            Chưa có công việc nào được so khớp trong lịch sử phân tích.
          </p>
        ) : (
          <div className="divide-y divide-[#EEE8E2]">
            {topJobs.map((job, idx) => (
              <div
                key={`${job.analysisId}-${job.jobPostId}-${idx}`}
                className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-[#332B29]">
                    #{idx + 1}. {job.title}
                  </p>
                  <p className="mt-0.5 truncate text-xs text-[#867B74]">
                    {job.company} · Lượt fit ngày {job.analysisDate}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-2.5">
                  <span className="rounded-full bg-[#E6FADD] px-3 py-1 text-xs font-bold tabular-nums text-[#1E5631]">
                    {job.score.toFixed(1)} / 100
                  </span>
                  <button
                    type="button"
                    onClick={() => onSelectAnalysis?.(job.analysisId)}
                    className="rounded-full border border-[#1E5631]/25 bg-white px-3 py-1 text-xs font-semibold text-[#1E5631] transition hover:bg-[#F2FAEF]"
                  >
                    Xem lượt fit →
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
