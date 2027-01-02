import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { apiRequest } from '../../services/api'

export default function DeleteAccountSection() {
  const [open, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { logout } = useAuth()
  const navigate = useNavigate()

  const handleConfirmDelete = async (e) => {
    e.preventDefault()
    if (!password.trim() || submitting) return
    setError('')
    setSubmitting(true)
    try {
      await apiRequest('/auth/me/delete', {
        method: 'POST',
        body: JSON.stringify({ password }),
      })
      setOpen(false)
      logout()
      navigate('/', { state: { successMessage: 'Tài khoản của bạn đã được xóa.' } })
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setError(err?.message || 'Không thể xóa tài khoản. Vui lòng thử lại.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="rounded-2xl border border-red-200 bg-red-50/50 p-5 shadow-sm sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-base font-bold text-red-700">Xóa tài khoản</h3>
            <p className="mt-1 text-xs leading-relaxed text-red-700/80">
              Sau khi xóa, tài khoản sẽ ngừng hoạt động và toàn bộ phiên đăng nhập sẽ bị thu hồi.
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              setPassword('')
              setError('')
              setOpen(true)
            }}
            className="rounded-full border border-red-300 bg-white px-5 py-2.5 text-xs font-bold text-red-700 transition hover:bg-red-600 hover:text-white"
          >
            Xóa tài khoản
          </button>
        </div>
      </div>

      {open && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-account-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs"
          onClick={() => !submitting && setOpen(false)}
        >
          <div
            className="w-full max-w-md rounded-2xl border border-red-100 bg-white p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <h4 id="delete-account-title" className="text-lg font-extrabold text-red-700">
              Xác nhận xóa tài khoản
            </h4>
            <p className="mt-2 text-xs leading-relaxed text-gray-600">
              Hành động này sẽ vô hiệu hóa tài khoản và đăng xuất khỏi tất cả thiết bị. Nhập mật khẩu hiện tại để xác nhận:
            </p>

            {error && (
              <div
                role="alert"
                className="mt-3 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700"
              >
                {error}
              </div>
            )}

            <form onSubmit={handleConfirmDelete} className="mt-4 space-y-4">
              <div>
                <label htmlFor="delete-account-password" className="mb-1.5 block text-xs font-semibold text-gray-700">
                  Mật khẩu hiện tại
                </label>
                <input
                  id="delete-account-password"
                  type="password"
                  required
                  minLength={6}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5 text-sm outline-none focus:border-red-500 focus:ring-2 focus:ring-red-500/20"
                />
              </div>

              <div className="flex justify-end gap-2.5">
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => setOpen(false)}
                  className="rounded-xl border border-gray-200 px-4 py-2 text-xs font-semibold text-gray-600 hover:bg-gray-50 disabled:opacity-50"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={submitting || !password.trim()}
                  className="rounded-xl bg-red-600 px-4 py-2 text-xs font-bold text-white transition hover:bg-red-700 disabled:opacity-50"
                >
                  {submitting ? 'Đang xóa...' : 'Xác nhận xóa'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  )
}
