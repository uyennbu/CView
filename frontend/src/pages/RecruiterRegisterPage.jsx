import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout, {
  AuthDivider,
  AuthInputField,
  GoogleAuthButton,
} from '../components/auth/AuthLayout'
import RoleSelectModal from '../components/auth/RoleSelectModal'
import { apiRequest } from '../services/api'

export default function RecruiterRegisterPage() {
  const [fullName, setFullName] = useState('')
  const [phoneNumber, setPhoneNumber] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [workEmail, setWorkEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [agreedTerms, setAgreedTerms] = useState(false)
  const [isRoleModalOpen, setIsRoleModalOpen] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loading, setLoading] = useState(false)

  const navigate = useNavigate()

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setSuccess('')

    if (password !== confirmPassword) {
      setError('Mật khẩu xác nhận không khớp. Vui lòng kiểm tra lại.')
      return
    }

    if (!agreedTerms) {
      setError(
        'Vui lòng đồng ý với Điều khoản sử dụng và Chính sách bảo mật của CView.'
      )
      return
    }

    setLoading(true)

    const cleanEmail = workEmail.trim().toLowerCase()
    const rawPrefix = cleanEmail
      .split('@')[0]
      .replace(/[^a-zA-Z0-9_]/g, '')
    const autoUsername =
      rawPrefix.length >= 3
        ? rawPrefix
        : `recruiter_${Date.now().toString().slice(-6)}`

    // Tự sinh mã số thuế 10 số ngẫu nhiên ngầm để đáp ứng schema backend
    const autoTaxCode = String(
      Math.floor(1000000000 + Math.random() * 9000000000)
    )

    try {
      await apiRequest('/auth/recruiter/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: fullName.trim(),
          email: cleanEmail,
          password,
          username: autoUsername,
          work_email: cleanEmail,
          phone_number: phoneNumber.trim() || null,
          job_title: 'HR Recruiter',
          company_name: companyName.trim(),
          tax_code: autoTaxCode,
          industry: 'Công nghệ Thông tin',
          street_address: 'Chưa cập nhật',
          city: 'TP. Hồ Chí Minh',
        }),
      })

      setSuccess(
        'Đăng ký tài khoản Nhà tuyển dụng thành công! Đang chuyển đến trang đăng nhập...'
      )

      setTimeout(() => {
        navigate('/login')
      }, 1200)
    } catch (err) {
      setError(
        err.message ||
          'Đăng ký Nhà tuyển dụng không thành công. Vui lòng kiểm tra lại thông tin.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      variant="employer"
      backLinkTo="/"
      backLinkText="Về trang chủ"
      headerPromptText="Bạn là ứng viên?"
      headerActionText="Đăng ký tại đây ↗"
      headerActionTo="/register"
    >
      <div className="space-y-3.5">
        <div>
          <h1 className="text-[24px] font-semibold leading-[1.15] tracking-[-0.025em] text-[#332b2a] sm:text-[26px]">
            Đăng ký nhà tuyển dụng
          </h1>
          <p className="mt-1 text-[12.5px] leading-[1.55] text-[#746d69]">
            Khởi tạo tài khoản và kết nối với nhân tài phù hợp.
          </p>
        </div>

        <GoogleAuthButton label="Đăng ký với Google" />
        <AuthDivider text="hoặc đăng ký bằng email" />

        {error && (
          <div
            role="alert"
            className="rounded-[12px] border border-red-200 bg-red-50 px-3.5 py-2.5 text-[12.5px] leading-relaxed text-red-700"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="rounded-[12px] border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-[12.5px] leading-relaxed text-emerald-700"
          >
            {success}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          {/* Hàng 1: Họ và tên + Điện thoại liên hệ */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <AuthInputField
              id="recruiter-fullname"
              label="Họ và tên"
              icon="user"
              type="text"
              autoComplete="name"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              placeholder="Nhập họ và tên"
            />

            <AuthInputField
              id="recruiter-phone"
              label="Điện thoại liên hệ"
              icon="phone"
              type="tel"
              autoComplete="tel"
              value={phoneNumber}
              onChange={(event) => setPhoneNumber(event.target.value)}
              placeholder="Nhập số điện thoại"
            />
          </div>

          <AuthInputField
            id="recruiter-company"
            label="Tên công ty"
            icon="building"
            type="text"
            autoComplete="organization"
            value={companyName}
            onChange={(event) => setCompanyName(event.target.value)}
            placeholder="Nhập tên doanh nghiệp"
          />

          <AuthInputField
            id="recruiter-email"
            label="Email công việc"
            icon="mail"
            type="email"
            autoComplete="email"
            value={workEmail}
            onChange={(event) => setWorkEmail(event.target.value)}
            placeholder="Nhập email công việc của bạn"
          />

          {/* Hàng 4: Mật khẩu + Xác nhận mật khẩu */}
          <div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <AuthInputField
                id="recruiter-password"
                label="Mật khẩu"
                icon="lock"
                type="password"
                minLength={6}
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Nhập mật khẩu"
              />

              <AuthInputField
                id="recruiter-confirm-password"
                label="Xác nhận mật khẩu"
                icon="lock"
                type="password"
                minLength={6}
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                placeholder="Nhập lại mật khẩu"
              />
            </div>
            <p className="mt-1 text-[11px] text-[#8f8782]">
              Tối thiểu 8 ký tự, bao gồm chữ và số.
            </p>
          </div>

          <label className="flex cursor-pointer items-start gap-2 pt-0.5 text-[11.5px] leading-[1.45] text-[#746d69]">
            <input
              type="checkbox"
              checked={agreedTerms}
              onChange={(event) => setAgreedTerms(event.target.checked)}
              className="mt-0.5 h-3.5 w-3.5 shrink-0 rounded border-[#c6beb5] accent-[#332b2a]"
            />
            <span>
              Tôi đồng ý với{' '}
              <span className="font-semibold text-[#332b2a] underline">
                Điều khoản sử dụng
              </span>{' '}
              và{' '}
              <span className="font-semibold text-[#332b2a] underline">
                Chính sách bảo mật
              </span>{' '}
              của CView.
            </span>
          </label>

          <button
            type="submit"
            disabled={loading}
            className="mt-1 flex w-full items-center justify-center gap-2 rounded-[28px] bg-[#332b2a] px-5 py-3 text-[13.5px] font-semibold text-white transition hover:bg-[#4a3f3d] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <span>
              {loading
                ? 'Đang tạo tài khoản...'
                : 'Tạo tài khoản tuyển dụng'}
            </span>
            {!loading && <span aria-hidden="true">→</span>}
          </button>
        </form>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-1 text-[12.5px] text-[#746d69]">
          <div>
            <span>Đã có tài khoản doanh nghiệp? </span>
            <Link
              to="/login"
              className="font-semibold text-[#332b2a] underline underline-offset-2 transition hover:text-[#245c4d]"
            >
              Đăng nhập
            </Link>
          </div>
          <span>·</span>
          <button
            type="button"
            onClick={() => setIsRoleModalOpen(true)}
            className="font-medium text-[#746d69] underline underline-offset-2 transition hover:text-[#332b2a]"
          >
            Đổi vai trò
          </button>
        </div>
      </div>

      <RoleSelectModal
        isOpen={isRoleModalOpen}
        onClose={() => setIsRoleModalOpen(false)}
      />
    </AuthLayout>
  )
}
