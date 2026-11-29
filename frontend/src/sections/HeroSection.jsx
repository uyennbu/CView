import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import heroPerson from '../assets/homepage/hero-person.svg'
import heroStarburst from '../assets/homepage/hero-starburst.svg'
import figmaSprite from '../assets/homepage/figma-sprite.png'
import ScrollReveal from '../components/ScrollReveal'

const skillRows = [
  ['nft art', 'ui designer', 'ux designer', 'Graphics Designer'],
  ['Product designer', 'Marketing', 'Font-end', '3d Illustrator'],
]

const candidateStories = [
  {
    id: 'nam-anh',
    name: 'Nguyễn Nam Anh',
    quote:
      'Một nền tảng giúp bạn cải thiện hồ sơ của mình. Tại đây, bạn sẽ tìm thấy mọi thứ cần thiết để xây dựng sự nghiệp thành công. Trang web tìm việc làm tốt nhất.',
    cardClass: 'bg-[#f0ebfa]/60',
    quoteColor: 'text-[#d2c8df]',
    avatarCrop: 'h-[14124.14%] left-[-2841.38%] top-[-420.69%] w-[3737.93%]',
  },
  {
    id: 'phuong-thao',
    name: 'Vũ Phương Thảo',
    quote:
      'Từ những nhận xét từ CV, tôi đã cải thiện rất nhiều. Nhờ CView tôi đã tìm được công việc ứng ý. Thật tuyệt vời',
    cardClass: 'bg-[#d8fff3]',
    quoteColor: 'text-[#7bd9c1]',
    avatarCrop: 'h-[14124.14%] left-[-2841.38%] top-[-865.52%] w-[3737.93%]',
  },
  {
    id: 'thi-ha',
    name: 'Nguyễn Thị Hà',
    quote:
      'Một nền tảng kết nối tuyệt vời giữa nhà tuyển dụng và ứng viên. Tôi đã tìm được những nhân sự tuyệt vời một cách nhanh chóng!',
    cardClass: 'bg-[#fcebd8]/55',
    quoteColor: 'text-[#d2c8df]',
    avatarCrop: 'h-[14124.14%] left-[-2841.38%] top-[-1317.24%] w-[3737.93%]',
  },
]

const partnerLogos = [
  {
    name: 'Airtable',
    boxClass: 'h-[54.488px] w-[152.567px]',
    imgClass: 'h-[10240%] left-[-78.57%] top-[-1452.5%] w-[967.86%]',
  },
  {
    name: 'Sketch',
    boxClass: 'h-[54.488px] w-[149.843px]',
    imgClass: 'h-[10240%] left-[-229.09%] top-[-1452.5%] w-[985.45%]',
  },
  {
    name: 'dribbble',
    boxClass: 'h-[59.937px] w-[143.032px]',
    imgClass: 'h-[9309.09%] left-[-392.38%] top-[-1315.91%] w-[1032.38%]',
  },
  {
    name: 'Slack',
    boxClass: 'h-[57.213px] w-[136.221px]',
    imgClass: 'h-[9752.38%] left-[-565%] top-[-1380.95%] w-[1084%]',
  },
  {
    name: 'LiveChat',
    boxClass: 'h-[54.488px] w-[151.205px]',
    imgClass: 'h-[10240%] left-[-650.45%] top-[-1452.5%] w-[976.58%]',
  },
  {
    name: 'GitLab',
    boxClass: 'h-[54.488px] w-[152.567px]',
    imgClass: 'h-[10240%] left-[-793.75%] top-[-1452.5%] w-[967.86%]',
  },
]

