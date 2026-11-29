import { useState } from 'react'
import { Link } from 'react-router-dom'
import loginIllustration from '../../assets/auth/auth-login-illustration.svg'
import candidateIllustration from '../../assets/auth/auth-candidate-illustration.svg'
import employerIllustration from '../../assets/auth/auth-employer-illustration.svg'

const PANEL_THEMES = {
  login: {
    bgClass: 'bg-[#edeaff]',
    eyebrow: null,
    titleLines: ['Kết nối công việc,', 'kết nối ước mơ.'],
    subtitle:
      'Kết nối với cơ hội phù hợp và tự tin viết tiếp hành trình nghề nghiệp của bạn.',
    illustration: loginIllustration,
    illustrationAlt: 'Minh họa kết nối công việc CView',
    benefits: [
      'Khám phá và lưu những công việc yêu thích',
      'Theo dõi hành trình ứng tuyển của bạn',
      'Phân tích CV, tự tin với từng cơ hội',
    ],
    footerTagline: '© 2026 CView. Cùng bạn bước tiếp.',
  },
  candidate: {
    bgClass: 'bg-[#edeaff]',
    eyebrow: null,
    titleLines: ['Kết nối công việc,', 'kết nối ước mơ.'],
    subtitle:
      'Kết nối với cơ hội phù hợp và tự tin viết tiếp hành trình nghề nghiệp của bạn.',
    illustration: candidateIllustration,
    illustrationAlt: 'Minh họa đăng ký ứng viên CView',
    benefits: [
      'Khám phá và lưu những công việc yêu thích',
      'Theo dõi hành trình ứng tuyển của bạn',
      'Phân tích CV, tự tin với từng cơ hội',
    ],
    footerTagline: '© 2026 CView. Cùng bạn bước tiếp.',
  },
  employer: {
    bgClass: 'bg-[#d7eee6]',
    eyebrow: 'XÂY DỰNG ĐỘI NGŨ CÙNG CVIEW',
    titleLines: ['Hãy cùng chúng tôi tìm đồng đội'],
    subtitle:
      'Đăng ký doanh nghiệp và bắt đầu kết nối với những nhân tài phù hợp cùng CView.',
    illustration: employerIllustration,
    illustrationAlt: 'Minh họa đăng ký nhà tuyển dụng CView',
    benefits: [
      'Đăng và quản lý tin tuyển dụng tập trung',
      'Tiếp cận ứng viên phù hợp với doanh nghiệp',
      'Theo dõi hồ sơ và quy trình tuyển dụng',
    ],
    footerTagline: '© 2026 CView. Cùng bạn xây dựng đội ngũ.',
  },
}

