function TimeSeriesBarChart({ title, series, color = '#1C4D2D', unit = '' }) {
  const safeSeries = Array.isArray(series) ? series : []
  const total = safeSeries.reduce((acc, item) => acc + Number(item.count || 0), 0)
  const maxVal = Math.max(1, ...safeSeries.map((d) => Number(d.count || 0)))
  const chartW = 420
  const chartH = 128
  const padL = 16
  const padR = 16
  const padT = 18
  const padB = 24
  const plotW = chartW - padL - padR
  const plotH = chartH - padT - padB
  const barStep = safeSeries.length > 0 ? plotW / safeSeries.length : plotW
  const barW = Math.max(4, Math.min(20, barStep * 0.58))
  const minLabelSpacing = 38
  const labelStep = Math.max(1, Math.ceil(minLabelSpacing / Math.max(1, barStep)))
  const lastIdx = safeSeries.length - 1

  return (
    <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h4 className="text-sm font-extrabold text-cview-dark">{title}</h4>
        <span className="rounded-full bg-cview-mint/60 px-2.5 py-0.5 text-[11px] font-bold text-cview-primary">
          {total.toLocaleString('vi-VN')} {unit}
        </span>
      </div>
      <svg
        viewBox={`0 0 ${chartW} ${chartH}`}
        className="h-32 w-full overflow-visible"
        role="img"
        aria-label={title}
      >
        <line
          x1={padL}
          y1={padT + plotH}
          x2={chartW - padR}
          y2={padT + plotH}
          stroke="#E5E7EB"
          strokeWidth="1"
        />
        {safeSeries.map((pt, idx) => {
          const val = Number(pt.count || 0)
          const h = maxVal > 0 ? (val / maxVal) * plotH : 0
          const x = padL + idx * barStep + (barStep - barW) / 2
          const y = padT + plotH - h
          const showLabel =
            idx === lastIdx ||
            (idx % labelStep === 0 && (lastIdx - idx) * barStep >= minLabelSpacing)

          return (
            <g key={pt.date || idx}>
              <title>{`${pt.label}: ${val} ${unit}`}</title>
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(val > 0 ? 3 : 0, h)}
                rx="3"
                fill={val > 0 ? color : '#E5E7EB'}
              />
              {val > 0 && (
                <text
                  x={x + barW / 2}
                  y={y - 4}
                  textAnchor="middle"
                  fontSize="9"
                  fontWeight="700"
                  fill={color}
                >
                  {val}
                </text>
              )}
              {showLabel && (
                <text
                  x={x + barW / 2}
                  y={chartH - 6}
                  textAnchor="middle"
                  fontSize="9"
                  fill="#6B7280"
                >
                  {pt.label}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function HorizontalBreakdownCard({ title, items, accentColor = 'bg-cview-primary' }) {
  const safeItems = Array.isArray(items) ? items : []
  const maxCount = Math.max(1, ...safeItems.map((i) => Number(i.count || 0)))

  return (
    <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
      <h4 className="mb-3 text-sm font-extrabold text-cview-dark">{title}</h4>
      {safeItems.length > 0 ? (
        <div className="space-y-2.5">
          {safeItems.map((item) => {
            const count = Number(item.count || 0)
            const widthPct = maxCount > 0 ? Math.round((count * 100) / maxCount) : 0
            return (
              <div key={item.label} className="text-xs">
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="truncate font-semibold text-cview-dark/80" title={item.label}>
                    {item.label}
                  </span>
                  <span className="shrink-0 font-bold text-cview-dark">
                    {count.toLocaleString('vi-VN')}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-cview-dark/10">
                  <div
                    className={`h-full rounded-full ${accentColor}`}
                    style={{ width: `${Math.max(count > 0 ? 4 : 0, widthPct)}%` }}
                  />
                </div>
              </div>
            )
          })}
        </div>
      ) : (
        <div className="py-6 text-center text-xs text-cview-dark/50">Chưa có dữ liệu.</div>
      )}
    </div>
  )
}

export default function CandidateAnalyticsSection({
  analytics,
  loading,
  period,
  onChangePeriod,
  topK,
  onChangeTopK,
}) {
  const matchDist = Array.isArray(analytics?.match_score_distribution)
    ? analytics.match_score_distribution
    : []
  const maxMatchCount = Math.max(1, ...matchDist.map((m) => Number(m.count || 0)))

  const topSkills = Array.isArray(analytics?.top_skills) ? analytics.top_skills : []
  const maxSkillCount = Math.max(1, ...topSkills.map((s) => Number(s.candidates_count || 0)))

  return (
    <section className="mb-6 space-y-5">
      {/* Thanh điều khiển thời gian */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-extrabold text-cview-dark">Phân tích ứng viên</h3>
          <p className="text-xs text-cview-dark/55">
            Xu hướng tăng trưởng, phân tích CV, tìm kiếm và cơ cấu hồ sơ ứng viên
          </p>
        </div>

        <div className="flex items-center gap-2">
          {loading && <span className="text-xs text-cview-dark/50">Đang cập nhật...</span>}
          <div className="inline-flex rounded-xl border border-cview-dark/15 bg-white p-1 text-xs font-semibold">
            {[
              { value: '14d', label: '14 ngày' },
              { value: '30d', label: '30 ngày' },
              { value: 'all', label: 'Tất cả' },
            ].map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => onChangePeriod(opt.value)}
                className={`rounded-lg px-3 py-1 transition cursor-pointer ${
                  period === opt.value
                    ? 'bg-cview-primary text-white shadow-2xs'
                    : 'text-cview-dark/70 hover:text-cview-dark'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 3 biểu đồ theo thời gian */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <TimeSeriesBarChart
          title="Tài khoản mới theo thời gian"
          series={analytics?.new_accounts_by_date}
          color="#1C4D2D"
          unit="tài khoản"
        />
        <TimeSeriesBarChart
          title="Lượt phân tích CV theo thời gian"
          series={analytics?.cv_analyses_by_date}
          color="#2563EB"
          unit="lượt"
        />
        <TimeSeriesBarChart
          title="Lượt tìm kiếm việc làm theo thời gian"
          series={analytics?.job_searches_by_date}
          color="#D97706"
          unit="lượt"
        />
      </div>

      {/* Phân phối điểm match + Top K kỹ năng phổ biến */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Phân phối điểm match phân tích CV */}
        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-extrabold text-cview-dark">Phân phối điểm match phân tích CV</h4>
              <p className="text-[11px] text-cview-dark/55">
                {Number(analytics?.total_match_pairs || 0).toLocaleString('vi-VN')} cặp CV – Job · Điểm TB:{' '}
                <span className="font-bold text-cview-primary">
                  {Number(analytics?.avg_match_score || 0).toFixed(1)}/100
                </span>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-4 items-end gap-3 pt-4">
            {matchDist.map((item) => {
              const count = Number(item.count || 0)
              const heightPct = maxMatchCount > 0 ? Math.round((count * 100) / maxMatchCount) : 0
              return (
                <div key={item.bucket} className="flex flex-col items-center">
                  <span className="mb-1 text-xs font-extrabold text-cview-dark">
                    {count.toLocaleString('vi-VN')}
                  </span>
                  <div className="flex h-28 w-full items-end justify-center rounded-xl bg-cview-background p-1.5">
                    <div
                      className="w-full max-w-[44px] rounded-lg bg-cview-primary transition-all"
                      style={{ height: `${Math.max(count > 0 ? 8 : 0, heightPct)}%` }}
                    />
                  </div>
                  <span className="mt-2 text-xs font-bold text-cview-dark">{item.label}</span>
                  <span className="text-[10px] text-cview-dark/50">{item.percentage}%</span>
                </div>
              )
            })}
          </div>
        </div>

        {/* Các kỹ năng phổ biến (Top K) */}
        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-extrabold text-cview-dark">Kỹ năng phổ biến nhất</h4>
              <p className="text-[11px] text-cview-dark/55">
                Số ứng viên sở hữu kỹ năng (từ hồ sơ & CV)
              </p>
            </div>
            <select
              aria-label="Chọn số lượng kỹ năng Top K"
              value={topK}
              onChange={(e) => onChangeTopK(Number(e.target.value))}
              className="rounded-xl border border-cview-dark/15 bg-cview-background px-3 py-1.5 text-xs font-semibold text-cview-dark outline-none focus:border-cview-primary"
            >
              <option value={5}>Top 5</option>
              <option value={10}>Top 10</option>
              <option value={15}>Top 15</option>
              <option value={20}>Top 20</option>
            </select>
          </div>

          {topSkills.length > 0 ? (
            <div className="max-h-56 space-y-2.5 overflow-y-auto pr-1">
              {topSkills.map((sk, idx) => {
                const count = Number(sk.candidates_count || 0)
                const widthPct = maxSkillCount > 0 ? Math.round((count * 100) / maxSkillCount) : 0
                return (
                  <div key={sk.skill_name} className="text-xs">
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="truncate font-semibold text-cview-dark">
                        <span className="mr-1.5 text-cview-dark/45">#{idx + 1}</span>
                        {sk.skill_name}
                      </span>
                      <span className="shrink-0 font-bold text-cview-primary">
                        {count.toLocaleString('vi-VN')} ứng viên
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-cview-dark/10">
                      <div
                        className="h-full rounded-full bg-cview-primary"
                        style={{ width: `${Math.max(count > 0 ? 5 : 0, widthPct)}%` }}
                      />
                    </div>
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="py-10 text-center text-xs text-cview-dark/50">
              Chưa có dữ liệu kỹ năng của ứng viên.
            </div>
          )}
        </div>
      </div>

      {/* 4 bảng phân bổ: Kinh nghiệm, Học vấn, Địa chỉ, Nghề nghiệp */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <HorizontalBreakdownCard
          title="Phân bổ theo kinh nghiệm"
          items={analytics?.experience_distribution}
          accentColor="bg-cview-primary"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo học vấn"
          items={analytics?.education_distribution}
          accentColor="bg-emerald-600"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo địa chỉ"
          items={analytics?.location_distribution}
          accentColor="bg-blue-600"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo nghề nghiệp"
          items={analytics?.profession_distribution}
          accentColor="bg-amber-500"
        />
      </div>
    </section>
  )
}
