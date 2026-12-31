import { useEffect, useState } from 'react'
import {
  CITY_OPTIONS,
  DEFAULT_CV_FILTERS,
  EMPLOYMENT_OPTIONS,
  EXPERIENCE_OPTIONS,
  INDUSTRY_OPTIONS,
  TIME_RANGE_OPTIONS,
  WORKPLACE_OPTIONS,
} from '../constants/cvFilters'
import { apiRequest } from '../services/api'

const LOCATION_OPTIONS = [
  { value: '', label: 'Tất cả' },
  ...CITY_OPTIONS.map((city) => ({ value: city, label: city })),
]

function FilterPillGroup({ label, options, selected, onSelect, disabled }) {
  return (
    <div className="min-w-0">
      <p className="mb-1.5 text-xs font-semibold text-[#1A241E]">{label}</p>
      <div className="flex flex-wrap gap-1.5">
        {options.map((opt) => {
          const isActive = selected === opt.value
          return (
            <button
              key={opt.value || 'all'}
              type="button"
              disabled={disabled}
              aria-pressed={isActive}
              onClick={() => onSelect(opt.value)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${isActive
                  ? 'bg-[#1E5631] text-white shadow-sm'
                  : 'border border-[#1E5631]/20 bg-white text-[#46513E] hover:border-[#1E5631]/40 hover:bg-[#F2FAEF] hover:text-[#1E5631]'
                }`}
            >
              {opt.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}

export default function CVAnalysisFilters({
  value = DEFAULT_CV_FILTERS,
  onChange,
  onReset,
  disabled = false,
}) {
  const [domains, setDomains] = useState([])
  const activeCount = Object.entries(value).filter(
    ([key, val]) => Boolean(val) && !(key === 'timeRange' && val === 'ACTIVE')
  ).length

  useEffect(() => {
    let isMounted = true
    apiRequest('/jobs/catalogs/domains')
      .then((data) => {
        if (isMounted && Array.isArray(data) && data.length > 0) {
          setDomains(data)
        }
      })
      .catch(() => {
        // Giữ fallback INDUSTRY_OPTIONS nếu không tải được danh mục
      })
    return () => {
      isMounted = false
    }
  }, [])

  const industryOptions =
    domains.length > 0
      ? [
          { value: '', label: 'Tất cả' },
          ...domains.map((dom) => ({
            value: String(dom.domain_id),
            label: dom.domain_name,
          })),
        ]
      : INDUSTRY_OPTIONS

  const updateField = (field) => (nextVal) => {
    onChange?.({
      ...value,
      [field]: nextVal,
    })
  }

  const handleReset = () => {
    if (onReset) {
      onReset()
    } else {
      onChange?.({ ...DEFAULT_CV_FILTERS })
    }
  }

  const selectClass =
    'h-9 w-full rounded-xl border border-[#1E5631]/20 bg-white px-2.5 text-xs font-medium text-[#1A241E] outline-none transition focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/15 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:opacity-60'

  return (
    <section
      aria-label="Bộ lọc tìm việc trước khi phân tích CV"
      className="rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-4 shadow-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-left">
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#E6FADD] text-[#1E5631]">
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
              <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
            </svg>
          </span>
          <span>
            <span className="block text-sm font-bold text-[#1E5631]">
              Bộ lọc
            </span>
          </span>
          {activeCount > 0 && (
            <span className="rounded-full bg-[#1E5631] px-2 py-0.5 text-[11px] font-bold text-white">
              {activeCount} đang chọn
            </span>
          )}
        </div>

        {activeCount > 0 && (
          <button
            type="button"
            disabled={disabled}
            onClick={handleReset}
            className="rounded-full bg-[#F2FAEF] px-3 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#E2F5DC] disabled:cursor-not-allowed disabled:opacity-50"
          >
            Đặt lại
          </button>
        )}
      </div>

      <div className="mt-3 space-y-3.5 border-t border-[#1E5631]/10 pt-3">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label
              htmlFor="cv-filter-industry"
              className="mb-1.5 block text-xs font-semibold text-[#1A241E]"
            >
              Lĩnh vực
            </label>
            <select
              id="cv-filter-industry"
              value={value.industry}
              disabled={disabled}
              onChange={(e) => updateField('industry')(e.target.value)}
              className={selectClass}
            >
              {industryOptions.map((opt) => (
                <option key={opt.value || 'all'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="cv-filter-location"
              className="mb-1.5 block text-xs font-semibold text-[#1A241E]"
            >
              Địa điểm
            </label>
            <select
              id="cv-filter-location"
              value={value.location}
              disabled={disabled}
              onChange={(e) => updateField('location')(e.target.value)}
              className={selectClass}
            >
              {LOCATION_OPTIONS.map((opt) => (
                <option key={opt.value || 'all'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="cv-filter-experience"
              className="mb-1.5 block text-xs font-semibold text-[#1A241E]"
            >
              Kinh nghiệm
            </label>
            <select
              id="cv-filter-experience"
              value={value.experienceLevel}
              disabled={disabled}
              onChange={(e) => updateField('experienceLevel')(e.target.value)}
              className={selectClass}
            >
              {EXPERIENCE_OPTIONS.map((opt) => (
                <option key={opt.value || 'all'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="cv-filter-time-range"
              className="mb-1.5 block text-xs font-semibold text-[#1A241E]"
            >
              Thời gian việc làm
            </label>
            <select
              id="cv-filter-time-range"
              value={value.timeRange || 'ACTIVE'}
              disabled={disabled}
              onChange={(e) => updateField('timeRange')(e.target.value)}
              className={selectClass}
            >
              {TIME_RANGE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <FilterPillGroup
          label="Hình thức làm việc"
          options={WORKPLACE_OPTIONS}
          selected={value.workplaceType}
          disabled={disabled}
          onSelect={updateField('workplaceType')}
        />

        <FilterPillGroup
          label="Loại hình công việc"
          options={EMPLOYMENT_OPTIONS}
          selected={value.employmentType}
          disabled={disabled}
          onSelect={updateField('employmentType')}
        />
      </div>
    </section>
  )
}