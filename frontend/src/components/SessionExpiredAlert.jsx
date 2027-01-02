import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

/**
 * Modal thông báo toàn cục cho 2 sự kiện:
 * - cview:session-expired (hết phiên đăng nhập, luôn được ưu tiên)
 * - cview:server-error (lỗi hệ thống tạm thời)
 */
export default function SessionExpiredAlert() {
  const [alertState, setAlertState] = useState(null)
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    const handleExpired = () => {
      setAlertState({
        type: 'session',
        title: 'Thông báo phiên đăng nhập',
        message: 'Đã hết phiên đăng nhập, yêu cầu đăng nhập lại.',
      })
    }
    const handleServerError = (event) => {
      setAlertState((prev) => {
        if (prev?.type === 'session') return prev
        return {
          type: 'server',
          title: 'Thông báo lỗi hệ thống',
          message:
            event?.detail?.message ||
            'Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau.',
        }
      })
    }
    window.addEventListener('cview:session-expired', handleExpired)
    window.addEventListener('cview:server-error', handleServerError)
    return () => {
      window.removeEventListener('cview:session-expired', handleExpired)
      window.removeEventListener('cview:server-error', handleServerError)
    }
  }, [])

  const isOpen = Boolean(alertState)

  useEffect(() => {
    if (!isOpen) return undefined

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setAlertState(null)
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen])

  if (!alertState) return null

  const handleGoToLogin = () => {
    setAlertState(null)
    const loginPath = location.pathname.startsWith('/recruiter') ? '/recruiter/login' : '/login'
    navigate(loginPath, { state: { from: location.pathname } })
  }

  const isSession = alertState.type === 'session'

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="global-alert-title"
      aria-describedby="global-alert-message"
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs"
      onClick={() => setAlertState(null)}
    >
      <div
        className="w-full max-w-md rounded-2xl border border-[#DCE8D8] bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div
              aria-hidden="true"
              className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-bold ${
                isSession ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'
              }`}
            >
              !
            </div>
            <h2
              id="global-alert-title"
              className="text-base font-extrabold text-cview-dark sm:text-lg"
            >
              {alertState.title}
            </h2>
          </div>

          <button
            type="button"
            onClick={() => setAlertState(null)}
            aria-label="Đóng thông báo"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-lg font-bold text-gray-400 transition hover:bg-gray-100 hover:text-gray-700"
          >
            ×
          </button>
        </div>

        <p
          id="global-alert-message"
          className="mt-3 text-sm leading-relaxed text-gray-600"
        >
          {alertState.message}
        </p>

        <div className="mt-5 flex flex-wrap justify-end gap-2.5">
          <button
            type="button"
            onClick={() => setAlertState(null)}
            className="rounded-xl border border-gray-200 px-4 py-2 text-xs font-semibold text-gray-600 transition hover:bg-gray-50 sm:text-sm"
          >
            Đóng
          </button>
          {isSession && (
            <button
              type="button"
              onClick={handleGoToLogin}
              className="rounded-xl bg-[#1E5631] px-5 py-2 text-xs font-bold text-white transition hover:bg-[#2b7a46] sm:text-sm"
            >
              Đăng nhập lại
            </button>
          )}
        </div>
      </div>
    </div>
  )
}