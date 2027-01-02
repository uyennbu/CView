function getVisiblePages(current, total) {
  if (total <= 5) {
    return Array.from({ length: total }, (_, idx) => idx + 1)
  }

  const pages = new Set([1, total, current])
  if (current <= 3) {
    pages.add(2)
    pages.add(3)
    pages.add(4)
  } else if (current >= total - 2) {
    pages.add(total - 3)
    pages.add(total - 2)
    pages.add(total - 1)
  } else {
    pages.add(current - 1)
    pages.add(current + 1)
  }

  const sorted = [...pages]
    .filter((page) => page >= 1 && page <= total)
    .sort((a, b) => a - b)

  const result = []
  for (let i = 0; i < sorted.length; i += 1) {
    if (i > 0 && sorted[i] - sorted[i - 1] > 1) {
      result.push(`ellipsis-${sorted[i - 1]}`)
    }
    result.push(sorted[i])
  }
  return result
}

export default function AdminPagination({
  currentPage = 1,
  totalItems = 0,
  pageSize = 10,
  onPageChange,
  itemLabel = 'bản ghi',
  hideWhenSinglePage = false,
}) {
  if (totalItems <= 0) return null

  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize))
  if (hideWhenSinglePage && totalPages <= 1) return null

  const safePage = Math.min(Math.max(1, currentPage), totalPages)
  const startItem = (safePage - 1) * pageSize + 1
  const endItem = Math.min(safePage * pageSize, totalItems)
  const visiblePages = getVisiblePages(safePage, totalPages)

  const goTo = (page) => {
    if (typeof onPageChange !== 'function') return
    const nextPage = Math.min(Math.max(1, page), totalPages)
    if (nextPage !== safePage) {
      onPageChange(nextPage)
    }
  }

  return (
    <nav
      aria-label="Phân trang"
      className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-cview-dark/10 pt-4 text-xs text-cview-dark/65"
    >
      <span>
        Hiển thị {startItem}–{endItem} / {totalItems} {itemLabel}
      </span>

      <div className="flex flex-wrap items-center gap-1.5">
        <button
          type="button"
          onClick={() => goTo(safePage - 1)}
          disabled={safePage <= 1}
          className="cursor-pointer rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45"
        >
          Trước
        </button>

        {visiblePages.map((item) =>
          typeof item === 'string' ? (
            <span key={item} className="px-1.5 text-cview-dark/45">
              …
            </span>
          ) : (
            <button
              key={item}
              type="button"
              onClick={() => goTo(item)}
              aria-current={item === safePage ? 'page' : undefined}
              className={`min-w-[30px] cursor-pointer rounded-lg px-2 py-1.5 font-bold transition ${
                item === safePage
                  ? 'bg-cview-primary text-white'
                  : 'border border-cview-dark/15 bg-white text-cview-dark hover:bg-cview-mint/40'
              }`}
            >
              {item}
            </button>
          )
        )}

        <button
          type="button"
          onClick={() => goTo(safePage + 1)}
          disabled={safePage >= totalPages}
          className="cursor-pointer rounded-lg border border-cview-dark/15 bg-white px-2.5 py-1.5 font-semibold text-cview-dark transition hover:bg-cview-mint/40 disabled:cursor-not-allowed disabled:opacity-45"
        >
          Sau
        </button>
      </div>
    </nav>
  )
}