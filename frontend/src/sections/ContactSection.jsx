import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const socialLinks = [
  { label: 'LinkedIn', href: '#linkedin', widthClass: 'min-w-[136.2px]' },
  { label: 'Facebook', href: '#facebook', widthClass: 'min-w-[152.7px]' },
  { label: 'Instagram', href: '#instagram', widthClass: 'min-w-[158.9px]' },
]

function ContactSection() {
  const { user } = useAuth()
  const isRecruiter = user?.roles?.includes('RECRUITER')
  const recruiterPostPath = isRecruiter ? '/recruiter/dashboard' : '/recruiter/login'

  return (
    <footer
      id="lien-he"
      className="relative isolate w-full overflow-hidden bg-[#59637c] text-[#e0e5ef]"
    >
      <div className="mx-auto max-w-[1380px] px-6 pb-10 pt-16 md:px-10 lg:px-[72px] lg:pt-[66px]">
        {/* Top 4-Column Grid */}
        <div className="grid grid-cols-1 gap-10 md:grid-cols-2 lg:grid-cols-[1.85fr_0.85fr_0.85fr_0.85fr] lg:gap-8">
          {/* Column 1: Brand & Contact Info (1848:592) */}
          <div className="max-w-[493px]">
            <Link
              to="/"
              className="inline-block text-[37.16px] font-bold leading-[1.3] text-white"
            >
              CView.
            </Link>

            <p className="mt-3 text-[15.5px] font-normal leading-[1.65] text-[#e0e5ef] sm:text-[16.31px]">
              Kết nối tiềm năng của bạn với các cơ hội.
              <br />
              Tìm kiếm vị trí công việc tiếp theo, bắt đầu từ bản CV của bạn.
            </p>

            <h3 className="mt-8 font-serif text-[22.71px] font-bold leading-snug text-white">
              Liên hệ với chúng tôi
            </h3>

            <div className="mt-4 space-y-3 text-[15.69px] font-normal leading-relaxed text-[#e0e5ef]">
              <p>
                <span className="inline-block w-14">Email</span>
                <a
                  href="mailto:hello@CView.example"
                  className="transition hover:text-white"
                >
                  hello@CView.example
                </a>
              </p>
              <p>
                <span className="inline-block w-14">Đ.T</span>
                <a
                  href="tel:+12025550148"
                  className="transition hover:text-white"
                >
                  +1 (202) 555-0148
                </a>
              </p>
              <div className="flex items-start">
                <span className="inline-block w-14 shrink-0">Đ.C</span>
                <span>
                  123 Nguyễn Trãi, Thanh Xuân
                  <br />
                  Hà Nội, Việt Nam
                </span>
              </div>
            </div>
          </div>

          {/* Column 2: Ứng viên (1848:599) */}
          <div className="lg:pt-3">
            <h3 className="font-serif text-[21.67px] font-bold leading-snug text-white">
              Ứng viên
            </h3>
            <ul className="mt-7 space-y-4 text-[15.69px] font-normal text-[#e0e5ef]">
              <li>
                <Link to="/jobs" className="transition hover:text-white">
                  Tìm việc
                </Link>
              </li>
              <li>
                <Link to="/cv-analysis" className="transition hover:text-white">
                  Phân tích CV
                </Link>
              </li>
              <li>
                <Link to="/jobs" className="transition hover:text-white">
                  Công việc đã lưu
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 3: Nhà tuyển dụng (1848:604) */}
          <div className="lg:pt-3">
            <h3 className="font-serif text-[21.67px] font-bold leading-snug text-white">
              Nhà tuyển dụng
            </h3>
            <ul className="mt-7 space-y-4 text-[15.69px] font-normal text-[#e0e5ef]">
              <li>
                <Link to={recruiterPostPath} className="transition hover:text-white">
                  Đăng tuyển
                </Link>
              </li>
              <li>
                <Link to={recruiterPostPath} className="transition hover:text-white">
                  Tìm ứng viên
                </Link>
              </li>
              <li>
                <Link to="/recruiter/dashboard" className="transition hover:text-white">
                  Dashboard
                </Link>
              </li>
            </ul>
          </div>

          {/* Column 4: Giúp đỡ (1848:609) */}
          <div className="lg:pt-3">
            <h3 className="font-serif text-[21.67px] font-bold leading-snug text-white">
              Giúp đỡ
            </h3>
            <ul className="mt-7 space-y-4 text-[15.69px] font-normal text-[#e0e5ef]">
              <li>
                <a href="#home" className="transition hover:text-white">
                  Về chúng tôi
                </a>
              </li>
              <li>
                <a href="#lien-he" className="transition hover:text-white">
                  Liên hệ
                </a>
              </li>
              <li>
                <a href="#phan-tich-cv" className="transition hover:text-white">
                  Trung tâm trợ giúp
                </a>
              </li>
              <li>
                <a href="#danh-gia" className="transition hover:text-white">
                  FAQs
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* Follow CView Row (1848:615 - 1848:621) */}
        <div className="mt-10 grid grid-cols-1 lg:grid-cols-[1.85fr_2.55fr] lg:gap-8">
          <div className="hidden lg:block" />
          <div>
            <p className="text-[16.51px] font-semibold text-white">
              Follow CView
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-4">
              {socialLinks.map((social) => (
                <a
                  key={social.label}
                  href={social.href}
                  className={`inline-flex h-[45.4px] items-center justify-center rounded-[22.707px] border-[1.239px] border-[#919bb0] px-6 text-[14.86px] font-medium text-white transition hover:border-white hover:bg-white/10 ${social.widthClass}`}
                >
                  {social.label}
                </a>
              ))}
            </div>
          </div>
        </div>

        {/* Footer Divider (1848:622) */}
        <div className="mt-10 h-[1.239px] w-full bg-[#8690a6]" />

        {/* Copyright & Legal Links (1848:623 - 1848:624) */}
        <div className="mt-7 flex flex-col items-center justify-between gap-4 text-[14.04px] text-[#e0e5ef] sm:flex-row">
          <p>© 2026 CView. All rights reserved.</p>
          <div className="flex flex-wrap items-center justify-center gap-4">
            <a href="#privacy" className="transition hover:text-white">
              Quyền riêng tư
            </a>
            <span aria-hidden="true">•</span>
            <a href="#terms" className="transition hover:text-white">
              Điều khoản sử dụng
            </a>
            <span aria-hidden="true">•</span>
            <a href="#cookies" className="transition hover:text-white">
              Cookies
            </a>
          </div>
        </div>
      </div>
    </footer>
  )
}

export default ContactSection
