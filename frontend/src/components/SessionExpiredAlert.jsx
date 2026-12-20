import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

export default function SessionExpiredAlert() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    const handleExpired = () => setOpen(true)
    window.addEventListener('cview:session-expired', handleExpired)
    return () => window.removeEventListener('cview:session-expired', handleExpired)
  }, [])

  if (!open) return null

  const handleGoToLogin = () => {
    setOpen(false)
    const loginPath = location.pathname.startsWith('/recruiter') ? '/recruiter/login' : '/login'
    navigate(loginPath, { state: { from: location.pathname } })
  }

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="session-expired-title"
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs"
      onClick={() => setOpen(false)}
    >
      <div
        className="w-full max-w-md rounded-2xl border border-[#DCE8D8] bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-amber-100 text-amber-700 font-bold">
              !
            </div>
            <h2
              id="session-expired-title"
              className="text-base font-extrabold text-cview-dark sm:text-lg"
            >
              Thông báo phiên đăng nhập
            </h2>
          </div>

          <button
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Đóng thông báo"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-lg font-bold text-gray-400 transition hover:bg-gray-100 hover:text-gray-700"
          >
            ×
          </button>
        </div>

        <p className="mt-3 text-sm leading-relaxed text-gray-600">
          Đã hết phiên đăng nhập, yêu cầu đăng nhập lại.
        </p>

        <div className="mt-5 flex flex-wrap justify-end gap-2.5">
          <button
            type="button"
            onClick={() => setOpen(false)}
            className="rounded-xl border border-gray-200 px-4 py-2 text-xs font-semibold text-gray-600 transition hover:bg-gray-50 sm:text-sm"
          >
            Đóng
          </button>
          <button
            type="button"
            onClick={handleGoToLogin}
            className="rounded-xl bg-[#1E5631] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#2b7a46] sm:text-sm"
          >
            Đăng nhập lại
          </button>
        </div>
      </div>
    </div>
  )
}
