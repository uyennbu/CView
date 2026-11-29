import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

export default function RoleSelectModal({
  isOpen,
  onClose,
  onSelectLogin,
}) {
  const navigate = useNavigate()

  useEffect(() => {
    if (!isOpen) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  if (!isOpen) return null

  const handleChooseCandidate = () => {
    onClose()
    navigate('/register')
  }

  const handleChooseRecruiter = () => {
    onClose()
    navigate('/recruiter/register')
  }

  const handleLoginClick = () => {
    if (onSelectLogin) {
      onSelectLogin()
    } else {
      onClose()
      navigate('/login')
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="role-select-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#332b2a]/40 p-4 backdrop-blur-[2px]"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-[740px] rounded-[28px] bg-[#fff9ed] px-6 py-7 shadow-[0_20px_30px_rgba(26,20,20,0.16)] sm:px-9 sm:py-8"
        onClick={(event) => event.stopPropagation()}
      >
        {/* Nút đóng (×) */}
        <button
          type="button"
          onClick={onClose}
          aria-label="Đóng hộp thoại chọn loại tài khoản"
          className="absolute right-6 top-6 flex h-[42px] w-[42px] items-center justify-center rounded-full bg-white text-[22px] font-medium leading-none text-[#332b2a] shadow-xs transition hover:bg-[#f5eee0]"
        >
          ×
        </button>

        {/* Tiêu đề */}
        <h2
          id="role-select-modal-title"
          className="pr-12 text-[24px] font-semibold leading-[1.15] tracking-[-0.025em] text-[#332b2a] sm:text-[26px]"
        >
          Bạn là ?
        </h2>

        {/* 2 Thẻ chọn vai trò: Ứng viên / Nhà tuyển dụng */}
        <div className="mt-7 grid grid-cols-1 gap-5 sm:grid-cols-2 sm:gap-6">
          {/* Card Ứng viên */}
          <div className="flex min-h-[228px] flex-col justify-between rounded-[20px] bg-[#d5eee5] p-6 transition hover:shadow-md">
            <div>
              <h3 className="text-[20px] font-semibold leading-[1.2] tracking-[-0.02em] text-[#332b2a] sm:text-[22px]">
                Ứng viên
              </h3>
              <p className="mt-2.5 text-[13px] leading-[1.55] text-[#332b2a]/90 sm:text-[13.5px]">
                Tìm công việc phù hợp, tạo hồ sơ và kết nối với nhà tuyển dụng.
              </p>
            </div>

            <button
              type="button"
              onClick={handleChooseCandidate}
              className="mt-6 flex h-[46px] w-full items-center justify-center gap-2 rounded-[25px] bg-[#332b2a] px-5 text-[13.5px] font-semibold text-white transition hover:bg-[#4a3f3d]"
            >
              <span>Đăng ký ứng viên</span>
              <span aria-hidden="true">→</span>
            </button>
          </div>

          {/* Card Nhà tuyển dụng */}
          <div className="flex min-h-[228px] flex-col justify-between rounded-[20px] bg-[#edeaff] p-6 transition hover:shadow-md">
            <div>
              <h3 className="text-[20px] font-semibold leading-[1.2] tracking-[-0.02em] text-[#332b2a] sm:text-[22px]">
                Nhà tuyển dụng
              </h3>
              <p className="mt-2.5 text-[13px] leading-[1.55] text-[#332b2a]/90 sm:text-[13.5px]">
                Đăng tin tuyển dụng, tìm ứng viên và xây dựng đội ngũ của bạn.
              </p>
            </div>

            <button
              type="button"
              onClick={handleChooseRecruiter}
              className="mt-6 flex h-[46px] w-full items-center justify-center gap-2 rounded-[25px] bg-[#332b2a] px-5 text-[13.5px] font-semibold text-white transition hover:bg-[#4a3f3d]"
            >
              <span>Đăng ký nhà tuyển dụng</span>
              <span aria-hidden="true">→</span>
            </button>
          </div>
        </div>

        {/* Chân hộp thoại */}
        <div className="mt-6 flex flex-wrap items-center justify-center gap-1.5 text-[13px] text-[#746d69]">
          <span>Đã có tài khoản?</span>
          <button
            type="button"
            onClick={handleLoginClick}
            className="font-semibold text-[#332b2a] underline underline-offset-2 transition hover:text-[#245c4d]"
          >
            Đăng nhập
          </button>
        </div>
      </div>
    </div>
  )
}
