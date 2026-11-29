import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import AuthLayout, {
  AuthDivider,
  AuthInputField,
  GoogleAuthButton,
} from '../components/auth/AuthLayout'
import RoleSelectModal from '../components/auth/RoleSelectModal'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

export default function LoginPage() {
  const [searchParams] = useSearchParams()
  const [usernameOrEmail, setUsernameOrEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(true)
  const [isRoleModalOpen, setIsRoleModalOpen] = useState(
    () => searchParams.get('selectRole') === '1'
  )
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)

    const payload = {
      username_or_email: usernameOrEmail.trim(),
      password,
    }

    try {
      let data
      let isRecruiterAccount = false

      try {
        data = await apiRequest('/auth/candidate/login', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
      } catch (candidateErr) {
        try {
          data = await apiRequest('/auth/recruiter/login', {
            method: 'POST',
            body: JSON.stringify(payload),
          })
          isRecruiterAccount = true
        } catch {
          throw candidateErr
        }
      }

      const profile = await login(data)
      if (isRecruiterAccount || profile?.roles?.includes('RECRUITER')) {
        navigate('/recruiter/dashboard')
      } else {
        navigate('/')
      }
    } catch (err) {
      setError(
        err.message ||
          'Đăng nhập không thành công. Vui lòng kiểm tra lại email và mật khẩu.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout
      variant="login"
      backLinkTo="/jobs"
      backLinkText="Quay lại tìm việc"
    >
      <div className="space-y-4">
        <div>
          <h1 className="text-[24px] font-semibold leading-[1.15] tracking-[-0.025em] text-[#332b2a] sm:text-[26px]">
            Chào mừng bạn trở lại!
          </h1>
          <p className="mt-1.5 text-[12.5px] leading-[1.55] text-[#746d69]">
            Đăng nhập để tiếp tục tìm kiếm công việc và những cơ hội dành riêng cho bạn.
          </p>
        </div>

        <GoogleAuthButton label="Tiếp tục với Google" />
        <AuthDivider text="hoặc đăng nhập bằng email" />

        {error && (
          <div
            role="alert"
            className="rounded-[12px] border border-red-200 bg-red-50 px-3.5 py-2.5 text-[12.5px] leading-relaxed text-red-700"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <AuthInputField
            id="login-email"
            label="Email"
            icon="mail"
            type="text"
            autoComplete="username"
            value={usernameOrEmail}
            onChange={(event) => setUsernameOrEmail(event.target.value)}
            placeholder="Nhập địa chỉ email của bạn"
          />

          <AuthInputField
            id="login-password"
            label="Mật khẩu"
            icon="lock"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Nhập mật khẩu"
          />

          <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5 text-[12px]">
            <label className="inline-flex cursor-pointer items-center gap-2 text-[#332b2a]">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
                className="h-3.5 w-3.5 rounded border-[#c6beb5] accent-[#332b2a]"
              />
              <span>Ghi nhớ đăng nhập</span>
            </label>

            <button
              type="button"
              onClick={() =>
                setError('Vui lòng liên hệ bộ phận hỗ trợ CView để đặt lại mật khẩu.')
              }
              className="font-semibold text-[#332b2a] transition hover:underline"
            >
              Quên mật khẩu?
            </button>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="mt-1 flex w-full items-center justify-center gap-2 rounded-[28px] bg-[#332b2a] px-5 py-3 text-[13.5px] font-semibold text-white transition hover:bg-[#4a3f3d] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <span>{loading ? 'Đang xử lý...' : 'Đăng nhập'}</span>
            {!loading && <span aria-hidden="true">→</span>}
          </button>
        </form>

        <div className="pt-1 text-center text-[12.5px] text-[#746d69]">
          <span>Chưa có tài khoản? </span>
          <button
            type="button"
            onClick={() => setIsRoleModalOpen(true)}
            className="font-semibold text-[#332b2a] underline underline-offset-2 transition hover:text-[#245c4d]"
          >
            Đăng ký tại đây
          </button>
        </div>

        <p className="text-center text-[11px] leading-[1.45] text-[#8f8782]">
          Bằng việc tiếp tục, bạn đồng ý với{' '}
          <span className="underline">Điều khoản sử dụng</span> và{' '}
          <span className="underline">Chính sách bảo mật</span> của CView.
        </p>
      </div>

      <RoleSelectModal
        isOpen={isRoleModalOpen}
        onClose={() => setIsRoleModalOpen(false)}
        onSelectLogin={() => setIsRoleModalOpen(false)}
      />
    </AuthLayout>
  )
}
