import { useState } from 'react'

export const DEFAULT_CV_FILTERS = {
  industry: '',
  location: '',
  workplaceType: '',
  employmentType: '',
  experienceLevel: '',
}

const INDUSTRY_OPTIONS = [
  { value: '', label: 'Tất cả lĩnh vực' },
  { value: 'IT', label: 'CNTT / Phần mềm & AI' },
  { value: 'MARKETING', label: 'Marketing / Truyền thông' },
  { value: 'SALES', label: 'Kinh doanh / Bán hàng' },
  { value: 'FINANCE', label: 'Tài chính / Kế toán' },
  { value: 'HR', label: 'Nhân sự / Hành chính' },
  { value: 'DESIGN', label: 'Thiết kế / Sáng tạo' },
  { value: 'CUSTOMER_SERVICE', label: 'Dịch vụ khách hàng' },
  { value: 'EDUCATION', label: 'Giáo dục / Đào tạo' },
  { value: 'OTHER', label: 'Khác' },
]

const LOCATION_OPTIONS = [
  { value: '', label: 'Tất cả địa điểm' },
  { value: 'Hà Nội', label: 'Hà Nội' },
  { value: 'Hồ Chí Minh', label: 'TP. Hồ Chí Minh' },
  { value: 'Đà Nẵng', label: 'Đà Nẵng' },
  { value: 'Hải Phòng', label: 'Hải Phòng' },
  { value: 'Cần Thơ', label: 'Cần Thơ' },
  { value: 'Bình Dương', label: 'Bình Dương' },
  { value: 'Đồng Nai', label: 'Đồng Nai' },
  { value: 'Bắc Ninh', label: 'Bắc Ninh' },
]

const WORKPLACE_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'ONSITE', label: 'Offline' },
  { value: 'REMOTE', label: 'Online' },
  { value: 'HYBRID', label: 'Hybrid' },
]

const EMPLOYMENT_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'FULL_TIME', label: 'Full-time' },
  { value: 'PART_TIME', label: 'Part-time' },
  { value: 'INTERNSHIP', label: 'Thực tập' },
]

const EXPERIENCE_OPTIONS = [
  { value: '', label: 'Tất cả mức kinh nghiệm' },
  { value: 'NO_EXPERIENCE', label: 'Chưa có kinh nghiệm' },
  { value: 'UNDER_1', label: 'Dưới 1 năm' },
  { value: '1_TO_2', label: '1 – 2 năm' },
  { value: '2_TO_5', label: '2 – 5 năm' },
  { value: 'OVER_5', label: 'Trên 5 năm' },
]

function FilterPillGroup({ label, options, selected, onSelect, disabled }) {
  return (
    <div className="min-w-0">
      <p className="mb-2 text-xs font-semibold text-[#1A241E]">{label}</p>
      <div className="flex flex-wrap gap-2">
        {options.map((opt) => {
          const isActive = selected === opt.value
          return (
            <button
              key={opt.value || 'all'}
              type="button"
              disabled={disabled}
              aria-pressed={isActive}
              onClick={() => onSelect(opt.value)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
                isActive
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
  const [isOpen, setIsOpen] = useState(true)

  const activeCount = Object.values(value).filter(Boolean).length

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
    'h-10 w-full rounded-xl border border-[#1E5631]/20 bg-white px-3 text-xs font-medium text-[#1A241E] outline-none transition focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/15 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:opacity-60 sm:text-sm'

  return (
    <section
      aria-label="Bộ lọc tìm việc trước khi phân tích CV"
      className="mb-4 rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] p-4 shadow-sm sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          aria-expanded={isOpen}
          className="flex items-center gap-2 text-left"
        >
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
              Bộ lọc ưu tiên trước khi phân tích{' '}
              <span className="font-medium text-gray-500">(tùy chọn)</span>
            </span>
          </span>
          {activeCount > 0 && (
            <span className="rounded-full bg-[#1E5631] px-2 py-0.5 text-[11px] font-bold text-white">
              {activeCount} đang chọn
            </span>
          )}
          <svg
            className={`h-4 w-4 text-[#1E5631] transition-transform ${isOpen ? 'rotate-180' : ''}`}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>

        {activeCount > 0 && (
          <button
            type="button"
            disabled={disabled}
            onClick={handleReset}
            className="rounded-full bg-[#F2FAEF] px-3 py-1.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#E2F5DC] disabled:cursor-not-allowed disabled:opacity-50"
          >
            Đặt lại bộ lọc
          </button>
        )}
      </div>

      {isOpen && (
        <div className="mt-4 space-y-4 border-t border-[#1E5631]/10 pt-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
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
                {INDUSTRY_OPTIONS.map((opt) => (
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
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FilterPillGroup
              label="Hình thức làm việc (On / Offline)"
              options={WORKPLACE_OPTIONS}
              selected={value.workplaceType}
              disabled={disabled}
              onSelect={updateField('workplaceType')}
            />

            <FilterPillGroup
              label="Loại hình (Full / Part-time)"
              options={EMPLOYMENT_OPTIONS}
              selected={value.employmentType}
              disabled={disabled}
              onSelect={updateField('employmentType')}
            />
          </div>

          <p className="text-[11px] text-[#6B7A63]">
            Nếu để trống, hệ thống sẽ đối chiếu CV với toàn bộ tin tuyển dụng đang mở.
          </p>
        </div>
      )}
    </section>
  )
}