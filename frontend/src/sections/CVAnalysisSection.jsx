import { Link } from 'react-router-dom'
import ScrollReveal from '../components/ScrollReveal'

const matchedRoles = [
  {
    rank: '01',
    title: 'Product Designer',
    score: '92%',
    rowBg: 'bg-[#edf8f2]',
    badgeBg: 'bg-[#d4eee5] text-[#285b43]',
  },
  {
    rank: '02',
    title: 'UX Researcher',
    score: '86%',
    rowBg: 'bg-[#f7f9f7]',
    badgeBg: 'bg-[#e8ede9] text-[#53665c]',
  },
  {
    rank: '03',
    title: 'UI Designer',
    score: '81%',
    rowBg: 'bg-[#f7f9f7]',
    badgeBg: 'bg-[#e8ede9] text-[#53665c]',
  },
]

function CVAnalysisSection() {
  return (
    <section
      id="phan-tich-cv"
      className="relative isolate w-full overflow-hidden bg-[#d4eee5] py-14 sm:py-16 lg:py-[52px]"
    >
      <div className="mx-auto grid w-full max-w-[1380px] grid-cols-1 items-center gap-10 px-6 md:px-10 lg:grid-cols-[0.95fr_1.05fr] lg:gap-12 lg:px-[72px]">
        {/* Left Column: Value Proposition */}
        <ScrollReveal direction="left" className="flex flex-col items-start">
          <p className="text-[15px] font-semibold uppercase tracking-[2.27px] text-[#466a60] sm:text-[16.51px]">
            PHÂN TÍCH CV
          </p>

          <h2 className="mt-5 font-serif text-[clamp(2.2rem,3.6vw,2.97rem)] font-bold leading-[1.16] text-[#332b2a]">
            CV của bạn,
            <br />
            Cơ hội tiếp theo của bạn
          </h2>

          <p className="mt-7 max-w-[565px] text-[15.5px] font-normal leading-[1.65] text-[#4d625d] sm:text-[17.55px]">
            Hãy tải lên CV của bạn để được đánh giá tổng quan.
            <br />
            Khám phá các công việc phù hợp, được sắp xếp theo mức độ tương thích với hồ sơ của bạn, từ cao xuống thấp.
          </p>

          <Link
            to="/cv-analysis"
            className="mt-10 inline-flex h-[61.9px] min-w-[290px] items-center justify-center gap-4 rounded-[30.963px] bg-[#332b2a] px-8 text-[16.93px] font-medium !text-white shadow-xs transition hover:-translate-y-0.5 hover:bg-[#4a3f3d] sm:min-w-[315.8px]"
          >
            <span>Tiến hành phân tích CV</span>
            <span aria-hidden="true">→</span>
          </Link>

          <p className="mt-5 text-[14.45px] font-normal text-[#526b62]">
            Phân tích CV, phân tích chiến lược xin việc
          </p>
        </ScrollReveal>

        {/* Right Column: CV Analysis Workflow Preview Card */}
        <ScrollReveal direction="right" delay={140} className="w-full">
          <div className="mx-auto w-full max-w-[625.5px] rounded-[26.835px] bg-white p-6 shadow-[0_10.321px_18.578px_rgba(38,77,64,0.07)] sm:p-8">
            <p className="text-[13.62px] font-semibold uppercase tracking-wide text-[#526b62]">
              CÁCH CVIEW HOẠT ĐỘNG
            </p>

            {/* Step 01 — Dashed Cream Box */}
            <Link
              to="/cv-analysis"
              className="mt-5 flex items-center gap-4 rounded-[14.45px] border-[1.24px] border-dashed border-[#d7c9b7] bg-[#fff9ed] px-4 py-3.5 transition hover:border-[#332b2a]"
            >
              <span className="flex h-[45.4px] w-[45.4px] shrink-0 items-center justify-center rounded-full bg-[#332b2a] text-[14.45px] font-medium text-white">
                01
              </span>
              <div className="min-w-0">
                <p className="text-[16.5px] font-semibold leading-snug text-[#332b2a] sm:text-[17.55px]">
                  Tải CV lên
                </p>
                <p className="mt-0.5 text-[13.5px] font-normal text-[#66716d] sm:text-[14.24px]">
                  Tải CV lên với định dạng pdf, ưu tiên chuẩn ATS
                </p>
              </div>
            </Link>

            {/* Step 02 */}
            <div className="mt-5 flex items-center gap-4 px-4">
              <span className="flex h-[45.4px] w-[45.4px] shrink-0 items-center justify-center rounded-full bg-[#edeaff] text-[14.45px] font-medium text-[#51486e]">
                02
              </span>
              <div className="min-w-0">
                <p className="text-[16.5px] font-semibold leading-snug text-[#332b2a] sm:text-[17.55px]">
                  Nhận đánh giá tổng quan
                </p>
                <p className="mt-0.5 text-[13.5px] font-normal text-[#66716d] sm:text-[14.24px]">
                  Điểm mạnh, điểm yếu và những hướng cải thiện
                </p>
              </div>
            </div>

            {/* Divider */}
            <div className="my-4 h-[1.24px] w-full bg-[#e6ede8]" />

            {/* Step 03 */}
            <div className="flex items-center gap-4 px-4">
              <span className="flex h-[45.4px] w-[45.4px] shrink-0 items-center justify-center rounded-full bg-[#d4eee5] text-[14.45px] font-medium text-[#355e4b]">
                03
              </span>
              <div className="min-w-0">
                <p className="text-[16.5px] font-semibold leading-snug text-[#332b2a] sm:text-[17.55px]">
                  Tìm công việc phù hợp
                </p>
                <p className="mt-0.5 text-[13.5px] font-normal text-[#66716d] sm:text-[14.24px]">
                  Danh sách công việc chọn lọc được sắp xếp theo độ phù hợp
                </p>
              </div>
            </div>

            {/* Matched Jobs Preview List */}
            <div className="mt-4 flex flex-col gap-1.5">
              {matchedRoles.map((role) => (
                <Link
                  key={role.rank}
                  to={`/jobs?keyword=${encodeURIComponent(role.title)}`}
                  className={`flex h-[34px] items-center justify-between rounded-[8.257px] px-4 transition hover:brightness-97 ${role.rowBg}`}
                >
                  <div className="flex items-center gap-6">
                    <span className="text-[13.21px] font-medium text-[#66716d]">
                      {role.rank}
                    </span>
                    <span className="text-[14.66px] font-medium text-[#332b2a]">
                      {role.title}
                    </span>
                  </div>

                  <span
                    className={`inline-flex h-[27.8px] min-w-[88.7px] items-center justify-center rounded-[13.934px] px-3 text-[13.21px] font-medium ${role.badgeBg}`}
                  >
                    {role.score}
                  </span>
                </Link>
              ))}
            </div>
          </div>
        </ScrollReveal>
      </div>
    </section>
  )
}

export default CVAnalysisSection
