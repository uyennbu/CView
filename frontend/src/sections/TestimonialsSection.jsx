import figmaSprite from '../assets/homepage/figma-sprite.png'
import ScrollReveal from '../components/ScrollReveal'

const backgroundPortraits = [
  {
    id: 'portrait-1',
    positionClass: 'left-[18%] top-[11%] h-[47.7px] w-[47.7px]',
    cropClass: 'h-[11702.86%] left-[-671.43%] top-[-7462.86%] w-[3097.14%]',
  },
  {
    id: 'portrait-2',
    positionClass: 'right-[17%] top-[11%] h-[54.5px] w-[54.5px]',
    cropClass: 'h-[10240%] left-[-2105%] top-[-6530%] w-[2710%]',
  },
  {
    id: 'portrait-3',
    positionClass: 'left-[4.5%] top-[31%] h-[47.7px] w-[47.7px]',
    cropClass: 'h-[11702.86%] left-[-188.57%] top-[-7762.86%] w-[3097.14%]',
  },
  {
    id: 'portrait-4',
    positionClass: 'right-[4.5%] top-[31%] h-[47.7px] w-[47.7px]',
    cropClass: 'h-[11702.86%] left-[-2840%] top-[-7762.86%] w-[3097.14%]',
  },
  {
    id: 'portrait-5',
    positionClass: 'left-[12.5%] top-[55%] h-[68.1px] w-[68.1px]',
    cropClass: 'h-[8192%] left-[-316%] top-[-5676%] w-[2168%]',
  },
  {
    id: 'portrait-6',
    positionClass: 'right-[12.5%] top-[55%] h-[68.1px] w-[68.1px]',
    cropClass: 'h-[8192%] left-[-1780%] top-[-5676%] w-[2168%]',
  },
  {
    id: 'portrait-7',
    positionClass: 'left-[8.5%] bottom-[11%] h-[39.5px] w-[39.5px]',
    cropClass: 'h-[14124.14%] left-[-393.1%] top-[-10358.62%] w-[3737.93%]',
  },
  {
    id: 'portrait-8',
    positionClass: 'right-[7%] bottom-[11%] h-[49px] w-[49px]',
    cropClass: 'h-[11377.78%] left-[-2686.11%] top-[-8333.33%] w-[3011.11%]',
  },
]

function TestimonialsSection() {
  return (
    <section
      id="danh-gia"
      className="relative isolate w-full overflow-hidden bg-[#f0edfe]"
    >
      <div className="relative mx-auto flex min-h-[480px] max-w-[1380px] flex-col items-center justify-center px-6 py-14 md:px-10 lg:min-h-[560px] lg:py-16">
        {/* Static Decorative Background Portraits (Desktop >= lg) */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 hidden select-none lg:block"
        >
          {backgroundPortraits.map((item) => (
            <div
              key={item.id}
              className={`absolute overflow-hidden rounded-full ${item.positionClass}`}
            >
              <img
                src={figmaSprite}
                alt=""
                className={`pointer-events-none absolute max-w-none ${item.cropClass}`}
              />
            </div>
          ))}
        </div>

        {/* Heading & Subtitle */}
        <ScrollReveal direction="up" className="relative z-10 mx-auto max-w-[720px] text-center">
          <h2 className="font-serif text-[clamp(1.85rem,3vw,2.45rem)] font-bold leading-[1.18] text-[#332b2a]">
            Đánh giá từ khách hàng
          </h2>
          <p className="mt-2.5 text-[14px] font-normal text-[#777] sm:text-[14.75px]">
            CView luôn được khách hàng tin cậy và yêu mến
          </p>
        </ScrollReveal>

        {/* Central Testimonial Card (1848:585 — Thu nhỏ gọn hơn) */}
        <ScrollReveal
          direction="up"
          delay={120}
          className="relative z-10 mx-auto mt-8 w-full max-w-[650px] lg:mt-10"
        >
          <article className="relative flex min-h-[250px] flex-col items-center justify-between rounded-[20px] border-[1.239px] border-[#aee9ff] bg-white px-6 pb-7 pt-9 shadow-[0_8px_24px_rgba(89,99,124,0.05)] sm:min-h-[275px] sm:px-11 sm:pb-8 sm:pt-10">
            {/* Quotation Mark Icon (1848:586) */}
            <div className="relative h-[40.87px] w-[47.68px] shrink-0 scale-90 overflow-hidden">
              <img
                src={figmaSprite}
                alt=""
                aria-hidden="true"
                className="pointer-events-none absolute left-[-1514.29%] top-[-9253.33%] h-[13653.33%] w-[3097.14%] max-w-none"
              />
            </div>

            {/* Quote Text */}
            <p className="my-5 max-w-[560px] text-center text-[13.5px] font-normal leading-[1.6] text-[#777] sm:text-[14px]">
              Cảm ơn Cview rất nhiều. Nhờ những gợi ý của web, tôi đã đặt ra lộ trình cải thiện rõ ràng cho bản thân. Từ một sinh viên với CV yếu, tôi đã tìm được công việc fullstack như mình mong ước!
            </p>

            {/* Footer Bar: Role, Google Icon & 5 Stars */}
            <div className="flex w-full flex-wrap items-center justify-between gap-4 pt-1">
              <p className="text-[16px] font-bold tracking-tight text-[#0c182b] sm:text-[16.8px]">
                Web Developer
              </p>

              {/* Google 'G' Icon (1848:589) */}
              <div className="relative h-[43.6px] w-[42.2px] shrink-0 scale-90 overflow-hidden">
                <img
                  src={figmaSprite}
                  alt="Google Review"
                  className="pointer-events-none absolute left-[-1716.13%] top-[-9209.38%] h-[12800%] w-[3496.77%] max-w-none"
                />
              </div>

              <p
                aria-label="5 trên 5 sao"
                className="text-[20px] font-medium tracking-wider text-[#ffb600] sm:text-[22.5px]"
              >
                ★ ★ ★ ★ ★
              </p>
            </div>
          </article>
        </ScrollReveal>
      </div>
    </section>
  )
}

export default TestimonialsSection