export function GoogleAuthButton({ label, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex w-full items-center justify-center gap-2 rounded-[26px] border border-[#d9d2ca] bg-white px-4 py-2 text-[12.5px] font-medium text-[#332b2a] transition hover:bg-[#faf4e8]"
    >
      <svg
        width="16"
        height="16"
        viewBox="0 0 18 18"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M17.64 9.2045C17.64 8.5663 17.5827 7.9527 17.4764 7.3636H9V10.845H13.8436C13.635 11.97 13.0009 12.9231 12.0477 13.5613V15.8195H14.9564C16.6582 14.2527 17.64 11.9454 17.64 9.2045Z"
          fill="#4285F4"
        />
        <path
          d="M9 18C11.43 18 13.4673 17.1941 14.9564 15.8195L12.0477 13.5613C11.2418 14.1013 10.2109 14.4204 9 14.4204C6.65591 14.4204 4.67182 12.8372 3.96409 10.71H0.957275V13.0418C2.43818 15.9831 5.48182 18 9 18Z"
          fill="#34A853"
        />
        <path
          d="M3.96409 10.71C3.78409 10.17 3.68182 9.59318 3.68182 9C3.68182 8.40682 3.78409 7.83 3.96409 7.29V4.95818H0.957275C0.347727 6.17318 0 7.54773 0 9C0 10.4523 0.347727 11.8268 0.957275 13.0418L3.96409 10.71Z"
          fill="#FBBC05"
        />
        <path
          d="M9 3.57955C10.3214 3.57955 11.5077 4.03364 12.4405 4.92545L15.0218 2.34409C13.4632 0.891818 11.4259 0 9 0C5.48182 0 2.43818 2.01682 0.957275 4.95818L3.96409 7.29C4.67182 5.16273 6.65591 3.57955 9 3.57955Z"
          fill="#EA4335"
        />
      </svg>
      <span>{label}</span>
    </button>
  )
}

export function AuthDivider({ text }) {
  return (
    <div className="flex items-center gap-3">
      <div className="h-px flex-1 bg-[#e1dad1]" />
      <span className="text-[11px] text-[#746d69]">{text}</span>
      <div className="h-px flex-1 bg-[#e1dad1]" />
    </div>
  )
}

const INPUT_ICONS = {
  user: (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#746d69" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0" aria-hidden="true">
      <path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  ),
  mail: (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#746d69" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0" aria-hidden="true">
      <rect width="20" height="16" x="2" y="4" rx="2" />
      <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" />
    </svg>
  ),
  phone: (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#746d69" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0" aria-hidden="true">
      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
    </svg>
  ),
  building: (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#746d69" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0" aria-hidden="true">
      <rect width="16" height="20" x="4" y="2" rx="2" ry="2" />
      <path d="M9 22v-4h6v4" />
      <path d="M8 6h.01" />
      <path d="M16 6h.01" />
      <path d="M12 6h.01" />
      <path d="M12 10h.01" />
      <path d="M12 14h.01" />
      <path d="M16 10h.01" />
      <path d="M16 14h.01" />
      <path d="M8 10h.01" />
      <path d="M8 14h.01" />
    </svg>
  ),
  lock: (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#746d69" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0" aria-hidden="true">
      <rect width="18" height="11" x="3" y="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  ),
}

export function AuthInputField({
  id,
  label,
  icon = 'mail',
  type = 'text',
  value,
  onChange,
  placeholder,
  autoComplete,
  required = true,
  minLength,
  hint,
}) {
  const [showPassword, setShowPassword] = useState(false)
  const isPassword = type === 'password'
  const inputType = isPassword ? (showPassword ? 'text' : 'password') : type

  return (
    <div>
      <label
        htmlFor={id}
        className="mb-1 block text-[11.5px] font-semibold text-[#332b2a]"
      >
        {label}
      </label>
      <div className="flex items-center gap-2 rounded-[11px] border border-[#d9d2ca] bg-white px-3 py-2 focus-within:border-[#332b2a]">
        {INPUT_ICONS[icon]}
        <input
          id={id}
          type={inputType}
          required={required}
          minLength={minLength}
          autoComplete={autoComplete}
          value={value}
          onChange={onChange}
          placeholder={placeholder}
          className="w-full min-w-0 bg-transparent text-[12.5px] text-[#332b2a] outline-none placeholder:text-[#a29b95]"
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setShowPassword((prev) => !prev)}
            aria-label={showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
            className="shrink-0 text-[#a29b95] transition hover:text-[#332b2a]"
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" />
              <circle cx="12" cy="12" r="3" />
            </svg>
          </button>
        )}
      </div>
      {hint && <p className="mt-0.5 text-[10.5px] text-[#8f8782]">{hint}</p>}
    </div>
  )
}

