import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import figmaSprite from '../assets/homepage/figma-sprite.png'
import networkPerson from '../assets/homepage/network-person.svg'
import networkSparkles from '../assets/homepage/network-sparkles.svg'
import ScrollReveal from '../components/ScrollReveal'

const featuredJobs = [
  {
    id: 'fiverr-marketing-manager',
    company: 'Fiverr',
    title: 'Marketing Manager',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#f1edfc]',
    logoCrop: 'h-[12800%] left-[-309.68%] top-[-2634.38%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'fiverr-python-developer',
    company: 'Fiverr',
    title: 'Python developer',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#e8fbf7]',
    logoCrop: 'h-[12800%] left-[-1074.19%] top-[-2634.38%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: true,
  },
  {
    id: 'webflow-web-designer',
    company: 'Webflow',
    title: 'Web Designer',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#fef0e5]',
    logoCrop: 'h-[12800%] left-[-1838.71%] top-[-2625%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'upwork-ux-researcher',
    company: 'Upwork',
    title: 'UX Researcher',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#fdf0f9]',
    logoCrop: 'h-[12800%] left-[-2603.23%] top-[-2634.38%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'google-content-creator',
    company: 'Google',
    title: 'Content Creator',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#ddf5ff]',
    logoCrop: 'h-[12800%] left-[-309.68%] top-[-3640.63%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'skype-reactjs-developer',
    company: 'Skype',
    title: 'React.js developer',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#fdf0f9]',
    logoCrop: 'h-[12800%] left-[-1074.19%] top-[-3640.63%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'apple-web-designer',
    company: 'Apple',
    title: 'Web Designer',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#eceff4]',
    logoCrop: 'h-[12800%] left-[-1838.71%] top-[-3640.63%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
  {
    id: 'slack-researcher-assistant',
    company: 'Slack',
    title: 'Researcher Assistant',
    description: 'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut la..',
    panelBg: 'bg-[#fff1d0]',
    logoCrop: 'h-[12800%] left-[-2603.23%] top-[-3640.63%] w-[3496.77%]',
    salary: '$320 / Hr',
    location: 'Oslo, Norway',
    tags: ['On Site', 'Part Time', 'Middle Level', 'Project work'],
    outlinedApply: false,
  },
]

export function FeaturedJobsSection() {
  const navigate = useNavigate()

  const handleApplyJob = (jobTitle) => {
    navigate(`/jobs?keyword=${encodeURIComponent(jobTitle)}`)
  }

  return (
    <section
      id="viec-lam-moi"
      className="relative isolate w-full overflow-hidden bg-[#edeaff] pb-20 pt-16 sm:pb-24 sm:pt-20"
    >
      <div className="relative z-10 mx-auto max-w-[1380px] px-6 md:px-10 lg:px-[72px]">
        {/* Section Heading */}
        <ScrollReveal direction="up" className="relative mx-auto max-w-[920px] text-center">
          <h2 className="font-serif text-[clamp(2rem,3.4vw,2.81rem)] font-bold leading-[1.18] text-[#332b2a]">
            Khám phá những công việc mới nhất
          </h2>
          <p className="mt-3.5 text-[15px] font-normal leading-relaxed text-[#777] sm:text-[16.35px]">
            Khám phá những công việc mới nhất từ các doanh nghiệp hàng đầu, tìm công việc phù hợp với bạn
          </p>

          {/* Yellow Sparkle (1848:245) */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-4 top-2 hidden h-[57.2px] w-[53.1px] overflow-hidden lg: -right-24 lg:block"
          >
            <img
              src={figmaSprite}
              alt=""
              className="absolute left-[-2348.72%] top-[-1688.1%] h-[9752.38%] w-[2779.49%] max-w-none"
            />
          </div>
        </ScrollReveal>

        {/* 4x2 Featured Job Cards Grid */}
        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {featuredJobs.map((job, idx) => (
            <ScrollReveal key={job.id} direction="up" delay={(idx % 4) * 80}>
              <article
                onClick={() => handleApplyJob(job.title)}
                className="group flex h-full cursor-pointer flex-col justify-between rounded-[24.52px] bg-white p-2 shadow-[0_4.087px_10.898px_rgba(64,46,102,0.04)] transition duration-200 hover:-translate-y-1 hover:shadow-md"
              >
                {/* Pastel Job Details Box */}
                <div className={`flex flex-1 flex-col justify-between rounded-[19.071px] px-4.5 pb-5 pt-6 ${job.panelBg}`}>
                  <div>
                    {/* Company Logo */}
                    <div className="relative h-[43.6px] w-[42.2px] overflow-hidden">
                      <img
                        src={figmaSprite}
                        alt={job.company}
                        className={`pointer-events-none absolute max-w-none ${job.logoCrop}`}
                      />
                    </div>

                    <p className="mt-3.5 text-[14.17px] font-normal text-[#332b2a]">
                      {job.company}
                    </p>

                    <h3 className="mt-1 text-[21px] font-medium leading-[1.3] text-[#332b2a] sm:text-[22.34px]">
                      {job.title}
                    </h3>

                    <p className="mt-3 line-clamp-2 text-[13.89px] font-normal leading-[1.55] text-[#777]">
                      {job.description}
                    </p>
                  </div>

                  {/* Tags */}
                  <div className="mt-5 flex flex-wrap gap-2">
                    {job.tags.map((tag) => (
                      <span
                        key={tag}
                        className="inline-flex h-[23.16px] items-center justify-center rounded-[12.26px] border border-[#d1d1d6] px-3 text-[10.08px] font-normal text-[#636363]"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Card Footer: Salary & Apply Now */}
                <div className="flex items-center justify-between px-3 pb-3 pt-4">
                  <div>
                    <p className="text-[14.17px] font-medium leading-snug text-[#332b2a]">
                      {job.salary}
                    </p>
                    <p className="mt-0.5 text-[10.22px] font-normal text-[#777]">
                      {job.location}
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={(event) => {
                      event.stopPropagation()
                      handleApplyJob(job.title)
                    }}
                    className={`inline-flex h-[35.4px] min-w-[90px] items-center justify-center rounded-[17.709px] px-4 text-[11.58px] font-medium text-[#332b2a] transition group-hover:bg-[#332b2a] group-hover:text-white ${
                      job.outlinedApply
                        ? 'border border-[#ccc]'
                        : 'border border-transparent hover:border-[#332b2a]'
                    }`}
                  >
                    Apply Now
                  </button>
                </div>
              </article>
            </ScrollReveal>
          ))}
        </div>

        {/* Bottom CTA Button */}
        <div className="mt-14 flex justify-center">
          <Link
            to="/jobs"
            className="inline-flex h-[54.488px] w-[167.552px] items-center justify-center rounded-[27.244px] bg-[#332b2a] text-[13.35px] font-medium !text-white shadow-xs transition hover:-translate-y-0.5 hover:bg-[#4a3f3d]"
          >
            Khám phá ngay
          </Link>
        </div>
      </div>
    </section>
  )
}

export function JobNetworkSection() {
  const { user } = useAuth()
  const isRecruiter = user?.roles?.includes('RECRUITER')
  const postJobPath = isRecruiter ? '/recruiter/dashboard' : '/recruiter/login'

  return (
    <section
      id="mang-luoi-doanh-nghiep"
      className="relative isolate w-full overflow-hidden bg-[#fff9ed] pb-24 pt-16 sm:pb-28 sm:pt-24"
    >
      {/* City Skyline Silhouette at Bottom (1848:441) */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 bottom-0 h-[95.355px] w-full overflow-hidden"
      >
        <img
          src={figmaSprite}
          alt=""
          className="absolute left-0 top-[-3534.29%] h-[5851.43%] w-full max-w-none"
        />
      </div>

      <div className="relative z-10 mx-auto grid max-w-[1380px] grid-cols-1 items-center gap-12 px-6 md:px-10 lg:grid-cols-[1.1fr_0.9fr] lg:px-[112px]">
        {/* Left Column: Text & CTAs */}
        <ScrollReveal direction="left" className="flex flex-col items-start">
          <h2 className="font-serif text-[clamp(2rem,3.3vw,2.72rem)] font-bold leading-[1.09] text-[#332b2a]">
            Mạng lưới các doanh nghiệp hợp tác
            <br />
            đa dạng ngành nghề và lĩnh vực
          </h2>

          <div className="mt-7 max-w-[660px] space-y-5 text-[15.26px] font-normal leading-[1.56] text-[#777]">
            <p>
              Chúng tôi có hơn 5000 doanh nghiệp hợp tác, đến từ hơn 50 lĩnh vực IT, Finance, Marketing,, Sale, .... cùng hơn 10000 công việc đang mở.
            </p>
            <p>
              Hãy cùng nhau kết nối và viết lên câu chuyện của bạn!
            </p>
          </div>

          {/* Checkmark bullet */}
          <div className="mt-8 flex items-center gap-4">
            <div className="relative h-[20.433px] w-[20.433px] shrink-0 overflow-hidden">
              <img
                src={figmaSprite}
                alt=""
                aria-hidden="true"
                className="pointer-events-none absolute left-[-693.33%] top-[-15373.33%] h-[27306.67%] w-[7226.67%] max-w-none"
              />
            </div>
            <p className="text-[15.26px] font-normal text-[#666]">
              Luôn cập nhật thông tin mới nhất từ các doanh nghiệp!
            </p>
          </div>

          {/* Action Buttons */}
          <div className="mt-10 flex flex-wrap items-center gap-5">
            <Link
              to={postJobPath}
              className="inline-flex h-[54.488px] w-[167.552px] items-center justify-center rounded-[27.244px] bg-[#332b2a] text-[13.62px] font-medium !text-white transition hover:-translate-y-0.5 hover:bg-[#4a3f3d]"
            >
              Đăng tuyển
            </Link>

            <Link
              to="/jobs"
              className="inline-flex h-[54.488px] w-[167.552px] items-center justify-center rounded-[27.244px] border-[1.239px] border-[#332b2a] bg-[#fff9ed] text-[13.62px] font-medium text-[#332b2a] transition hover:-translate-y-0.5 hover:bg-[#f4ead7]"
            >
              Tìm việc
            </Link>
          </div>
        </ScrollReveal>

        {/* Right Column: Seated Person with Laptop + Sparkles */}
        <ScrollReveal
          direction="right"
          delay={150}
          className="relative mx-auto flex w-full max-w-[460px] items-center justify-center"
        >
          <img
            src={networkSparkles}
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute -top-6 right-4 w-[165px] select-none object-contain sm:w-[195px]"
          />
          <img
            src={networkPerson}
            alt="Kết nối doanh nghiệp và ứng viên trên CView"
            className="relative z-10 w-full max-w-[380px] select-none object-contain sm:max-w-[420px]"
          />
        </ScrollReveal>
      </div>
    </section>
  )
}

export default FeaturedJobsSection
