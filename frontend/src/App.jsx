import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Navbar from './components/Navbar'
import SessionExpiredAlert from './components/SessionExpiredAlert'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import RecruiterLoginPage from './pages/RecruiterLoginPage'
import RecruiterRegisterPage from './pages/RecruiterRegisterPage'
import RecruiterDashboardPage from './pages/RecruiterDashboardPage'
import RecruiterPostJobPage from './pages/RecruiterPostJobPage'
import AdminDashboardPage from './pages/AdminDashboardPage'
import AdminModerationPage from './pages/AdminModerationPage'
import AdminSecurityPage from './pages/AdminSecurityPage'
import CandidateAccountPage from './pages/CandidateAccountPage'
import CVAnalysisPage from './pages/CVAnalysisPage'
import JobsPage from './pages/JobsPage'
import RecruiterAccountPage from './pages/RecruiterAccountPage'
import AdminCandidatesPage from './pages/AdminCandidatesPage'
import AdminRecruitersPage from './pages/AdminRecruitersPage' 

// ẩn Navbar khi vào URL /admin:
function HeaderNavbar() {
  const location = useLocation()
  if (location.pathname.startsWith('/admin')) return null
  return <Navbar />
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className="cview-page-background text-cview-dark min-h-screen">
          <HeaderNavbar />
          <SessionExpiredAlert />
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/cv-analysis" element={<CVAnalysisPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/candidate/account" element={<CandidateAccountPage />} />

            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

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
        </div>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App