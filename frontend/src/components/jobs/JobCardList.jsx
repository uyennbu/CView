import {
  CARD_PASTELS,
  formatEmploymentLabel,
  formatWorkModeLabel,
} from './jobHelpers'

export default function JobCardList({
  totalJobs,
  sortBy,
  setSortBy,
  appliedChips,
  loading,
  errorMsg,
  displayedJobs,
  savedJobIds,
  toggleSaveJob,
  setSelectedJob,
  onRetry,
  clearFilters,
  startIndex,
  endIndex,
  currentPage,
  totalPages,
  goToPage,
}) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-3.5 w-full">
      {/* Search Results Heading & Sort (1848:1107) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-[19px] font-semibold leading-[1.5] text-[#332b2a] sm:text-[21px]">
          {totalJobs} việc làm phù hợp
        </h2>

        <div className="relative flex items-center rounded-[22px] bg-white px-3.5 py-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sắp xếp kết quả việc làm"
            className="appearance-none bg-transparent pr-5 text-[11.5px] font-medium text-[#332b2a] outline-none cursor-pointer"
          >
            <option value="newest">Mới nhất</option>
            <option value="salary_desc">Lương cao nhất</option>
          </select>

          <svg
            viewBox="0 0 16 16"
            fill="none"
            aria-hidden="true"
            className="pointer-events-none absolute right-2.5 h-3.5 w-3.5 text-[#332b2a]"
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
      </div>

      {/* Applied Filters Chips (1848:1114) */}
      {appliedChips.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          {appliedChips.map((chip) => (
            <button
              key={chip.key}
              type="button"
              onClick={chip.onRemove}
              className="inline-flex items-center gap-1.5 rounded-[18px] bg-white px-3 py-1.5 text-[10px] font-medium text-[#332b2a] transition hover:bg-[#f4f1ff]"
            >
              <span>{chip.label}</span>
              <span aria-hidden="true" className="text-xs leading-none text-[#332b2a]/70">
                ×
              </span>
            </button>
          ))}
        </div>
      )}

      <p className="text-[11.5px] font-normal leading-[1.5] text-[#746d69]">
        Các cơ hội mới nhất, dành cho bước tiến tiếp theo của bạn.
      </p>

      {/* Job Cards List (Dữ liệu trực tiếp từ Backend API /jobs/search) */}
      {loading ? (
        <div className="rounded-[22px] bg-white p-10 text-center text-[#746d69]">
          <div className="mb-3 inline-block h-7 w-7 animate-spin rounded-full border-3 border-[#332b2a] border-t-transparent" />
          <p className="text-xs">Đang tải danh sách việc làm từ hệ thống...</p>
        </div>
      ) : errorMsg ? (
        <div className="rounded-[22px] bg-white px-6 py-12 text-center">
          <p className="font-serif text-xl font-bold text-[#332b2a]">
            Không thể tải danh sách việc làm
          </p>
          <p className="mt-1.5 text-xs text-[#746d69]">{errorMsg}</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-4 inline-flex items-center justify-center rounded-[24px] bg-[#332b2a] px-5 py-2 text-xs font-medium text-white transition hover:bg-[#4a3f3d]"
          >
            Thử lại
          </button>
        </div>
      ) : displayedJobs.length > 0 ? (
        <div className="flex flex-col gap-4">
          {displayedJobs.map((job, idx) => {
            const isSaved = savedJobIds.includes(job.id)
            const panelBg = job.panelBg || CARD_PASTELS[idx % CARD_PASTELS.length]
            const isPrimaryButton = idx === 0

            return (
              <article
                key={job.id}
                onClick={() => setSelectedJob(job)}
                className="group flex w-full cursor-pointer flex-col gap-2.5 rounded-[22px] bg-white p-2.5 shadow-[0_4px_14px_rgba(64,46,102,0.03)] transition duration-200 hover:-translate-y-0.5 hover:shadow-md"
              >
                {/* Pastel Inner Details Box */}
                <div className={`flex flex-col gap-2.5 rounded-[15px] p-4 ${panelBg}`}>
                  {/* Company & Role Row */}
                  <div className="flex items-center gap-3">
                    {/* Default Company Logo */}
                    <div className="flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-[10px] bg-white text-sm font-bold text-[#332b2a] shadow-2xs">
                      {job.company.charAt(0).toUpperCase()}
                    </div>

                    {/* Role Title & Company */}
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[11px] font-medium leading-[1.45] text-[#746d69]">
                        {job.company}
                      </p>
                      <h3 className="truncate text-[16.5px] font-semibold leading-[1.4] text-[#332b2a] sm:text-[18px]">
                        {job.title}
                      </h3>
                    </div>

                    {/* Featured Badge */}
                    {job.featured && (
                      <span className="shrink-0 rounded-[14px] bg-white px-2.5 py-1 text-[9.5px] font-medium text-[#245c4d]">
                        Nổi bật
                      </span>
                    )}

                    {/* Save / Bookmark Button */}
                    <button
                      type="button"
                      onClick={(event) => {
                        event.stopPropagation()
                        toggleSaveJob(job.id)
                      }}
                      aria-label={isSaved ? 'Bỏ lưu công việc' : 'Lưu công việc'}
                      aria-pressed={isSaved}
                      className="flex h-[34px] w-[34px] shrink-0 items-center justify-center rounded-full bg-white text-[#332b2a] transition hover:scale-105"
                    >
                      <svg
                        viewBox="0 0 18 18"
                        fill={isSaved ? 'currentColor' : 'none'}
                        className="h-[16px] w-[16px]"
                      >
                        <path
                          d="M4.5 3h9a1 1 0 0 1 1 1v11.5L9 12.2l-5.5 3.3V4a1 1 0 0 1 1-1Z"
                          stroke="currentColor"
                          strokeWidth="1.5"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </button>
                  </div>

                  {/* Short Description */}
                  <p className="line-clamp-2 text-[11.5px] font-normal leading-[1.55] text-[#746d69]">
                    {job.description}
                  </p>

                  {/* Job Characteristics Pills */}
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded-[18px] border border-[#c7c0b8] px-2.5 py-1 text-[9.5px] font-medium text-[#332b2a]">
                      {formatWorkModeLabel(job.workMode)}
                    </span>
                    <span className="rounded-[18px] border border-[#c7c0b8] px-2.5 py-1 text-[9.5px] font-medium text-[#332b2a]">
                      {formatEmploymentLabel(job.employmentType)}
                    </span>
                    {job.experienceText && (
                      <span className="rounded-[18px] border border-[#c7c0b8] px-2.5 py-1 text-[9.5px] font-medium text-[#332b2a]">
                        {job.experienceText}
                      </span>
                    )}
                    {(job.tags || []).slice(0, 3).map((tag) => (
                      <span
                        key={tag}
                        className="rounded-[18px] border border-[#c7c0b8] px-2.5 py-1 text-[9.5px] font-medium text-[#332b2a]"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Bottom Bar: Salary, Location, Dates & Xem chi tiết */}
                <div className="flex flex-wrap items-center justify-between gap-3 px-2 pb-1">
                  {/* Salary & Location */}
                  <div className="min-w-[150px] flex-1">
                    <p className="text-[13.5px] font-semibold leading-[1.5] text-[#332b2a]">
                      {job.salaryText}
                    </p>
                    <div className="mt-0.5 flex items-center gap-1.5 text-[10.5px] text-[#746d69]">
                      <svg
                        viewBox="0 0 14 14"
                        fill="none"
                        aria-hidden="true"
                        className="h-3 w-3 shrink-0"
                      >
                        <path
                          d="M7 12.2s3.8-3.4 3.8-6.4a3.8 3.8 0 1 0-7.6 0c0 3 3.8 6.4 3.8 6.4Z"
                          stroke="currentColor"
                          strokeWidth="1.2"
                        />
                        <circle cx="7" cy="5.8" r="1.3" stroke="currentColor" strokeWidth="1.2" />
                      </svg>
                      <span>{job.city}</span>
                    </div>
                  </div>

                  {/* Posting & Remaining Dates */}
                  <div className="flex flex-col items-start text-[9.5px] leading-[1.5] sm:w-[140px]">
                    <p className="text-[#746d69]">{job.postedAgo}</p>
                    <p className="font-medium text-[#245c4d]">{job.remainingText}</p>
                  </div>

                  {/* Xem chi tiết Button */}
                  <button
                    type="button"
                    onClick={(event) => {
                      event.stopPropagation()
                      setSelectedJob(job)
                    }}
                    className={`inline-flex shrink-0 items-center justify-center rounded-[24px] px-4.5 py-2 text-[11.5px] font-medium transition ${
                      isPrimaryButton
                        ? 'bg-[#332b2a] text-white hover:bg-[#4a3f3d]'
                        : 'border border-[#e0dad3] bg-white text-[#332b2a] group-hover:border-[#332b2a] group-hover:bg-[#332b2a] group-hover:text-white'
                    }`}
                  >
                    <span>Xem chi tiết &nbsp;→</span>
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      ) : (
        <div className="rounded-[22px] bg-white px-6 py-12 text-center">
          <p className="font-serif text-xl font-bold text-[#332b2a]">
            Không tìm thấy công việc phù hợp
          </p>
          <p className="mt-1 text-xs text-[#746d69]">
            Hãy thử thay đổi từ khóa hoặc xóa bớt bộ lọc tìm kiếm của bạn.
          </p>
          <button
            type="button"
            onClick={clearFilters}
            className="mt-4 inline-flex items-center justify-center rounded-[24px] bg-[#332b2a] px-5 py-2 text-xs font-medium text-white transition hover:bg-[#4a3f3d]"
          >
            Xóa tất cả bộ lọc
          </button>
        </div>
      )}

      {/* Pagination Bar (1848:1336) */}
      {totalJobs > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
          <p className="text-[10.5px] font-normal text-[#746d69]">
            Hiển thị {startIndex}–{endIndex} trong {totalJobs} việc làm
          </p>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={currentPage === 1}
              onClick={() => goToPage(currentPage - 1)}
              aria-label="Trang trước"
              className="flex h-[36px] w-[36px] items-center justify-center rounded-full bg-white text-[11.5px] font-medium text-[#332b2a] transition hover:bg-[#f4f1ff] disabled:opacity-40"
            >
              ←
            </button>

            {Array.from(
              { length: Math.min(totalPages, 5) },
              (_, index) => {
                const pageNum = index + 1
                const isCurrent = currentPage === pageNum

                return (
                  <button
                    key={pageNum}
                    type="button"
                    onClick={() => goToPage(pageNum)}
                    aria-current={isCurrent ? 'page' : undefined}
                    className={`flex h-[36px] w-[36px] items-center justify-center rounded-full text-[11.5px] font-medium transition ${
                      isCurrent
                        ? 'bg-[#332b2a] text-white'
                        : 'bg-white text-[#332b2a] hover:bg-[#f4f1ff]'
                    }`}
                  >
                    {pageNum}
                  </button>
                )
              }
            )}

            <button
              type="button"
              disabled={currentPage >= totalPages}
              onClick={() => goToPage(currentPage + 1)}
              aria-label="Trang tiếp theo"
              className="flex h-[36px] w-[36px] items-center justify-center rounded-full bg-white text-[11.5px] font-medium text-[#332b2a] transition hover:bg-[#f4f1ff] disabled:opacity-40"
            >
              →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
