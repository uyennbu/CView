import { Link } from 'react-router-dom'
import {
  EMPLOYMENT_OPTIONS,
  EXPERIENCE_OPTIONS,
  SALARY_OPTIONS,
  WORK_MODE_OPTIONS,
} from './jobHelpers'

function CheckboxIcon({ checked }) {
  if (checked) {
    return (
      <span className="flex h-[15px] w-[15px] shrink-0 items-center justify-center rounded-[4px] bg-[#332b2a] text-white">
        <svg viewBox="0 0 12 12" fill="none" className="h-2.5 w-2.5">
          <path
            d="M2.5 6.2 4.8 8.5 9.5 3.5"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
    )
  }

  return (
    <span className="flex h-[15px] w-[15px] shrink-0 rounded-[4px] border border-[#b6afa7] bg-white transition group-hover:border-[#332b2a]" />
  )
}

export default function JobFiltersSidebar({
  filters,
  domains,
  updateFilter,
  toggleFilter,
  clearFilters,
}) {
  return (
    <aside className="flex w-full shrink-0 flex-col gap-4 lg:w-[265px]">
      {/* Filter Card (1848:983) */}
      <div className="flex w-full flex-col gap-5 rounded-[20px] bg-white p-5 shadow-[0_4px_16px_rgba(64,46,102,0.03)]">
        {/* Filter Title */}
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-[15.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Bộ lọc tìm kiếm
          </h2>
          <button
            type="button"
            onClick={clearFilters}
            className="text-[10.5px] font-medium text-[#746d69] transition hover:text-[#332b2a] hover:underline"
          >
            Xóa tất cả
          </button>
        </div>

        {/* Group 1: Lĩnh vực (từ API /jobs/catalogs/domains) */}
        <div className="flex flex-col gap-2.5">
          <h3 className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Lĩnh vực
          </h3>
          {domains.length > 0 ? (
            domains.map((dom) => {
              const isChecked =
                String(filters.domain_id) === String(dom.domain_id)

              return (
                <button
                  key={dom.domain_id}
                  type="button"
                  onClick={() => toggleFilter('domain_id', dom.domain_id)}
                  className="group flex w-full items-center gap-2.5 text-left"
                >
                  <CheckboxIcon checked={isChecked} />
                  <span
                    className={`min-w-0 flex-1 text-[11.5px] leading-[1.5] text-[#332b2a] ${
                      isChecked ? 'font-medium' : 'font-normal'
                    }`}
                  >
                    {dom.domain_name}
                  </span>
                </button>
              )
            })
          ) : (
            <p className="text-[11px] text-[#746d69]">
              Đang tải danh mục lĩnh vực...
            </p>
          )}
        </div>

        <div className="h-px w-full bg-[#eee9e3]" />

        {/* Group 2: Mức lương / tháng */}
        <div className="flex flex-col gap-2.5">
          <h3 className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Mức lương / tháng
          </h3>
          <div className="relative flex w-full items-center rounded-[10px] bg-[#fff9ed] px-3 py-2.5">
            <select
              value={filters.salary}
              onChange={(e) => updateFilter('salary', e.target.value)}
              aria-label="Chọn mức lương mỗi tháng"
              className="w-full appearance-none bg-transparent pr-5 text-[12px] font-medium text-[#332b2a] outline-none cursor-pointer"
            >
              {SALARY_OPTIONS.map((sal) => (
                <option key={sal.value} value={sal.value}>
                  {sal.label}
                </option>
              ))}
            </select>

            <svg
              viewBox="0 0 16 16"
              fill="none"
              aria-hidden="true"
              className="pointer-events-none absolute right-3 h-3.5 w-3.5 text-[#332b2a]"
            >
              <path
                d="m4.5 6.5 3.5 3.5 3.5-3.5"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
          <p className="text-[9.5px] text-[#746d69]">
            Mức lương trước thuế (gross)
          </p>
        </div>

        <div className="h-px w-full bg-[#eee9e3]" />

        {/* Group 3: Kinh nghiệm */}
        <div className="flex flex-col gap-2.5">
          <h3 className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Kinh nghiệm
          </h3>
          {EXPERIENCE_OPTIONS.map((exp) => {
            const isChecked = filters.experience === exp.value
            return (
              <button
                key={exp.value}
                type="button"
                onClick={() => toggleFilter('experience', exp.value)}
                className="group flex w-full items-center gap-2.5 text-left"
              >
                <CheckboxIcon checked={isChecked} />
                <span
                  className={`min-w-0 flex-1 text-[11.5px] leading-[1.5] text-[#332b2a] ${
                    isChecked ? 'font-medium' : 'font-normal'
                  }`}
                >
                  {exp.label}
                </span>
              </button>
            )
          })}
        </div>

        <div className="h-px w-full bg-[#eee9e3]" />

        {/* Group 4: Hình thức làm việc */}
        <div className="flex flex-col gap-2.5">
          <h3 className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Hình thức làm việc
          </h3>
          {WORK_MODE_OPTIONS.map((wm) => {
            const isChecked = filters.workMode === wm.value
            return (
              <button
                key={wm.value}
                type="button"
                onClick={() => toggleFilter('workMode', wm.value)}
                className="group flex w-full items-center gap-2.5 text-left"
              >
                <CheckboxIcon checked={isChecked} />
                <span
                  className={`min-w-0 flex-1 text-[11.5px] leading-[1.5] text-[#332b2a] ${
                    isChecked ? 'font-medium' : 'font-normal'
                  }`}
                >
                  {wm.label}
                </span>
              </button>
            )
          })}
        </div>

        <div className="h-px w-full bg-[#eee9e3]" />

        {/* Group 5: Loại công việc */}
        <div className="flex flex-col gap-2.5">
          <h3 className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
            Loại công việc
          </h3>
          {EMPLOYMENT_OPTIONS.map((emp) => {
            const isChecked = filters.employmentType === emp.value
            return (
              <button
                key={emp.value}
                type="button"
                onClick={() => toggleFilter('employmentType', emp.value)}
                className="group flex w-full items-center gap-2.5 text-left"
              >
                <CheckboxIcon checked={isChecked} />
                <span
                  className={`min-w-0 flex-1 text-[11.5px] leading-[1.5] text-[#332b2a] ${
                    isChecked ? 'font-medium' : 'font-normal'
                  }`}
                >
                  {emp.label}
                </span>
              </button>
            )
          })}
        </div>
      </div>

      {/* CV Analysis Invitation Card (1848:1100) */}
      <div className="flex w-full flex-col items-start gap-3 rounded-[20px] bg-[#d7eee6] p-5">
        <h3 className="font-serif text-[23px] font-bold leading-[1.3] text-[#332b2a]">
          CV của bạn.
          <br />
          Tương lai của bạn
        </h3>

        <p className="text-[12.5px] font-semibold leading-[1.5] text-[#332b2a]">
          Chưa biết mình phù hợp với công việc nào?
        </p>

        <p className="text-[11.5px] font-normal leading-[1.55] text-[#245c4d]">
          Phân tích CV để hiểu thế mạnh và khám phá những cơ hội dành cho bạn.
        </p>

        <Link
          to="/cv-analysis"
          className="inline-flex items-center justify-center rounded-[26px] bg-[#332b2a] px-5 py-2.5 text-[12px] font-medium !text-white transition hover:bg-[#4a3f3d]"
        >
          <span>Phân tích CV &nbsp;→</span>
        </Link>
      </div>
    </aside>
  )
}
