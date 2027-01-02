export default function AdminPageHeader({
  section,
  lastUpdated,
  onRefresh,
  loading = false,
  username,
}) {
  const formattedTime =
    lastUpdated instanceof Date
      ? lastUpdated.toLocaleString('vi-VN')
      : lastUpdated

  return (
    <header className="mb-7 flex flex-col gap-4 border-b border-cview-dark/10 pb-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="text-xs font-bold uppercase tracking-[0.12em] text-cview-primary">
          Quản trị CView <span className="text-cview-dark/40">/ {section}</span>
        </div>
        <div className="mt-1 text-xs text-cview-dark/55">
          {formattedTime
            ? `Dữ liệu cập nhật lần cuối lúc ${formattedTime} (UTC+7)`
            : 'Chưa có dữ liệu'}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 text-xs font-semibold text-cview-dark transition hover:border-cview-primary/30 hover:bg-cview-mint/40 disabled:opacity-60 cursor-pointer"
        >
          {loading ? 'Đang tải...' : 'Làm mới dữ liệu'}
        </button>
        <span className="rounded-full bg-cview-mint px-3.5 py-1.5 text-xs font-bold text-cview-primary">
          {username || 'Quản trị viên'}
        </span>
      </div>
    </header>
  )
}
