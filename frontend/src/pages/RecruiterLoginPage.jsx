
import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import SuccessAlert from '../components/SuccessAlert'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

export default function RecruiterLoginPage() {
  const [usernameOrEmail, setUsernameOrEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [successMessage, setSuccessMessage] = useState(
    () => location.state?.successMessage || ''
  )

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const data = await apiRequest('/auth/recruiter/login', {
        method: 'POST',
        body: JSON.stringify({
          username_or_email: usernameOrEmail.trim(),
          password: password,
        }),
      })

      await login(data)
      const rawFrom = location.state?.from
      const safeFrom =
        typeof rawFrom === 'string' && rawFrom.startsWith('/') && !rawFrom.startsWith('//') && rawFrom !== '/recruiter/login'
          ? rawFrom
          : null
      navigate(safeFrom || '/recruiter/dashboard', { replace: true })
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setError(
          err.message ||
            'Đăng nhập Nhà tuyển dụng không thành công. Vui lòng kiểm tra lại thông tin.'
        )
      }
    } finally {
      setLoading(false)
    }
  }

  const inputClass =
    'w-full min-w-0 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-[#1A241E] focus:ring-2 focus:ring-[#1A241E]/20'

  const labelClass =
    'mb-2 block text-sm font-semibold text-gray-700'

  return (
    <main className="flex min-h-[calc(100svh-100px)] w-full items-center justify-center px-4 py-8 sm:px-6 sm:py-12">
      <SuccessAlert
        message={successMessage}
        onClose={() => setSuccessMessage('')}
      />
      <div className="w-full max-w-md rounded-2xl border border-gray-100 bg-white p-5 shadow-xl sm:p-8">

        {/* Tiêu đề */}
        <div className="mb-6 text-center sm:mb-8">
          <h1 className="break-words text-2xl font-extrabold leading-tight text-[#1A241E] sm:text-3xl">
            Đăng nhập Nhà tuyển dụng
          </h1>
        </div>

        {/* Thông báo lỗi */}
        {error && (
          <div
            role="alert"
            className="mb-5 break-words rounded-xl border border-red-200 bg-red-50 p-3 text-sm leading-relaxed text-red-700"
          >
            {error}
          </div>
        )}

        {/* Form đăng nhập */}
        <form onSubmit={handleSubmit} className="space-y-5">

          {/* Email hoặc tên đăng nhập */}
          <div className="min-w-0">
            <label htmlFor="usernameOrEmail" className={labelClass}>
              Email công vụ hoặc Tên đăng nhập
            </label>

            <input
              id="usernameOrEmail"
              type="text"
              required
              autoComplete="username"
              value={usernameOrEmail}
              onChange={(e) => setUsernameOrEmail(e.target.value)}
              placeholder="VD: recruiter01@techcorp.vn"
              className={inputClass}
            />
          </div>

          {/* Mật khẩu */}
          <div className="min-w-0">
            <label htmlFor="password" className={labelClass}>
              Mật khẩu
            </label>

            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className={inputClass}
            />
            <div className="mt-1.5 text-right">
              <Link to="/forgot-password" className="text-xs font-semibold text-[#1E5631] hover:underline">
                Quên mật khẩu?
              </Link>
            </div>
          </div>

          {/* Nút đăng nhập */}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#1A241E] px-4 py-3.5 text-sm font-bold text-white shadow-md transition-all hover:bg-[#1E5631] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Đang xác thực...' : 'Đăng nhập Tuyển dụng'}
          </button>
        </form>

        {/* Điều hướng */}
        <div className="mt-6 space-y-4 text-center text-sm text-gray-600">
          <p>
            Doanh nghiệp chưa có tài khoản?{' '}
            <Link
              to="/recruiter/register"
              className="font-bold text-[#1E5631] transition hover:underline"
            >
              Đăng ký ngay
            </Link>
          </p>

          <div className="border-t border-gray-100 pt-4">
            <Link
              to="/"
              className="inline-block text-xs font-medium text-gray-500 transition hover:text-[#1A241E] sm:text-sm"
            >
              ← Quay về Trang chủ
            </Link>
          </div>
        </div>

      </div>
    </main>
  )
}
