import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

export default function AdminPageHeader({
  section,
  lastUpdated,
  onRefresh,
  loading = false,
  username,
}) {
  const { logout } = useAuth()
  const navigate = useNavigate()

  const formattedTime =
    lastUpdated instanceof Date
      ? lastUpdated.toLocaleString('vi-VN')
      : lastUpdated

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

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
          className="cursor-pointer rounded-lg border border-cview-dark/15 bg-white px-3 py-1.5 text-xs font-semibold text-cview-dark transition hover:border-cview-primary/30 hover:bg-cview-mint/40 disabled:opacity-60"
        >
          {loading ? 'Đang tải...' : 'Làm mới dữ liệu'}
        </button>

        <span className="rounded-full bg-cview-mint px-3.5 py-1.5 text-xs font-bold text-cview-primary">
          {username || 'Quản trị viên'}
        </span>

        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-600 transition hover:bg-red-600 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-1"
        >
          <svg
            className="h-3.5 w-3.5"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          Đăng xuất
        </button>
      </div>
    </header>
  )
}