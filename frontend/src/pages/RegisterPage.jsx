
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiRequest } from '../services/api'

const PASSWORD_RULE_MESSAGE =
  'Mật khẩu phải có ít nhất 8 ký tự, gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt.'

function isStrongPassword(val) {
  return (
    val.length >= 8 &&
    /[A-Z]/.test(val) &&
    /[a-z]/.test(val) &&
    /[0-9]/.test(val) &&
    /[^A-Za-z0-9\s]/.test(val)
  )
}

export default function RegisterPage() {
  const [fullName, setFullName] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [verificationCode, setVerificationCode] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [codeSentMsg, setCodeSentMsg] = useState('')
  const [sendingCode, setSendingCode] = useState(false)
  const [cooldown, setCooldown] = useState(0)
  const [loading, setLoading] = useState(false)

  const navigate = useNavigate()

  useEffect(() => {
    if (cooldown <= 0) return undefined
    const timer = setTimeout(() => setCooldown((c) => Math.max(0, c - 1)), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  const handleSendCode = async () => {
    const cleanEmail = email.trim().toLowerCase()
    if (!cleanEmail || !cleanEmail.includes('@')) {
      setError('Vui lòng nhập địa chỉ email hợp lệ trước khi gửi mã xác thực.')
      return
    }
    if (sendingCode || cooldown > 0) return
    setError('')
    setCodeSentMsg('')
    setSendingCode(true)
    try {
      const res = await apiRequest('/auth/register/send-code', {
        method: 'POST',
        body: JSON.stringify({ email: cleanEmail }),
      })
      setCooldown(60)
      setCodeSentMsg(
        res?.message || `Đã gửi mã xác thực 6 chữ số tới ${cleanEmail}.`
      )
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setError(err?.message || 'Không thể gửi mã xác thực email.')
      }
    } finally {
      setSendingCode(false)
    }
  }

  // Tự động gợi ý username từ phần đầu email nếu người dùng chưa nhập
  const handleEmailChange = (val) => {
    setEmail(val)

    if (!username && val.includes('@')) {
      const suggested = val
        .split('@')[0]
        .replace(/[^a-zA-Z0-9_]/g, '')

      if (suggested.length >= 6) {
        setUsername(suggested)
      }
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    const finalUsername =
      username.trim() ||
      email.split('@')[0].replace(/[^a-zA-Z0-9_]/g, '')

    if (finalUsername.length < 6) {
      setError('Tên đăng nhập phải có ít nhất 6 ký tự.')
      return
    }

    if (!isStrongPassword(password)) {
      setError(PASSWORD_RULE_MESSAGE)
      return
    }

    const cleanCode = verificationCode.trim()
    if (!/^\d{6}$/.test(cleanCode)) {
      setError('Vui lòng nhập đủ 6 chữ số mã xác thực email.')
      return
    }

    setLoading(true)

    try {
      await apiRequest('/auth/candidate/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: fullName.trim(),
          username: finalUsername,
          email: email.trim().toLowerCase(),
          password: password,
          verification_code: cleanCode,
        }),
      })

      navigate('/login', {
        state: { successMessage: 'Đăng ký tài khoản thành công!' },
      })
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setError(
          err.message ||
            'Đăng ký không thành công. Vui lòng kiểm tra lại thông tin.'
        )
      }
    } finally {
      setLoading(false)
    }
  }

  const inputClass =
    'w-full min-w-0 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm outline-none transition placeholder:text-gray-400 focus:border-[#4CAF50] focus:ring-2 focus:ring-[#4CAF50]/20'

  const labelClass =
    'mb-2 block text-sm font-semibold text-gray-700'

  return (
    <main className="flex min-h-[calc(100svh-100px)] w-full items-center justify-center px-4 py-8 sm:px-6 sm:py-12">
      <div className="w-full max-w-md rounded-2xl border border-gray-100 bg-white p-5 shadow-xl sm:p-8">

        {/* Tiêu đề */}
        <div className="mb-6 text-center sm:mb-8">
          <h1 className="text-2xl font-extrabold leading-tight text-[#1E5631] sm:text-3xl">
            Đăng ký Ứng viên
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

        {/* Form đăng ký */}
        <form onSubmit={handleSubmit} className="space-y-5">

          {/* Họ và tên */}
          <div className="min-w-0">
            <label htmlFor="fullName" className={labelClass}>
              Họ và tên
            </label>

            <input
              id="fullName"
              type="text"
              required
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="VD: Nguyễn Văn An"
              className={inputClass}
            />
          </div>

          {/* Email */}
          <div className="min-w-0">
            <label htmlFor="email" className={labelClass}>
              Địa chỉ Email
            </label>

            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => handleEmailChange(e.target.value)}
              placeholder="VD: nguyenvana@gmail.com"
              className={inputClass}
            />
          </div>

          {/* Mã xác thực email */}
          <div className="min-w-0">
            <label htmlFor="verificationCode" className={labelClass}>
              Mã xác thực email{' '}
              <span className="text-xs font-normal text-gray-400">
                (6 chữ số)
              </span>
            </label>
            <div className="flex gap-2">
              <input
                id="verificationCode"
                type="text"
                inputMode="numeric"
                maxLength={6}
                required
                value={verificationCode}
                onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="Nhập mã 6 số"
                className={inputClass}
              />
              <button
                type="button"
                onClick={handleSendCode}
                disabled={sendingCode || cooldown > 0 || !email.trim()}
                className="shrink-0 rounded-xl border border-[#1E5631] bg-[#F3F8F4] px-3.5 py-2.5 text-xs font-bold text-[#1E5631] transition hover:bg-[#E4F0E7] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {sendingCode
                  ? 'Đang gửi...'
                  : cooldown > 0
                    ? `Gửi lại (${cooldown}s)`
                    : 'Gửi mã'}
              </button>
            </div>
            {codeSentMsg && (
              <p className="mt-1.5 text-xs font-medium text-[#1E5631]">{codeSentMsg}</p>
            )}
          </div>

          {/* Tên đăng nhập */}
          <div className="min-w-0">
            <label htmlFor="username" className={labelClass}>
              Tên đăng nhập{' '}
              <span className="text-xs font-normal text-gray-400">
                (từ 6 ký tự)
              </span>
            </label>

            <input
              id="username"
              type="text"
              required
              minLength={6}
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="VD: nguyenvana"
              className={inputClass}
            />
          </div>

          {/* Mật khẩu */}
          <div className="min-w-0">
            <label htmlFor="password" className={labelClass}>
              Mật khẩu{' '}
              <span className="text-xs font-normal text-gray-400">
                (tối thiểu 8 ký tự)
              </span>
            </label>

            <input
              id="password"
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className={inputClass}
            />

            <p className="mt-1.5 text-xs leading-relaxed text-gray-500">
              Yêu cầu mật khẩu: tối thiểu 8 ký tự, bao gồm chữ in hoa (A–Z), chữ in thường (a–z), chữ số (0–9) và ký tự đặc biệt (VD: @, #, $, !).
            </p>
          </div>

          {/* Nút đăng ký */}
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#FF4B6E] px-4 py-3.5 text-sm font-bold text-white shadow-md transition-all hover:bg-[#ed3d60] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Đang khởi tạo tài khoản...' : 'Đăng ký ngay'}
          </button>
        </form>

        {/* Điều hướng */}
        <div className="mt-6 space-y-4 text-center text-sm text-gray-600">
          <p>
            Đã có tài khoản?{' '}
            <Link
              to="/login"
              className="font-bold text-[#1E5631] transition hover:underline"
            >
              Đăng nhập
            </Link>
          </p>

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
