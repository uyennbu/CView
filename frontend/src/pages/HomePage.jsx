import HeroSection from '../sections/HeroSection'
import CVAnalysisSection from '../sections/CVAnalysisSection'
import {
  FeaturedJobsSection,
  JobNetworkSection,
} from '../sections/JobConnectionSection'
import TestimonialsSection from '../sections/TestimonialsSection'
import ContactSection from '../sections/ContactSection'

export default function HomePage() {
  return (
    <main className="w-full overflow-x-clip bg-[#fff9ed]">
      <HeroSection />
      <FeaturedJobsSection />
      <CVAnalysisSection />
      <JobNetworkSection />
      <TestimonialsSection />
      <ContactSection />
    </main>
  )
}
