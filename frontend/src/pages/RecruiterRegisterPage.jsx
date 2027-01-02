import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiRequest } from '../services/api'

const PASSWORD_RULE_MESSAGE =
  'Mật khẩu phải có ít nhất 8 ký tự, gồm chữ in hoa, chữ in thường, số và ký tự đặc biệt.'
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const TAX_CODE_REGEX = /^[0-9]{10}(-[0-9]{3})?$/

function isStrongPassword(val) {
  return (
    val.length >= 8 &&
    /[A-Z]/.test(val) &&
    /[a-z]/.test(val) &&
    /[0-9]/.test(val) &&
    /[^A-Za-z0-9\s]/.test(val)
  )
}

export default function RecruiterRegisterPage() {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [verificationCode, setVerificationCode] = useState('')
  const [password, setPassword] = useState('')
  const [phoneNumber, setPhoneNumber] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [taxCode, setTaxCode] = useState('')
  const [industry, setIndustry] = useState('Công nghệ Thông tin')
  const [city, setCity] = useState('TP. Hồ Chí Minh')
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
    if (!EMAIL_REGEX.test(cleanEmail)) {
      setError('Vui lòng nhập email công vụ hợp lệ trước khi gửi mã xác thực.')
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

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (loading) return
    setError('')

    const cleanFullName = fullName.trim()
    const cleanEmail = email.trim().toLowerCase()
    const cleanCode = verificationCode.trim()
    const cleanPhone = phoneNumber.trim()
    const cleanJobTitle = jobTitle.trim()
    const cleanCompanyName = companyName.trim()
    const cleanTaxCode = taxCode.trim()
    const cleanIndustry = industry.trim()
    const cleanCity = city.trim()

    if (!cleanFullName) {
      setError('Vui lòng nhập họ và tên.')
      return
    }
    if (!EMAIL_REGEX.test(cleanEmail)) {
      setError('Vui lòng nhập email công vụ hợp lệ.')
      return
    }
    if (!isStrongPassword(password)) {
      setError(PASSWORD_RULE_MESSAGE)
      return
    }
    if (!/^\d{6}$/.test(cleanCode)) {
      setError('Vui lòng nhập đủ 6 chữ số mã xác thực email.')
      return
    }
    if (!cleanPhone) {
      setError('Vui lòng nhập số điện thoại.')
      return
    }
    if (!cleanJobTitle) {
      setError('Vui lòng nhập chức vụ / vị trí.')
      return
    }
    if (!cleanCompanyName) {
      setError('Vui lòng nhập tên công ty / doanh nghiệp.')
      return
    }
    if (cleanTaxCode && !TAX_CODE_REGEX.test(cleanTaxCode)) {
      setError('Mã số thuế gồm 10 chữ số hoặc 10 chữ số kèm -3 chữ số (VD: 0312345678-001).')
      return
    }
    if (cleanIndustry.length < 2) {
      setError('Vui lòng nhập lĩnh vực hoạt động (tối thiểu 2 ký tự).')
      return
    }
    if (cleanCity.length < 2) {
      setError('Vui lòng nhập tỉnh / thành phố (tối thiểu 2 ký tự).')
      return
    }

    setLoading(true)

    const rawPrefix = cleanEmail.split('@')[0].replace(/[^a-zA-Z0-9_]/g, '')
    const autoUsername =
      rawPrefix.length >= 6
        ? rawPrefix.slice(0, 50)
        : `recruiter_${rawPrefix || 'user'}_${String(Date.now()).slice(-4)}`

    try {
      await apiRequest('/auth/recruiter/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: cleanFullName,
          email: cleanEmail,
          password: password,
          username: autoUsername,
          work_email: cleanEmail,
          phone_number: cleanPhone,
          job_title: cleanJobTitle,
          company_name: cleanCompanyName,
          tax_code: cleanTaxCode || null,
          industry: cleanIndustry,
          street_address: 'Chưa cập nhật',
          city: cleanCity,
          verification_code: cleanCode,
        }),
      })

      navigate('/recruiter/login', {
        state: { successMessage: 'Đăng ký tài khoản thành công!' },
      })
    } catch (err) {
      if (!err?.isSessionExpired && !err?.isServerError) {
        setError(
          err?.message ||
            'Đăng ký Nhà tuyển dụng không thành công. Vui lòng kiểm tra lại thông tin.'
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
      <div className="w-full max-w-2xl rounded-2xl border border-gray-100 bg-white p-5 shadow-xl sm:p-7 lg:p-8">

        {/* Tiêu đề */}
        <div className="mb-6 text-center sm:mb-8">
          <h1 className="break-words text-2xl font-extrabold leading-tight text-[#1A241E] sm:text-3xl">
            Đăng ký tài khoản Tuyển dụng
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

          {/* Họ tên */}
          <div className="min-w-0">
            <label htmlFor="fullName" className={labelClass}>
              Họ và tên *
            </label>

            <input
              id="fullName"
              type="text"
              required
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="VD: Nguyễn Tuyển Dụng"
              className={inputClass}
            />
          </div>

          {/* Email và mật khẩu */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">

            <div className="min-w-0">
              <label htmlFor="email" className={labelClass}>
                Email công vụ *
              </label>

              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => {
                  const nextEmail = e.target.value
                  setEmail(nextEmail)
                  if (codeSentMsg && nextEmail.trim().toLowerCase() !== email.trim().toLowerCase()) {
                    setCodeSentMsg('')
                  }
                }}
                placeholder="hr@congty.com"
                className={inputClass}
              />
            </div>

            <div className="min-w-0">
              <label htmlFor="password" className={labelClass}>
                Mật khẩu *{' '}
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
                aria-describedby="password-hint"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className={inputClass}
              />

              <p id="password-hint" className="mt-1.5 text-xs leading-relaxed text-gray-500">
                Gồm chữ in hoa (A–Z), in thường (a–z), số (0–9) và ký tự đặc biệt (VD: @, #, $, !).
              </p>
            </div>
          </div>

          {/* Mã xác thực email */}
          <div className="min-w-0">
            <label htmlFor="verificationCode" className={labelClass}>
              Mã xác thực email *{' '}
              <span className="text-xs font-normal text-gray-400">
                (6 chữ số)
              </span>
            </label>
            <div className="flex gap-2">
              <input
                id="verificationCode"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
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
                className="shrink-0 rounded-xl border border-[#1A241E] bg-[#F3F8F4] px-4 py-2.5 text-xs font-bold text-[#1A241E] transition hover:bg-[#E4F0E7] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {sendingCode
                  ? 'Đang gửi...'
                  : cooldown > 0
                    ? `Gửi lại (${cooldown}s)`
                    : 'Gửi mã'}
              </button>
            </div>
            {codeSentMsg && (
              <p role="status" className="mt-1.5 text-xs font-medium text-[#1E5631]">{codeSentMsg}</p>
            )}
          </div>

          {/* Số điện thoại và chức vụ */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">

            <div className="min-w-0">
              <label htmlFor="phoneNumber" className={labelClass}>
                Số điện thoại *
              </label>

              <input
                id="phoneNumber"
                type="tel"
                required
                autoComplete="tel"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="VD: 0912345678"
                className={inputClass}
              />
            </div>

            <div className="min-w-0">
              <label htmlFor="jobTitle" className={labelClass}>
                Chức vụ / Vị trí *
              </label>

              <input
                id="jobTitle"
                type="text"
                required
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="VD: HR Manager, Lead Recruiter"
                className={inputClass}
              />
            </div>
          </div>

          {/* Tên công ty */}
          <div className="min-w-0">
            <label htmlFor="companyName" className={labelClass}>
              Tên công ty / Doanh nghiệp *
            </label>

            <input
              id="companyName"
              type="text"
              required
              autoComplete="organization"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="VD: Cty Cổ Phần Công Nghệ CView"
              className={inputClass}
            />
          </div>

          {/* Mã số thuế, lĩnh vực, thành phố */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="min-w-0">
              <label htmlFor="taxCode" className={labelClass}>
                Mã số thuế
              </label>
              <input
                id="taxCode"
                type="text"
                pattern="[0-9]{10}(-[0-9]{3})?"
                title="Mã số thuế gồm 10 chữ số hoặc 10 chữ số kèm -3 chữ số (VD: 0312345678 hoặc 0312345678-001)."
                aria-describedby="taxCode-hint"
                value={taxCode}
                onChange={(e) => setTaxCode(e.target.value.replace(/\s+/g, ''))}
                placeholder="VD: 0312345678"
                className={inputClass}
              />
              <p id="taxCode-hint" className="mt-1.5 text-xs leading-relaxed text-gray-500">
                Không bắt buộc, có thể bổ sung sau khi xác thực.
              </p>
            </div>

            <div className="min-w-0">
              <label htmlFor="industry" className={labelClass}>
                Lĩnh vực *
              </label>
              <input
                id="industry"
                type="text"
                required
                minLength={2}
                value={industry}
                onChange={(e) => setIndustry(e.target.value)}
                placeholder="VD: Công nghệ Thông tin"
                className={inputClass}
              />
            </div>

            <div className="min-w-0">
              <label htmlFor="city" className={labelClass}>
                Tỉnh / Thành phố *
              </label>
              <input
                id="city"
                type="text"
                required
                minLength={2}
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder="VD: TP. Hồ Chí Minh"
                className={inputClass}
              />
            </div>
          </div>

          {/* Nút đăng ký */}
          <button
            type="submit"
            disabled={loading}
            className="mt-2 w-full rounded-xl bg-[#1A241E] px-4 py-3.5 text-sm font-bold text-white shadow-md transition-all hover:bg-[#1E5631] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading
              ? 'Đang tạo hồ sơ doanh nghiệp...'
              : 'Đăng ký Tuyển dụng'}
          </button>
        </form>

        {/* Điều hướng */}
        <div className="mt-6 space-y-4 text-center text-sm text-gray-600">
          <p>
            Đã có tài khoản Nhà tuyển dụng?{' '}
            <Link
              to="/recruiter/login"
              className="font-bold text-[#1A241E] transition hover:text-[#1E5631] hover:underline"
            >
              Đăng nhập ngay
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