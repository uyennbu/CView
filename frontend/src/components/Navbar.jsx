import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, isAuthenticated, loading, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [isMenuOpen, setIsMenuOpen] = useState(false)

  // Ẩn Navbar chung khi đang ở trang Dashboard chuyên biệt của Nhà tuyển dụng hoặc các trang Đăng nhập/Đăng ký có header riêng
  const isAuthPage =
    location.pathname === '/login'
    || location.pathname === '/register'
    || location.pathname === '/recruiter/login'
    || location.pathname === '/recruiter/register'

  if (
    isAuthPage
    || location.pathname === '/recruiter/dashboard'
    || location.pathname.startsWith('/recruiter/dashboard/')
  ) {
    return null
  }

  const isRecruiter = user?.roles?.includes('RECRUITER')
  const accountPath = isRecruiter
    ? '/recruiter/dashboard'
    : '/candidate/account'

  const navItems = [
    { label: 'Trang chủ', path: '/' },
    { label: 'Phân tích CV', path: '/cv-analysis' },
    { label: 'Việc làm mới', path: '/jobs' },
    {
      label: 'Đăng tuyển',
      path: isRecruiter ? '/recruiter/dashboard' : '/recruiter/login',
    },
  ]

  const closeMenu = () => setIsMenuOpen(false)

  const handleLogout = () => {
    closeMenu()
    logout()
    navigate('/login')
  }

  const renderNavLinks = (mobile = false) =>
    navItems.map((item) => {
      const isActive = item.path === '/'
        ? location.pathname === '/'
        : location.pathname === item.path || location.pathname.startsWith(`${item.path}/`)

      return (
        <Link
          key={item.label}
          to={item.path}
          onClick={closeMenu}
          aria-current={isActive ? 'page' : undefined}
          className={`
            relative py-1.5 transition-colors
            ${mobile ? 'block w-full rounded-lg px-4 text-sm' : 'whitespace-nowrap text-[15px]'}
            ${
              isActive
                ? 'font-semibold text-[#332b2a]'
                : 'font-normal text-[#332b2a]/80 hover:text-[#332b2a]'
            }
          `}
        >
          {item.label}

          {isActive && (
            <span
              className={`
                absolute rounded-full bg-[#332b2a]
                ${
                  mobile
                    ? 'bottom-1 left-4 h-0.5 w-8'
                    : 'bottom-0 left-0 h-[2px] w-full'
                }
              `}
            />
          )}
        </Link>
      )
    })

  const renderAccountActions = (mobile = false) => {
    if (loading) {
      return null
    }

    if (isAuthenticated) {
      return (
        <div
          className={`
            flex
            ${
              mobile
                ? 'w-full flex-col items-stretch gap-3'
                : 'items-center gap-2.5'
            }
          `}
        >
          {/* Avatar + Tên hiển thị từ CSDL */}
          <Link
            to={accountPath}
            onClick={closeMenu}
            className="flex items-center gap-2.5 rounded-full border border-[#332b2a]/15 bg-white px-3.5 py-1.5 shadow-xs transition hover:bg-[#f5eee0]"
          >
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#332b2a] text-xs font-bold text-white uppercase">
              {(user?.full_name || user?.username || 'U')[0]}
            </div>
            <div className="min-w-0 text-left">
              <div className="truncate text-xs font-bold leading-tight text-[#332b2a]">
                {user?.full_name || user?.username}
              </div>
              <div className="text-[10px] font-medium text-[#777]">
                {user?.roles?.join(', ') || 'Ứng viên'}
              </div>
            </div>
          </Link>

          {/* Nút Đăng xuất */}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-full border border-red-200 bg-red-50 px-4 py-2 text-xs font-semibold text-red-600 transition-colors hover:bg-red-100"
          >
            Đăng xuất
          </button>
        </div>
      )
    }

    return (
      <div
        className={`
          flex
          ${
            mobile
              ? 'w-full flex-col items-stretch gap-2'
              : 'items-center gap-2.5'
          }
        `}
      >
        <Link
          to="/login"
          onClick={closeMenu}
          className={`inline-flex items-center justify-center rounded-full bg-[#332b2a] font-medium !text-white shadow-xs transition hover:bg-[#4a3f3d] ${
            mobile
              ? 'h-10 w-full px-4 text-xs'
              : 'h-[40px] min-w-[162px] px-5 text-[13.5px]'
          }`}
        >
          Đăng nhập/ Đăng ký
        </Link>
      </div>
    )
  }

  return (
    <header className="relative z-50 w-full bg-[#fff9ed]">
      <nav
        aria-label="Điều hướng chính"
        className="mx-auto flex max-w-[1380px] items-center justify-between px-6 py-3.5 md:px-10 lg:px-[72px]"
      >
        <div className="flex items-center gap-10 lg:gap-16">
          {/* Logo Wordmark */}
          <Link
            to="/"
            onClick={closeMenu}
            aria-label="CView - Trang chủ"
            className="shrink-0 text-[24.5px] font-bold leading-none tracking-tight text-[#332b2a]"
          >
            CView.
          </Link>

          {/* Navigation Items */}
          <div className="hidden md:flex items-center gap-7 lg:gap-11">
            {renderNavLinks(false)}
          </div>
        </div>

        {/* Account Actions */}
        <div className="hidden md:flex items-center gap-2.5">
          {renderAccountActions(false)}
        </div>

        {/* Nút Menu Hamburger (< md) */}
        <button
          type="button"
          onClick={() => setIsMenuOpen((prev) => !prev)}
          aria-label={isMenuOpen ? 'Đóng menu' : 'Mở menu'}
          aria-expanded={isMenuOpen}
          aria-controls="mobile-navigation"
          className="
            flex h-10 w-10 shrink-0 items-center justify-center
            rounded-xl border border-[#332b2a]/20
            bg-white text-[#332b2a] shadow-xs
            transition-colors hover:bg-[#f5eee0]
            focus-visible:outline-none focus-visible:ring-2
            focus-visible:ring-[#332b2a] focus-visible:ring-offset-2
            md:hidden
          "
        >
          {isMenuOpen ? (
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          ) : (
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M4 6h16" />
              <path d="M4 12h16" />
              <path d="M4 18h16" />
            </svg>
          )}
        </button>
      </nav>

      {/* Menu xổ xuống khi màn hình nhỏ (< md) */}
      <div
        id="mobile-navigation"
        className={`
          absolute left-0 right-0 top-full
          border-t border-[#332b2a]/10
          bg-[#fff9ed] shadow-lg
          transition-all duration-200 md:hidden
          ${
            isMenuOpen
              ? 'visible translate-y-0 opacity-100'
              : 'invisible -translate-y-2 opacity-0 pointer-events-none'
          }
        `}
      >
        <div className="mx-auto flex w-full max-w-[1380px] flex-col gap-2 px-6 pb-5 pt-3">
          <div className="flex flex-col gap-1">
            {renderNavLinks(true)}
          </div>

          <div className="my-2 border-t border-[#332b2a]/10" />

          {renderAccountActions(true)}
        </div>
      </div>
    </header>
  )
}
