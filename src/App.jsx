import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'
import ProductDetailPage from './pages/ProductDetailPage'
import CreateAccountPage from './pages/CreateAccountPage'
import CheckEmailPage from './pages/CheckEmailPage'
import EmailVerifyPage from './pages/EmailVerifyPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import LoginPage from './pages/LoginPage'
import PasswordResetSuccessPage from './pages/PasswordResetSuccessPage'
import SetNewPasswordPage from './pages/SetNewPasswordPage'
import SetupProfilePage from './pages/SetupProfilePage'
import SuccessPage from './pages/SuccessPage'
import VerificationPage from './pages/VerificationPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/home" element={<HomePage />} />
        <Route path="/product" element={<ProductDetailPage />} />
        <Route path="/product/:id" element={<ProductDetailPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<CreateAccountPage />} />
        <Route path="/create-account" element={<CreateAccountPage />} />
        <Route path="/verify-email" element={<EmailVerifyPage />} />
        <Route path="/email-verify" element={<EmailVerifyPage />} />
        <Route path="/verification" element={<VerificationPage />} />
        <Route path="/setup-profile" element={<SetupProfilePage />} />
        <Route path="/success" element={<SuccessPage />} />
        <Route path="/account-created" element={<SuccessPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/forgot-password/check-email" element={<CheckEmailPage />} />
        <Route path="/check-email" element={<CheckEmailPage />} />
        <Route path="/forgot-password/set-password" element={<SetNewPasswordPage />} />
        <Route path="/reset-password" element={<SetNewPasswordPage />} />
        <Route path="/forgot-password/success" element={<PasswordResetSuccessPage />} />
        <Route path="/password-reset-success" element={<PasswordResetSuccessPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}