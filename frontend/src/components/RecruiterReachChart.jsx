
import { useState } from 'react';

const chartData = {
  Ngày: {
    total: '7.480',
    growth: '+16,5%',
    dates: ['19/1', '20/1', '21/1', '22/1', '23/1', '24/1', '25/1'],
    values: [890, 940, 1010, 1060, 1110, 1190, 1270],
  },
  Tuần: {
    total: '28.650',
    growth: '+12,8%',
    dates: ['Tuần 1', 'Tuần 2', 'Tuần 3', 'Tuần 4', 'Tuần 5', 'Tuần 6', 'Tuần 7'],
    values: [6200, 7100, 6800, 7900, 8200, 9100, 9650],
  },
  Tháng: {
    total: '86.420',
    growth: '+21,3%',
    dates: ['Tháng 7', 'Tháng 8', 'Tháng 9', 'Tháng 10', 'Tháng 11', 'Tháng 12'],
    values: [52000, 58000, 61000, 69000, 76000, 86420],
  },
};

export default function RecruiterReachChart() {
  const [period, setPeriod] = useState('Ngày');

  const currentData = chartData[period];
  const values = currentData.values;
  const dates = currentData.dates;

  const width = 720;
  const height = 190;
  const left = 42;
  const right = 24;
  const top = 24;
  const bottom = 35;

  const minValue = 0;
  const maxValue = Math.max(...values) * 1.15;

  const points = values.map((value, index) => {
    const x =
      left + (index / (values.length - 1)) * (width - left - right);

    const y =
      height -
      bottom -
      ((value - minValue) / (maxValue - minValue)) *
        (height - top - bottom);

    return { x, y, value };
  });

  const linePath = points
    .map((point, index) =>
      `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`
    )
    .join(' ');

  const areaPath = `
    ${linePath}
    L ${points[points.length - 1].x} ${height - bottom}
    L ${points[0].x} ${height - bottom}
    Z
  `;

  const formatValue = (value) =>
    value.toLocaleString('vi-VN');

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

        {/* Date range */}
        <button
          type="button"
          className="rounded-full bg-[#FFF9EF] px-4 py-2 text-[10px] font-medium text-[#6B6255] transition hover:bg-[#FFF1D9]"
        >
          19/1 – 25/1/2026
        </button>
      </div>

      {/* Statistics and filters */}
      <div className="mt-5 flex flex-wrap items-end justify-between gap-4">

        <div>
          <div className="text-[26px] font-extrabold leading-none text-[#302B2A]">
            {currentData.total}
            <span className="ml-1 text-sm font-semibold">lượt</span>
          </div>

          <p className="mt-2 text-[11px] font-medium text-[#23834B]">
            ↑ {currentData.growth} so với 7 ngày trước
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
          {/* Horizontal grid lines */}
          {[0, 1, 2, 3, 4].map((index) => {
            const y =
              top + (index / 4) * (height - top - bottom);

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

                <text
                  x="4"
                  y={y + 3}
                  fill="#A6A19D"
                  fontSize="9"
                >
                  {formatValue(
                    Math.round(maxValue * (1 - index / 4))
                  )}
                </text>
              </g>
            );
          })}

          {/* Area */}
          <path
            d={areaPath}
            fill="#F0EBFF"
            opacity="0.9"
          />

          {/* Line */}
          <path
            d={linePath}
            fill="none"
            stroke="#1E5631"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Data points and labels */}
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
                {dates[index]}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </section>
  );
}
