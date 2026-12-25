import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import ComingSoonBanner from './components/ComingSoonBanner'
import Footer from './components/Footer'
import Navbar from './components/Navbar'
import ProtectedRoute from './components/ProtectedRoute'
import { AuthProvider } from './context/AuthContext'
import AIAssistantPage from './pages/AIAssistantPage'
import AdminPage from './pages/AdminPage'
import BookingsPage from './pages/BookingsPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import MoviesPage from './pages/MoviesPage'
import ProfilePage from './pages/ProfilePage'
import ReviewsPage from './pages/ReviewsPage'
import RegisterPage from './pages/RegisterPage'
import VerifyOtpPage from './pages/VerifyOtpPage'

const MovieDetailPage = lazy(() => import('./pages/MovieDetailPage'))

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col bg-[#07080d] text-zinc-100">
          <Navbar />
          <main className="flex-1">
            <Routes>
              {/* Phase 1 Landing Page */}
              <Route path="/" element={<HomePage />} />
              <Route path="/movies" element={<MoviesPage />} />
              <Route path="/movies/:movieKey" element={<Suspense fallback={<p className="p-8 text-zinc-300">Loading movie page…</p>}><MovieDetailPage /></Suspense>} />

              {/* Authentication Routes */}
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/verify-otp" element={<VerifyOtpPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />

              {/* Directors discovery removed from the dashboard. */}
              <Route path="/directors/*" element={<Navigate to="/" replace />} />

              {/* Phase 3.2 Protected AI Assistant */}
              <Route
                path="/ai-assistant"
                element={
                  <ProtectedRoute>
                    <AIAssistantPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/bookings"
                element={<BookingsPage />}
              />
              <Route path="/reviews" element={<ReviewsPage />} />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute>
                    <AdminPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="*"
                element={
                  <ComingSoonBanner
                    title="Page Not Found"
                    description="The page you requested does not exist in CineHub AI."
                  />
                }
              />
            </Routes>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
