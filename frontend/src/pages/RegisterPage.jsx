import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout, {
  AuthDivider,
  AuthInputField,
  GoogleAuthButton,
} from '../components/auth/AuthLayout'
import RoleSelectModal from '../components/auth/RoleSelectModal'
import { apiRequest } from '../services/api'

export default function RegisterPage() {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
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

    const cleanEmail = email.trim().toLowerCase()
    const rawPrefix = cleanEmail
      .split('@')[0]
      .replace(/[^a-zA-Z0-9_]/g, '')
    const finalUsername =
      rawPrefix.length >= 3
        ? rawPrefix
        : `user_${Date.now().toString().slice(-6)}`

    try {
      await apiRequest('/auth/candidate/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: fullName.trim(),
          username: finalUsername,
          email: cleanEmail,
          password,
        }),
      })

      setSuccess(
        'Tạo tài khoản ứng viên thành công! Đang chuyển đến trang đăng nhập...'
      )
      setTimeout(() => {
        navigate('/login')
      }, 1000)
    } catch (err) {
      setError(
        err.message ||
          'Đăng ký không thành công. Vui lòng kiểm tra lại thông tin.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      variant="candidate"
      backLinkTo="/"
      backLinkText="Về trang chủ"
      headerPromptText="Bạn là nhà tuyển dụng?"
      headerActionText="Đăng nhập tại đây ↗"
      headerActionTo="/recruiter/register"
    >
      <div className="space-y-3.5">
        <div>
          <h1 className="text-[24px] font-semibold leading-[1.15] tracking-[-0.025em] text-[#332b2a] sm:text-[26px]">
            Tạo tài khoản ứng viên
          </h1>
          <p className="mt-1 text-[12.5px] leading-[1.55] text-[#746d69]">
            Bắt đầu hành trình tìm việc phù hợp cùng CView.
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
          <AuthInputField
            id="candidate-fullname"
            label="Họ và tên"
            icon="user"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            placeholder="Nhập họ và tên của bạn"
          />

          <AuthInputField
            id="candidate-email"
            label="Email"
            icon="mail"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="Nhập địa chỉ email của bạn"
          />

          <AuthInputField
            id="candidate-password"
            label="Mật khẩu"
            icon="lock"
            type="password"
            minLength={6}
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Nhập mật khẩu"
            hint="Tối thiểu 8 ký tự, bao gồm chữ và số."
          />

          <AuthInputField
            id="candidate-confirm-password"
            label="Xác nhận mật khẩu"
            icon="lock"
            type="password"
            minLength={6}
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            placeholder="Nhập lại mật khẩu"
          />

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
              {loading ? 'Đang tạo tài khoản...' : 'Tạo tài khoản miễn phí'}
            </span>
            {!loading && <span aria-hidden="true">→</span>}
          </button>
        </form>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-1 text-[12.5px] text-[#746d69]">
          <div>
            <span>Đã có tài khoản? </span>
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
