import { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Navbar from './components/Navbar'
import SessionExpiredAlert from './components/SessionExpiredAlert'
import HomePage from './pages/HomePage'
import ChatbotWidget from './components/chatbot/ChatbotWidget'
const LoginPage = lazy(() => import('./pages/LoginPage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const RecruiterLoginPage = lazy(() => import('./pages/RecruiterLoginPage'))
const RecruiterRegisterPage = lazy(() => import('./pages/RecruiterRegisterPage'))
const RecruiterDashboardPage = lazy(() => import('./pages/RecruiterDashboardPage'))
const RecruiterPostJobPage = lazy(() => import('./pages/RecruiterPostJobPage'))
const RecruiterAccountPage = lazy(() => import('./pages/RecruiterAccountPage'))
const AdminDashboardPage = lazy(() => import('./pages/AdminDashboardPage'))
const AdminModerationPage = lazy(() => import('./pages/AdminModerationPage'))
const AdminSecurityPage = lazy(() => import('./pages/AdminSecurityPage'))
const AdminCandidatesPage = lazy(() => import('./pages/AdminCandidatesPage'))
const AdminRecruitersPage = lazy(() => import('./pages/AdminRecruitersPage'))
const CandidateAccountPage = lazy(() => import('./pages/CandidateAccountPage'))
const CVAnalysisPage = lazy(() => import('./pages/CVAnalysisPage'))
const JobsPage = lazy(() => import('./pages/JobsPage'))
const ForgotPasswordPage = lazy(() => import('./pages/ForgotPasswordPage'))
const ResetPasswordPage = lazy(() => import('./pages/ResetPasswordPage'))

// ẩn Navbar khi vào URL /admin:
function HeaderNavbar() {
  const location = useLocation()
  if (location.pathname.startsWith('/admin')) return null
  return <Navbar />
}

function PageLoader() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center text-sm font-medium text-cview-dark/60">
      Đang tải trang...
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className="cview-page-background text-cview-dark min-h-screen">
          <HeaderNavbar />
          <SessionExpiredAlert />
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/cv-analysis" element={<CVAnalysisPage />} />
              <Route path="/jobs" element={<JobsPage />} />
              <Route path="/jobs/:jobId" element={<JobsPage />} />
              <Route path="/candidate/account" element={<CandidateAccountPage />} />

              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />

              <Route path="/recruiter/login" element={<RecruiterLoginPage />} />
              <Route path="/recruiter/register" element={<RecruiterRegisterPage />} />
              <Route path="/recruiter/dashboard" element={<RecruiterDashboardPage />} />
              <Route path="/recruiter/account" element={<RecruiterAccountPage />} />
              <Route path="/recruiter/post-job" element={<RecruiterPostJobPage />} />

              <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
              <Route path="/admin/moderation" element={<AdminModerationPage />} />
              <Route path="/admin/security" element={<AdminSecurityPage />} />
              <Route path="/admin/candidates" element={<AdminCandidatesPage />} />
              <Route path="/admin/recruiters" element={<AdminRecruitersPage />} />
            </Routes>
          </Suspense>

          <ChatbotWidget />
        </div>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
