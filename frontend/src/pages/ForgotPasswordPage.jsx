import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import SuccessAlert from '../components/SuccessAlert'
import { apiRequest } from '../services/api'

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [submittedEmail, setSubmittedEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')
  const [cooldown, setCooldown] = useState(0)

  useEffect(() => {
    if (cooldown <= 0) return undefined
    const timer = setTimeout(() => setCooldown((c) => Math.max(0, c - 1)), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  const sendResetRequest = async (targetEmail, isResend = false) => {
    const cleanEmail = targetEmail.trim()
    if (!cleanEmail || loading) return
    setErrorMsg('')
    setLoading(true)
    try {
      const res = await apiRequest('/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify({ email: cleanEmail }),
      })
      setSubmittedEmail(cleanEmail)
      setCooldown(30)
      setSuccessMsg(
        res?.message ||
          (isResend
            ? `Nếu ${cleanEmail} đã đăng ký và đang hoạt động, liên kết đặt lại mật khẩu đã được gửi lại.`
            : `Nếu ${cleanEmail} đã đăng ký và đang hoạt động, liên kết đặt lại mật khẩu đã được gửi.`)
      )
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setErrorMsg(err?.message || 'Không thể gửi yêu cầu khôi phục mật khẩu.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSuccessMsg('')
    await sendResetRequest(email, false)
  }

  const handleResend = async () => {
    if (cooldown > 0 || loading) return
    await sendResetRequest(submittedEmail || email, true)
  }

  return (
    <main className="flex min-h-[calc(100svh-100px)] w-full items-center justify-center px-4 py-8 sm:px-6 sm:py-12">
      <SuccessAlert message={successMsg} onClose={() => setSuccessMsg('')} />

      <div className="w-full max-w-md rounded-2xl border border-gray-100 bg-white p-5 shadow-xl sm:p-8">
        <div className="mb-6 text-center sm:mb-8">
          <h1 className="text-2xl font-extrabold leading-tight text-[#1E5631] sm:text-3xl">
            Khôi phục mật khẩu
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

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="min-w-0">
            <label htmlFor="forgot-email" className="mb-2 block text-sm font-semibold text-gray-700">
              Email tài khoản
            </label>
            <input
              id="forgot-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="w-full min-w-0 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-[#4CAF50] focus:ring-2 focus:ring-[#4CAF50]/20"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#1E5631] px-4 py-3.5 text-sm font-bold text-white shadow-md transition-all hover:bg-[#2b7a46] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
          >
            {loading ? 'Đang gửi yêu cầu...' : 'Gửi liên kết đặt lại mật khẩu'}
          </button>
        </form>

        {submittedEmail && (
          <div className="mt-4 rounded-xl border border-[#1E5631]/15 bg-[#F8FCF9] px-4 py-3 text-center text-xs text-gray-600">
            Chưa nhận được liên kết?{' '}
            <button
              type="button"
              onClick={handleResend}
              disabled={cooldown > 0 || loading}
              className="font-bold text-[#1E5631] hover:underline disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
            >
              {cooldown > 0 ? `Gửi lại (${cooldown}s)` : 'Gửi lại'}
            </button>
          </div>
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