function HeroSection() {
  const [keyword, setKeyword] = useState('')
  const navigate = useNavigate()

  const handleSearchSubmit = (event) => {
    event.preventDefault()
    const trimmed = keyword.trim()
    if (trimmed) {
      navigate(`/jobs?keyword=${encodeURIComponent(trimmed)}`)
    } else {
      navigate('/jobs')
    }
  }

  const handleSkillClick = (skill) => {
    navigate(`/jobs?keyword=${encodeURIComponent(skill)}`)
  }

  return (
    <section id="home" className="relative isolate w-full overflow-hidden bg-[#fff9ed]">
      {/* Main Hero Area */}
      <div className="mx-auto max-w-[1380px] px-6 pb-8 pt-2 md:px-10 lg:px-[72px] lg:pb-0 lg:pt-3">
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-[1.08fr_0.72fr_0.46fr] lg:items-start lg:gap-3">
          {/* Left Column: Heading, Search & Skills */}
          <ScrollReveal direction="left" className="relative z-10 pt-2 lg:pt-5">
            {/* Decorative Starburst */}
            <img
              src={heroStarburst}
              alt=""
              aria-hidden="true"
              className="pointer-events-none absolute -top-5 left-[150px] h-[64px] w-[64px] select-none object-contain sm:left-[185px] sm:h-[76px] sm:w-[76px]"
            />

            <h1 className="relative font-serif text-[clamp(2rem,3.4vw,3.1rem)] font-bold leading-[1.03] tracking-tight text-[#332b2a]">
              Tìm việc làm nhanh,
              <br />
              Việc làm phù hợp
            </h1>

            <p className="mt-4 max-w-[490px] text-[13.5px] font-normal leading-[1.6] text-[#777] sm:text-[14px]">
              Chúng tôi giúp bạn tìm ra công việc phù hợp một cách nhanh chóng
              <br className="hidden sm:inline" />
              mà không cần phải đọc hàng trăm JD tuyển dụng!
            </p>

            {/* Search Jobs Input Bar */}
            <form
              onSubmit={handleSearchSubmit}
              className="mt-6 flex h-[46px] w-full max-w-[420px] items-stretch overflow-hidden rounded-full border border-[#b3b3b3] bg-white pl-5 shadow-2xs transition focus-within:border-[#332b2a]"
            >
              <input
                type="text"
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
                placeholder="Nhập tên công việc"
                aria-label="Nhập tên công việc"
                className="min-w-0 flex-1 bg-transparent pr-3 text-[13px] text-[#332b2a] placeholder-[#999] outline-none"
              />
              <button
                type="submit"
                className="-my-px -mr-px flex shrink-0 items-center justify-center rounded-full bg-[#332b2a] px-6 text-[13.5px] font-medium text-white transition hover:bg-[#4a3f3d] sm:w-[146px]"
              >
                Tìm việc
              </button>
            </form>

            {/* Skill Filter Pills */}
            <div className="mt-7 flex flex-col gap-2.5">
              {skillRows.map((row, rowIdx) => (
                <div key={rowIdx} className="flex flex-wrap items-center gap-2 lg:flex-nowrap">
                  {row.map((skill) => (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => handleSkillClick(skill)}
                      className="h-[29px] shrink-0 whitespace-nowrap rounded-full border border-[#aaa49c] bg-[#fff9ed] px-3.5 text-[11px] font-normal text-[#777] transition hover:border-[#332b2a] hover:bg-[#f5ebd6] hover:text-[#332b2a]"
                    >
                      {skill}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </ScrollReveal>

          {/* Center Column: Standing Job Seeker Illustration (Căn giữa & đế giày tràn nhẹ xuống mép dưới) */}
          <ScrollReveal
            direction="up"
            delay={120}
            className="relative z-20 mx-auto flex w-full items-end justify-center lg:-mb-4 lg:-ml-4 lg:mt-0"
          >
            <img
              src={heroPerson}
              alt="Ứng viên tìm việc trên CView"
              className="h-auto w-[260px] select-none object-contain sm:w-[300px] lg:w-[335px] xl:w-[355px]"
            />
          </ScrollReveal>

          {/* Right Column: Candidate Success Stories Stack (Nhỏ lại, kéo dịch lên, chữ nhỏ hơn) */}
          <ScrollReveal
            direction="right"
            delay={200}
            className="relative z-20 mx-auto w-full max-w-[232px] lg:-mt-2 lg:ml-auto lg:mr-0"
          >
            <div className="flex flex-col gap-1 rounded-[11px] border border-[#ffdfc5] bg-white p-1 shadow-xs">
              {candidateStories.map((story) => (
                <article
                  key={story.id}
                  className={`relative flex min-h-[126px] flex-col justify-between rounded-[8px] px-3.5 py-2.5 transition ${story.cardClass}`}
                >
                  <div className="flex items-start justify-between">
                    <div className="relative h-[30px] w-[30px] shrink-0 overflow-hidden rounded-full bg-[#e5e0d8]">
                      <img
                        src={figmaSprite}
                        alt={story.name}
                        className={`pointer-events-none absolute max-w-none ${story.avatarCrop}`}
                      />
                    </div>

                    <span
                      aria-hidden="true"
                      className={`font-sans text-[26px] font-bold leading-none select-none ${story.quoteColor}`}
                    >
                      ❝
                    </span>
                  </div>

                  <p className="mt-1.5 text-[8.3px] font-normal leading-[1.5] text-[#777]">
                    {story.quote}
                  </p>

                  <p className="mt-1.5 text-[9.3px] font-semibold leading-snug text-[#332b2a]">
                    {story.name}
                  </p>
                </article>
              ))}
            </div>
          </ScrollReveal>
        </div>
      </div>

      {/* Partner Logos Bar (1848:232) */}
      <div className="relative z-10 w-full bg-[#59637c]">
        <div className="mx-auto flex min-h-[116px] max-w-[1380px] flex-wrap items-center justify-center gap-x-8 gap-y-4 px-6 py-5 md:justify-between md:px-10 lg:px-[90px]">
          {partnerLogos.map((partner) => (
            <div
              key={partner.name}
              title={partner.name}
              aria-label={partner.name}
              className={`relative shrink-0 overflow-hidden opacity-95 transition hover:opacity-100 ${partner.boxClass}`}
            >
              <img
                src={figmaSprite}
                alt={partner.name}
                className={`pointer-events-none absolute max-w-none ${partner.imgClass}`}
              />
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default HeroSection
