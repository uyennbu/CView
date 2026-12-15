import { useEffect, useState } from 'react'
import { getRecruiterStatistics } from '../services/recruiterService'

const EMPTY_PERIOD = {
  total: 0,
  growth_pct: 0,
  range_label: '7 ngày gần nhất',
  dates: [],
  values: [],
}

export default function RecruiterReachChart() {
  const [period, setPeriod] = useState('Ngày')
  const [reachMap, setReachMap] = useState({})
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      setLoading(true)
      getRecruiterStatistics()
        .then((res) => {
          if (!active) return
          const reach = res?.summary?.reach
          if (reach && typeof reach === 'object') {
            setReachMap(reach)
          }
        })
        .catch(() => {
          if (!active) return
          setReachMap({})
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }, 0)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [])

  const currentData = reachMap[period] || EMPTY_PERIOD
  const values = Array.isArray(currentData.values) && currentData.values.length > 0
    ? currentData.values
    : [0, 0]
  const dates = Array.isArray(currentData.dates) && currentData.dates.length > 0
    ? currentData.dates
    : ['—', '—']

  const width = 720
  const height = 190
  const left = 42
  const right = 24
  const top = 24
  const bottom = 35

  const minValue = 0
  const maxValue = Math.max(4, ...values) * 1.15

  const points = values.map((value, index) => {
    const x =
      left + (index / Math.max(values.length - 1, 1)) * (width - left - right)

    const y =
      height -
      bottom -
      ((value - minValue) / (maxValue - minValue)) *
        (height - top - bottom)

    return { x, y, value }
  })

  const linePath = points
    .map((point, index) =>
      `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`
    )
    .join(' ')

  const areaPath = `
    ${linePath}
    L ${points[points.length - 1].x} ${height - bottom}
    L ${points[0].x} ${height - bottom}
    Z
  `

  const formatValue = (value) => Number(value || 0).toLocaleString('vi-VN')
  const growthPct = Number(currentData.growth_pct || 0)

  return (
    <section className="w-full rounded-2xl border border-[#F0EEE9] bg-white p-5 shadow-sm md:p-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-[#1A241E]">
            Lượt tiếp cận các bài đăng
          </h2>
          <p className="mt-1 text-[11px] text-gray-400">
            Số lượt tiếp cận trong khoảng thời gian đã chọn
          </p>
        </div>

        <span className="rounded-full bg-[#FFF9EF] px-4 py-2 text-[10px] font-medium text-[#6B6255]">
          {currentData.range_label || 'Chưa có dữ liệu'}
        </span>
      </div>

      {/* Statistics and filters */}
      <div className="mt-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-[26px] font-extrabold leading-none text-[#302B2A]">
            {loading ? '...' : formatValue(currentData.total)}
            <span className="ml-1 text-sm font-semibold">lượt</span>
          </div>

          <p className={`mt-2 text-[11px] font-medium ${growthPct >= 0 ? 'text-[#23834B]' : 'text-[#E34C4C]'}`}>
            {growthPct >= 0 ? '↑' : '↓'} {Math.abs(growthPct).toString().replace('.', ',')}% so với kỳ trước
          </p>
        </div>

        {/* Period selector */}
        <div className="flex items-center rounded-full bg-[#F5F2EF] p-1">
          {['Ngày', 'Tuần', 'Tháng'].map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setPeriod(item)}
              className={`rounded-full px-4 py-2 text-[11px] font-semibold transition-all ${
                period === item
                  ? 'bg-[#352B27] text-white shadow-sm'
                  : 'text-[#8A817C] hover:text-[#1A241E]'
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      {/* Chart */}
      <div className="mt-5 w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="h-auto w-full"
          role="img"
          aria-label="Biểu đồ lượt tiếp cận các bài đăng"
        >
          {[0, 1, 2, 3, 4].map((index) => {
            const y = top + (index / 4) * (height - top - bottom)

            return (
              <g key={index}>
                <line
                  x1={left}
                  y1={y}
                  x2={width - right}
                  y2={y}
                  stroke="#F0EFED"
                  strokeWidth="1"
                />

                <text x="4" y={y + 3} fill="#A6A19D" fontSize="9">
                  {formatValue(Math.round(maxValue * (1 - index / 4)))}
                </text>
              </g>
            )
          })}

          <path d={areaPath} fill="#F0EBFF" opacity="0.9" />

          <path
            d={linePath}
            fill="none"
            stroke="#1E5631"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {points.map((point, index) => (
            <g key={index}>
              <circle
                cx={point.x}
                cy={point.y}
                r="2.8"
                fill="#1E5631"
                stroke="white"
                strokeWidth="1"
              />

              <text
                x={point.x}
                y={point.y - 10}
                textAnchor="middle"
                fill="#1E5631"
                fontSize="9"
                fontWeight="700"
              >
                {formatValue(point.value)}
              </text>

              <text
                x={point.x}
                y={height - 12}
                textAnchor="middle"
                fill="#77716D"
                fontSize="9"
              >
                {dates[index] || ''}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </section>
  )
}
