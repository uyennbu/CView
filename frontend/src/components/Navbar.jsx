import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import logoCView from '../assets/logo-cview.png'
import NotificationBell from './NotificationBell'

const navItems = [
  { label: 'Trang chủ', path: '/' },
  { label: 'Phân tích CV', path: '/cv-analysis' },
  { label: 'Tìm việc', path: '/jobs' },
]

const recruiterNavItems = [
  { label: 'Trang chủ', path: '/' },
  { label: 'Tổng quan', path: '/recruiter/dashboard' },
  { label: 'Đăng tuyển', path: '/recruiter/post-job' },
  { label: 'Tài khoản', path: '/recruiter/account' },
]

export default function Navbar() {
  const { user, isAuthenticated, loading, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const [isMenuOpen, setIsMenuOpen] = useState(false)

  // Ẩn Navbar chung khi đang ở trang Dashboard chuyên biệt của Nhà tuyển dụng
  if (
    location.pathname === '/recruiter/dashboard' ||
    location.pathname.startsWith('/recruiter/dashboard/')
  ) {
    return null
  }

  const isRecruiter = user?.roles?.includes('RECRUITER')
  const isAdmin = user?.roles?.includes('ADMIN')

  const accountPath = isAdmin
    ? '/admin/dashboard'
    : isRecruiter
      ? '/recruiter/account'
      : '/candidate/account'

  const visibleNavItems =
    isAuthenticated && isRecruiter ? recruiterNavItems : navItems

  const closeMenu = () => setIsMenuOpen(false)

  const handleLogout = () => {
    const loginPath = isRecruiter ? '/recruiter/login' : '/login'
    closeMenu()
    logout()
    navigate(loginPath)
  }

  const renderNavLinks = (mobile = false) =>
    visibleNavItems.map((item) => {
      const targetPathname = item.path.split('?')[0]

      const isActive =
        targetPathname === '/'
          ? location.pathname === '/'
          : location.pathname === targetPathname ||
            location.pathname.startsWith(`${targetPathname}/`)

      return (
        <Link
          key={item.label}
          to={item.path}
          onClick={closeMenu}
          aria-current={isActive ? 'page' : undefined}
          className={`
            relative py-1.5 font-semibold transition-colors
            ${
              mobile
                ? 'block w-full rounded-lg px-4 text-sm'
                : 'whitespace-nowrap text-[15px] lg:text-[16px]'
            }
            ${
              isActive
                ? 'text-[#1E5631]'
                : 'text-[#1A241E] hover:text-[#4CAF50]'
            }
          `}
        >
          {item.label}

          {isActive && (
            <span
              className={`
                absolute rounded-full bg-[#4CAF50]
                ${
                  mobile
                    ? 'bottom-1 left-4 h-0.5 w-8'
                    : 'bottom-0 left-0 h-[3px] w-full'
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
            className="flex items-center gap-2 rounded-full border border-[#4CAF50]/30 bg-[#E6FADD] px-3.5 py-1.5 shadow-sm transition hover:bg-[#d8f5cb]"
          >
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#1E5631] text-xs font-bold uppercase text-white">
              {(user?.full_name || user?.username || 'U')[0]}
            </div>

            <div className="min-w-0 text-left">
              <div className="truncate text-xs font-bold leading-tight text-[#1E5631]">
                {user?.full_name || user?.username}
              </div>

              <div className="text-[10px] font-medium text-gray-500">
                {user?.roles?.join(', ') || 'Ứng viên'}
              </div>
            </div>
          </Link>

          {/* Nút đăng xuất */}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-1.5 text-xs font-semibold text-red-600 transition-colors hover:bg-red-100"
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
          className={`rounded-xl border border-[#1E5631] font-semibold text-[#1A241E] transition-colors hover:bg-[#E6FADD] ${
            mobile
              ? 'px-4 py-2.5 text-center text-sm'
              : 'px-4 py-2 text-[14px]'
          }`}
        >
          Đăng nhập
        </Link>

        <Link
          to="/register"
          onClick={closeMenu}
          className={`rounded-xl bg-[#FF4B5C] font-semibold text-white transition-colors hover:bg-[#ed3d50] ${
            mobile
              ? 'px-4 py-2.5 text-center text-sm'
              : 'px-4 py-2 text-[14px]'
          }`}
        >
          Đăng ký
        </Link>

        <Link
          to="/recruiter/login"
          onClick={closeMenu}
          className={`rounded-xl bg-[#1A241E] font-semibold !text-white transition-colors hover:bg-[#1E5631] ${
            mobile
              ? 'px-4 py-2.5 text-center text-sm'
              : 'px-4 py-2 text-[14px]'
          }`}
        >
          Tuyển dụng
        </Link>
      </div>
    )
  }

  return (
    <header className="relative z-50 w-full bg-transparent">
      <nav
        aria-label="Điều hướng chính"
        className="mx-auto flex max-w-[1200px] items-center justify-between px-6 py-3 md:px-10 lg:px-12"
      >
        {/* Logo */}
        <Link
          to="/"
          onClick={closeMenu}
          aria-label="CView - Trang chủ"
          className="shrink-0"
        >
          <img
            src={logoCView}
            alt="CView"
            className="h-auto w-[115px] object-contain"
          />
        </Link>

        {/* Navigation Items */}
        <div className="hidden items-center gap-8 md:flex lg:gap-10">
          {renderNavLinks(false)}
        </div>

        {/* Account Actions */}
        <div className="hidden items-center gap-2.5 md:flex">
          {isAuthenticated && <NotificationBell />}
          {renderAccountActions(false)}
        </div>

        {/* Nút Menu Hamburger */}
        <button
          type="button"
          onClick={() => setIsMenuOpen((prev) => !prev)}
          aria-label={isMenuOpen ? 'Đóng menu' : 'Mở menu'}
          aria-expanded={isMenuOpen}
          aria-controls="mobile-navigation"
          className="
            flex h-10 w-10 shrink-0 items-center justify-center
            rounded-xl border border-[#1E5631]/20
            bg-white text-[#1E5631] shadow-sm
            transition-colors hover:bg-[#E6FADD]
            focus-visible:outline-none focus-visible:ring-2
            focus-visible:ring-[#4CAF50] focus-visible:ring-offset-2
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

      {/* Menu mobile */}
      <div
        id="mobile-navigation"
        className={`
          absolute left-0 right-0 top-full
          border-t border-[#1E5631]/10
          bg-[#FEFFFA] shadow-lg
          transition-all duration-200 md:hidden
          ${
            isMenuOpen
              ? 'visible translate-y-0 opacity-100'
              : 'invisible pointer-events-none -translate-y-2 opacity-0'
          }
        `}
      >
        <div className="mx-auto flex w-full max-w-[1366px] flex-col gap-2 px-6 pb-5 pt-3">
          <div className="flex flex-col gap-1">
            {renderNavLinks(true)}
          </div>

          <div className="my-2 border-t border-[#1E5631]/10" />

          {isAuthenticated && (
            <div className="flex items-center gap-3 px-4 py-2">
              <NotificationBell />
              <span className="text-xs font-semibold text-gray-500">
                Thông báo
              </span>
            </div>
          )}

          {renderAccountActions(true)}
        </div>
      </div>
    </header>
  )
}