export default function AuthLayout({
  variant = 'login',
  backLinkTo = '/jobs',
  backLinkText = 'Quay lại tìm việc',
  headerPromptText,
  headerActionText,
  headerActionTo,
  onHeaderActionClick,
  children,
}) {
  const theme = PANEL_THEMES[variant] || PANEL_THEMES.login

  return (
    <div className="flex min-h-svh flex-col justify-between bg-[#fff9ed] text-[#332b2a] lg:h-svh lg:overflow-hidden">
      {/* Authentication Header */}
      <header className="mx-auto flex w-full max-w-[1320px] shrink-0 flex-wrap items-center justify-between gap-4 px-5 py-2.5 sm:px-8 lg:px-10">
        <div className="flex items-center gap-6 sm:gap-8">
          <Link
            to="/"
            className="text-[21px] font-bold leading-none tracking-[-0.02em] text-[#332b2a]"
          >
            CView.
          </Link>

          <Link
            to={backLinkTo}
            className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[#746d69] transition hover:text-[#332b2a]"
          >
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="m15 18-6-6 6-6" />
            </svg>
            <span>{backLinkText}</span>
          </Link>
        </div>

        {(headerPromptText || headerActionText) && (
          <div className="flex items-center gap-1.5 text-[12px]">
            {headerPromptText && (
              <span className="text-[#746d69]">{headerPromptText}</span>
            )}
            {headerActionText &&
              (onHeaderActionClick ? (
                <button
                  type="button"
                  onClick={onHeaderActionClick}
                  className="font-semibold text-[#332b2a] underline underline-offset-2 transition hover:text-[#245c4d]"
                >
                  {headerActionText}
                </button>
              ) : (
                <Link
                  to={headerActionTo || '/login'}
                  className="font-semibold text-[#332b2a] underline underline-offset-2 transition hover:text-[#245c4d]"
                >
                  {headerActionText}
                </Link>
              ))}
          </div>
        )}
      </header>

      {/* Main 2-column Auth Workspace */}
      <main className="mx-auto grid w-full max-w-[1260px] flex-1 grid-cols-1 items-center gap-6 px-5 py-1.5 sm:px-8 lg:min-h-0 lg:grid-cols-12 lg:gap-10 lg:px-10">
        {/* Cột trái: Career / Employer Welcome Panel */}
        <section
          aria-label="Giới thiệu CView"
          className={`flex h-full max-h-[calc(100svh-104px)] flex-col justify-between rounded-[24px] p-5 sm:p-6 lg:col-span-6 lg:px-8 lg:py-6 ${theme.bgClass}`}
        >
          <div className="shrink-0">
            {theme.eyebrow && (
              <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.04em] text-[#245c4d]">
                {theme.eyebrow}
              </p>
            )}
            <h2 className="font-serif text-[26px] font-bold leading-[1.08] tracking-[-0.02em] text-[#332b2a] sm:text-[30px] xl:text-[34px]">
              {theme.titleLines.map((line) => (
                <span key={line} className="block">
                  {line}
                </span>
              ))}
            </h2>
            <p className="mt-1.5 max-w-[440px] text-[12px] leading-[1.5] text-[#746d69]">
              {theme.subtitle}
            </p>
          </div>

          {/* Khung ảnh minh họa co giãn vừa khung màn hình */}
          <div className="my-3 flex min-h-[150px] flex-1 items-center justify-center overflow-hidden rounded-[20px] bg-[#fff9ed] p-3 lg:max-h-[245px]">
            <img
              src={theme.illustration}
              alt={theme.illustrationAlt}
              className="h-full max-h-[215px] w-auto max-w-full object-contain"
            />
          </div>

          {/* Danh sách 3 lợi ích */}
          <ul className="shrink-0 space-y-1.5">
            {theme.benefits.map((item) => (
              <li
                key={item}
                className="flex items-center gap-2 text-[11.5px] font-medium text-[#332b2a]"
              >
                <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-[#245c4d]/35 text-[#245c4d]">
                  <svg
                    width="9"
                    height="9"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M20 6 9 17l-5-5" />
                  </svg>
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </section>

        {/* Cột phải: Nội dung Form Đăng nhập / Đăng ký */}
        <section className="mx-auto w-full max-w-[480px] lg:col-span-6">
          {children}
        </section>
      </main>

      {/* Authentication Footer */}
      <footer className="mx-auto flex w-full max-w-[1320px] shrink-0 flex-wrap items-center justify-between gap-2 px-5 py-2.5 text-[10.5px] text-[#746d69] sm:px-8 lg:px-10">
        <span>{theme.footerTagline}</span>
        <div className="flex flex-wrap items-center gap-2">
          <span>Điều khoản sử dụng</span>
          <span>·</span>
          <span>Chính sách bảo mật</span>
          <span>·</span>
          <span>Trợ giúp</span>
        </div>
      </footer>
    </div>
  )
}
