import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import SuccessAlert from '../components/SuccessAlert'
import { apiRequest } from '../services/api'

const STRONG_PW_RE = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).{8,}$/

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') || ''

  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')
  const [isResetDone, setIsResetDone] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (loading) return
    setErrorMsg('')
    setSuccessMsg('')

    if (!token) {
      setErrorMsg('Liên kết đặt lại mật khẩu không hợp lệ hoặc thiếu mã xác thực.')
      return
    }
    if (!STRONG_PW_RE.test(newPassword)) {
      setErrorMsg(
        'Mật khẩu phải có tối thiểu 8 ký tự, gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt.'
      )
      return
    }
    if (newPassword !== confirmPassword) {
      setErrorMsg('Mật khẩu xác nhận không khớp.')
      return
    }

    setLoading(true)
    try {
      await apiRequest('/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify({ token, new_password: newPassword }),
      })
      setSuccessMsg('Đặt lại mật khẩu thành công!')
      setIsResetDone(true)
      setNewPassword('')
      setConfirmPassword('')
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMsg(err?.message || 'Không thể đặt lại mật khẩu. Liên kết có thể đã hết hạn.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="flex min-h-[calc(100svh-100px)] w-full items-center justify-center px-4 py-8 sm:px-6 sm:py-12">
      <SuccessAlert message={successMsg} onClose={() => setSuccessMsg('')} />

      <div className="w-full max-w-md rounded-2xl border border-gray-100 bg-white p-5 shadow-xl sm:p-8">
        <div className="mb-6 text-center sm:mb-8">
          <h1 className="text-2xl font-extrabold leading-tight text-[#1E5631] sm:text-3xl">
            Đặt lại mật khẩu
          </h1>
        </div>

        {errorMsg && (
          <div
            role="alert"
            className="mb-5 break-words rounded-xl border border-red-200 bg-red-50 p-3 text-sm leading-relaxed text-red-700"
          >
            {errorMsg}
          </div>
        )}

        {isResetDone ? (
          <div className="space-y-4 text-center">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-[#1E5631]">
              Đặt lại mật khẩu thành công! Bạn có thể đăng nhập bằng mật khẩu mới ngay bây giờ.
            </div>
            <Link
              to="/login"
              style={{ color: '#FFFFFF' }}
              className="block w-full rounded-xl bg-[#1E5631] px-4 py-3.5 text-sm font-bold !text-white shadow-md transition-all hover:bg-[#2b7a46]"
            >
              Đi tới trang Đăng nhập
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="min-w-0">
              <label htmlFor="new-password" className="mb-2 block text-sm font-semibold text-gray-700">
                Mật khẩu mới
              </label>
              <input
                id="new-password"
                type="password"
                required
                autoComplete="new-password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full min-w-0 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-[#4CAF50] focus:ring-2 focus:ring-[#4CAF50]/20"
              />
              <p className="mt-1.5 text-[11px] text-gray-500">
                Tối thiểu 8 ký tự, gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt.
              </p>
            </div>

            <div className="min-w-0">
              <label htmlFor="confirm-password" className="mb-2 block text-sm font-semibold text-gray-700">
                Xác nhận mật khẩu mới
              </label>
              <input
                id="confirm-password"
                type="password"
                required
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full min-w-0 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-[#4CAF50] focus:ring-2 focus:ring-[#4CAF50]/20"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-[#1E5631] px-4 py-3.5 text-sm font-bold text-white shadow-md transition-all hover:bg-[#2b7a46] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
            >
              {loading ? 'Đang cập nhật...' : 'Cập nhật mật khẩu'}
            </button>
          </form>
        )}

        <div className="mt-6 space-y-4 text-center text-sm text-gray-600">
          <div className="flex flex-wrap items-center justify-center gap-4 text-xs sm:text-sm">
            <Link to="/login" className="font-bold text-[#1E5631] hover:underline">
              Đăng nhập Ứng viên
            </Link>
            <span className="text-gray-300">|</span>
            <Link to="/recruiter/login" className="font-bold text-[#1E5631] hover:underline">
              Đăng nhập Tuyển dụng
            </Link>
          </div>
          <div className="border-t border-gray-100 pt-4">
            <Link
              to="/"
              className="inline-block text-xs font-medium text-gray-500 transition hover:text-[#1E5631] sm:text-sm"
            >
              ← Quay về Trang chủ
            </Link>
          </div>
        </div>
      </div>
    </main>
  )
}
