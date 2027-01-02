import { useState } from 'react'

function JobsTimeSeriesChart({ series, period, onChangePeriod }) {
  const safeSeries = Array.isArray(series) ? series : []
  const total = safeSeries.reduce((acc, item) => acc + Number(item.count || 0), 0)
  const maxVal = Math.max(1, ...safeSeries.map((d) => Number(d.count || 0)))
  const chartW = 520
  const chartH = 132
  const padL = 18
  const padR = 18
  const padT = 18
  const padB = 24
  const plotW = chartW - padL - padR
  const plotH = chartH - padT - padB
  const barStep = safeSeries.length > 0 ? plotW / safeSeries.length : plotW
  const barW = Math.max(4, Math.min(22, barStep * 0.58))
  const minLabelSpacing = 40
  const labelStep = Math.max(1, Math.ceil(minLabelSpacing / Math.max(1, barStep)))
  const lastIdx = safeSeries.length - 1

  return (
    <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-extrabold text-cview-dark">Số bài đăng job theo thời gian</h4>
          <p className="text-[11px] text-cview-dark/55">
            Tổng trong kỳ: <span className="font-bold text-cview-primary">{total.toLocaleString('vi-VN')} tin</span>
          </p>
        </div>
        <div className="inline-flex rounded-xl border border-cview-dark/15 bg-cview-background p-0.5 text-[11px] font-semibold">
          {[
            { value: '14d', label: '14 ngày' },
            { value: '30d', label: '30 ngày' },
            { value: 'all', label: 'Tất cả' },
          ].map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => onChangePeriod(opt.value)}
              className={`rounded-lg px-2.5 py-1 transition cursor-pointer ${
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

      <svg
        viewBox={`0 0 ${chartW} ${chartH}`}
        className="h-36 w-full overflow-visible"
        role="img"
        aria-label="Biểu đồ số bài đăng job theo thời gian"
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
              <title>{`${pt.label}: ${val} tin`}</title>
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(val > 0 ? 3 : 0, h)}
                rx="3"
                fill={val > 0 ? '#1C4D2D' : '#E5E7EB'}
              />
              {val > 0 && (
                <text
                  x={x + barW / 2}
                  y={y - 4}
                  textAnchor="middle"
                  fontSize="9"
                  fontWeight="700"
                  fill="#1C4D2D"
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

function HorizontalBreakdownCard({ title, items, accentColor = 'bg-cview-primary', unit = '' }) {
  const safeItems = Array.isArray(items) ? items : []
  const maxCount = Math.max(1, ...safeItems.map((i) => Number(i.count || 0)))

  return (
    <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
      <h4 className="mb-3 text-sm font-extrabold text-cview-dark">{title}</h4>
      {safeItems.length > 0 ? (
        <div className="max-h-52 space-y-2.5 overflow-y-auto pr-1">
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
                    {count.toLocaleString('vi-VN')} {unit}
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

export default function RecruiterAnalyticsSection({
  analytics,
  loading,
  period,
  onChangePeriod,
  rankingPeriod,
  onChangeRankingPeriod,
  skillDomainId,
  onChangeSkillDomainId,
  topK,
  onChangeTopK,
}) {
  const jobSummary = analytics?.job_summary || {}
  const reachSummary = analytics?.reach_summary || {}
  const reachHist = Array.isArray(reachSummary.histogram) ? reachSummary.histogram : []
  const maxHistCount = Math.max(1, ...reachHist.map((h) => Number(h.count || 0)))

  const companyRanking = Array.isArray(analytics?.company_reach_ranking)
    ? analytics.company_reach_ranking
    : []
  const domainRanking = Array.isArray(analytics?.domain_reach_ranking)
    ? analytics.domain_reach_ranking
    : []
  const domainsList = Array.isArray(analytics?.domains) ? analytics.domains : []
  const topSkills = Array.isArray(analytics?.top_job_skills) ? analytics.top_job_skills : []
  const maxSkillCount = Math.max(1, ...topSkills.map((s) => Number(s.jobs_count || 0)))

  const [companyRankPage, setCompanyRankPage] = useState(1)
  const companyRankPageSize = 5
  const companyRankTotalPages = Math.max(1, Math.ceil(companyRanking.length / companyRankPageSize))
  const safeCompanyRankPage = Math.min(companyRankPage, companyRankTotalPages)
  const paginatedCompanyRanking = companyRanking.slice(
    (safeCompanyRankPage - 1) * companyRankPageSize,
    safeCompanyRankPage * companyRankPageSize
  )

  const [domainRankPage, setDomainRankPage] = useState(1)
  const domainRankPageSize = 5
  const domainRankTotalPages = Math.max(1, Math.ceil(domainRanking.length / domainRankPageSize))
  const safeDomainRankPage = Math.min(domainRankPage, domainRankTotalPages)
  const paginatedDomainRanking = domainRanking.slice(
    (safeDomainRankPage - 1) * domainRankPageSize,
    safeDomainRankPage * domainRankPageSize
  )

  const renderRankingPeriodToggle = () => (
    <div className="inline-flex rounded-xl border border-cview-dark/15 bg-cview-background p-0.5 text-[11px] font-semibold">
      {[
        { value: 'week', label: 'Tuần' },
        { value: 'month', label: 'Tháng' },
        { value: 'all', label: 'Tất cả' },
      ].map((opt) => (
        <button
          key={opt.value}
          type="button"
          onClick={() => {
            setCompanyRankPage(1)
            setDomainRankPage(1)
            onChangeRankingPeriod(opt.value)
          }}
          className={`rounded-lg px-2.5 py-1 transition cursor-pointer ${
            rankingPeriod === opt.value
              ? 'bg-cview-primary text-white shadow-2xs'
              : 'text-cview-dark/70 hover:text-cview-dark'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  )

  return (
    <section className="mb-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-lg font-extrabold text-cview-dark">Phân tích doanh nghiệp & Tin tuyển dụng</h3>
          <p className="text-xs text-cview-dark/55">
            Tổng quan tin đăng, lượt tiếp cận, phân bổ doanh nghiệp và nhu cầu kỹ năng
          </p>
        </div>
        {loading && <span className="text-xs text-cview-dark/50">Đang cập nhật...</span>}
      </div>

      {/* KPI Tin tuyển dụng & Lượt tiếp cận trung bình */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-1 text-xs font-semibold text-cview-dark/60">Tổng số tin tuyển dụng</div>
          <div className="text-3xl font-extrabold text-cview-dark">
            {Number(jobSummary.total_jobs || 0).toLocaleString('vi-VN')}
          </div>
          <div className="mt-1 text-[11px] text-cview-dark/55">
            {Number(jobSummary.approved_jobs || 0).toLocaleString('vi-VN')} đã duyệt ·{' '}
            {Number(jobSummary.pending_jobs || 0).toLocaleString('vi-VN')} chờ duyệt
          </div>
        </div>
        <div className="rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-5 shadow-sm">
          <div className="mb-1 text-xs font-semibold text-cview-primary">Tin đang còn hạn</div>
          <div className="text-3xl font-extrabold text-cview-dark">
            {Number(jobSummary.active_jobs || 0).toLocaleString('vi-VN')}
          </div>
          <div className="mt-1 text-[11px] text-cview-dark/60">Đã duyệt & chưa hết hạn nộp</div>
        </div>
        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-1 text-xs font-semibold text-cview-dark/60">Lượt tiếp cận trung bình / tin</div>
          <div className="text-3xl font-extrabold text-cview-primary">
            {Number(reachSummary.avg_reach || 0).toFixed(1)}
          </div>
          <div className="mt-1 text-[11px] text-cview-dark/55">
            Tổng: {Number(reachSummary.total_reach || 0).toLocaleString('vi-VN')} lượt (xem, lưu, ứng tuyển)
          </div>
        </div>
        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-1 text-xs font-semibold text-cview-dark/60">Lĩnh vực đang có tin</div>
          <div className="text-3xl font-extrabold text-cview-dark">
            {Number((analytics?.job_domain_distribution || []).length).toLocaleString('vi-VN')}
          </div>
          <div className="mt-1 text-[11px] text-cview-dark/55">Nhóm ngành tuyển dụng</div>
        </div>
      </div>

      {/* Số bài đăng theo thời gian + Histogram phân phối lượt tiếp cận */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <JobsTimeSeriesChart
          series={analytics?.jobs_by_date}
          period={period}
          onChangePeriod={onChangePeriod}
        />

        <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div className="mb-3">
            <h4 className="text-sm font-extrabold text-cview-dark">Phân phối lượt tiếp cận bài đăng (Histogram)</h4>
            <p className="text-[11px] text-cview-dark/55">
              Số lượng tin tuyển dụng theo từng mức lượt tiếp cận
            </p>
          </div>
          <div className="grid grid-cols-5 items-end gap-2.5 pt-3">
            {reachHist.map((item) => {
              const count = Number(item.count || 0)
              const heightPct = maxHistCount > 0 ? Math.round((count * 100) / maxHistCount) : 0
              return (
                <div key={item.label} className="flex flex-col items-center">
                  <span className="mb-1 text-xs font-extrabold text-cview-dark">
                    {count.toLocaleString('vi-VN')}
                  </span>
                  <div className="flex h-28 w-full items-end justify-center rounded-xl bg-cview-background p-1.5">
                    <div
                      className="w-full max-w-[38px] rounded-lg bg-blue-600 transition-all"
                      style={{ height: `${Math.max(count > 0 ? 8 : 0, heightPct)}%` }}
                    />
                  </div>
                  <span className="mt-2 text-center text-[11px] font-bold text-cview-dark">
                    {item.label}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Phân bổ doanh nghiệp theo địa điểm, lĩnh vực & phân bổ job theo lĩnh vực */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <HorizontalBreakdownCard
          title="Phân bổ doanh nghiệp theo địa điểm"
          items={analytics?.company_location_distribution}
          accentColor="bg-blue-600"
          unit="DN"
        />
        <HorizontalBreakdownCard
          title="Phân bổ doanh nghiệp theo lĩnh vực kinh doanh"
          items={analytics?.company_industry_distribution}
          accentColor="bg-amber-500"
          unit="DN"
        />
        <HorizontalBreakdownCard
          title="Phân bổ tin tuyển dụng theo lĩnh vực"
          items={analytics?.job_domain_distribution}
          accentColor="bg-cview-primary"
          unit="tin"
        />
      </div>

      {/* Xếp hạng doanh nghiệp & xếp hạng lĩnh vực (2 bảng cạnh nhau) */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Bảng 1: Xếp hạng doanh nghiệp (có phân trang) */}
        <div className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 className="text-sm font-extrabold text-cview-dark">
                  Xếp hạng doanh nghiệp theo lượt tiếp cận
                </h4>
                <p className="text-[11px] text-cview-dark/55">
                  Tổng lượt xem, lưu và ứng tuyển ({companyRanking.length} doanh nghiệp)
                </p>
              </div>
              {renderRankingPeriodToggle()}
            </div>

            <div className="space-y-2">
              {paginatedCompanyRanking.length > 0 ? (
                paginatedCompanyRanking.map((item, idx) => {
                  const globalRank = (safeCompanyRankPage - 1) * companyRankPageSize + idx + 1
                  return (
                    <div
                      key={item.company_id}
                      className="flex items-center justify-between gap-3 rounded-xl bg-cview-background px-3.5 py-2.5 text-xs"
                    >
                      <div className="min-w-0 truncate">
                        <span className="mr-2 font-extrabold text-cview-primary">#{globalRank}</span>
                        <span className="font-bold text-cview-dark">{item.name}</span>
                        <span className="ml-2 text-[11px] text-cview-dark/50">
                          ({item.jobs_count} tin)
                        </span>
                      </div>
                      <span className="shrink-0 font-extrabold text-cview-primary">
                        {Number(item.reach_count || 0).toLocaleString('vi-VN')} lượt
                      </span>
                    </div>
                  )
                })
              ) : (
                <div className="py-6 text-center text-xs text-cview-dark/50">Chưa có dữ liệu.</div>
              )}
            </div>
          </div>

          {companyRanking.length > companyRankPageSize && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-cview-dark/10 pt-3 text-xs text-cview-dark/65">
              <span>
                Trang {safeCompanyRankPage} / {companyRankTotalPages}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setCompanyRankPage((p) => Math.max(1, p - 1))}
                  disabled={safeCompanyRankPage <= 1}
                  className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:opacity-45 cursor-pointer"
                >
                  Trước
                </button>
                <button
                  type="button"
                  onClick={() => setCompanyRankPage((p) => Math.min(companyRankTotalPages, p + 1))}
                  disabled={safeCompanyRankPage >= companyRankTotalPages}
                  className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:opacity-45 cursor-pointer"
                >
                  Sau
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Bảng 2: Xếp hạng lĩnh vực (có phân trang) */}
        <div className="flex flex-col justify-between rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
          <div>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 className="text-sm font-extrabold text-cview-dark">
                  Xếp hạng lĩnh vực theo lượt tiếp cận
                </h4>
                <p className="text-[11px] text-cview-dark/55">
                  Tổng lượt xem, lưu và ứng tuyển theo ngành ({domainRanking.length} lĩnh vực)
                </p>
              </div>
              {renderRankingPeriodToggle()}
            </div>

            <div className="space-y-2">
              {paginatedDomainRanking.length > 0 ? (
                paginatedDomainRanking.map((item, idx) => {
                  const globalRank = (safeDomainRankPage - 1) * domainRankPageSize + idx + 1
                  return (
                    <div
                      key={item.domain_id}
                      className="flex items-center justify-between gap-3 rounded-xl bg-cview-background px-3.5 py-2.5 text-xs"
                    >
                      <div className="min-w-0 truncate">
                        <span className="mr-2 font-extrabold text-cview-primary">#{globalRank}</span>
                        <span className="font-bold text-cview-dark">{item.domain_name}</span>
                        <span className="ml-2 text-[11px] text-cview-dark/50">
                          ({item.jobs_count} tin)
                        </span>
                      </div>
                      <span className="shrink-0 font-extrabold text-cview-primary">
                        {Number(item.reach_count || 0).toLocaleString('vi-VN')} lượt
                      </span>
                    </div>
                  )
                })
              ) : (
                <div className="py-6 text-center text-xs text-cview-dark/50">Chưa có dữ liệu.</div>
              )}
            </div>
          </div>

          {domainRanking.length > domainRankPageSize && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-cview-dark/10 pt-3 text-xs text-cview-dark/65">
              <span>
                Trang {safeDomainRankPage} / {domainRankTotalPages}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setDomainRankPage((p) => Math.max(1, p - 1))}
                  disabled={safeDomainRankPage <= 1}
                  className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:opacity-45 cursor-pointer"
                >
                  Trước
                </button>
                <button
                  type="button"
                  onClick={() => setDomainRankPage((p) => Math.min(domainRankTotalPages, p + 1))}
                  disabled={safeDomainRankPage >= domainRankTotalPages}
                  className="rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:opacity-45 cursor-pointer"
                >
                  Sau
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Kỹ năng phổ biến theo bài đăng (chung hoặc theo lĩnh vực) */}
      <div className="rounded-2xl border border-cview-dark/10 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h4 className="text-sm font-extrabold text-cview-dark">
              Kỹ năng phổ biến theo bài đăng tuyển dụng
            </h4>
            <p className="text-[11px] text-cview-dark/55">
              Số bài đăng yêu cầu từng kỹ năng (chung toàn hệ thống hoặc theo lĩnh vực)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Lọc kỹ năng theo lĩnh vực"
              value={skillDomainId ?? ''}
              onChange={(e) => onChangeSkillDomainId(e.target.value ? Number(e.target.value) : null)}
              className="rounded-xl border border-cview-dark/15 bg-cview-background px-3 py-1.5 text-xs font-semibold text-cview-dark outline-none focus:border-cview-primary"
            >
              <option value="">Tất cả lĩnh vực (Chung)</option>
              {domainsList.map((d) => (
                <option key={d.domain_id} value={d.domain_id}>
                  {d.domain_name}
                </option>
              ))}
            </select>

            <select
              aria-label="Chọn số lượng kỹ năng phổ biến"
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
        </div>

        {topSkills.length > 0 ? (
          <div className="grid grid-cols-1 gap-x-6 gap-y-2.5 md:grid-cols-2">
            {topSkills.map((sk, idx) => {
              const count = Number(sk.jobs_count || 0)
              const widthPct = maxSkillCount > 0 ? Math.round((count * 100) / maxSkillCount) : 0
              return (
                <div key={sk.skill_name} className="text-xs">
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-cview-dark">
                      <span className="mr-1.5 text-cview-dark/45">#{idx + 1}</span>
                      {sk.skill_name}
                    </span>
                    <span className="shrink-0 font-bold text-cview-primary">
                      {count.toLocaleString('vi-VN')} bài đăng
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
          <div className="py-8 text-center text-xs text-cview-dark/50">
            Chưa có dữ liệu kỹ năng cho bộ lọc hiện tại.
          </div>
        )}
      </div>

      {/* Phân bổ bài đăng về kinh nghiệm, hình thức làm việc, loại hình công việc, mức lương */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <HorizontalBreakdownCard
          title="Phân bổ theo kinh nghiệm"
          items={analytics?.job_experience_distribution}
          accentColor="bg-cview-primary"
          unit="tin"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo hình thức làm việc"
          items={analytics?.job_workplace_distribution}
          accentColor="bg-blue-600"
          unit="tin"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo loại hình công việc"
          items={analytics?.job_type_distribution}
          accentColor="bg-emerald-600"
          unit="tin"
        />
        <HorizontalBreakdownCard
          title="Phân bổ theo mức lương"
          items={analytics?.job_salary_distribution}
          accentColor="bg-amber-500"
          unit="tin"
        />
      </div>
    </section>
  )
}
