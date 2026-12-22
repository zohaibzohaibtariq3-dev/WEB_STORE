import { useEffect, useState } from 'react'
import { ArrowLeft, Eye, EyeOff, Loader2, Lock } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'
import ForgotPasswordLayout from '../components/auth/ForgotPasswordLayout'

export default function SetNewPasswordPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const resetToken =
    location.state?.resetToken || sessionStorage.getItem('afriva_reset_token') || ''

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!resetToken) {
      navigate('/forgot-password', { replace: true })
    }
  }, [resetToken, navigate])

  const hasMinLength = password.length >= 8
  const hasUpper = /[A-Z]/.test(password)
  const hasLower = /[a-z]/.test(password)
  const hasDigit = /\d/.test(password)
  const passwordsMatch = password.length > 0 && password === confirmPassword

  async function handleSubmit(e) {
    e.preventDefault()
    if (loading) return
    setError('')

    if (!hasMinLength || !hasUpper || !hasLower || !hasDigit) {
      setError('Password must be at least 8 characters and include uppercase, lowercase, and a number.')
      return
    }
    if (!passwordsMatch) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)
    try {
      await authApi.resetPassword({
        reset_token: resetToken,
        new_password: password,
        confirm_password: confirmPassword,
      })
      sessionStorage.removeItem('afriva_reset_email')
      sessionStorage.removeItem('afriva_reset_token')
      sessionStorage.removeItem('afriva_reset_otp_sent_at')
      navigate('/password-reset-success', { replace: true })
    } catch (err) {
      setError(err.message || 'Unable to reset password. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <ForgotPasswordLayout activeStep={3}>
      <div className="relative w-36 h-36 sm:w-44 sm:h-44 flex items-center justify-center mb-6">
        <div className="absolute inset-0 rounded-full border border-gray-100" />
        <div className="absolute inset-4 rounded-full border border-gray-100" />
        <div className="absolute inset-8 rounded-full border border-gray-100" />
        <div className="w-12 h-12 bg-[#f9fafb] rounded-full flex items-center justify-center border border-gray-200 z-10">
          <Lock size={20} className="text-[#666666]" />
        </div>
      </div>

      <h1 className="text-[26px] sm:text-[28px] font-bold text-[#1a1a1a] leading-tight mb-2 text-center">
        Set new password
      </h1>
      <p className="text-[14px] text-[#666666] mb-7 text-center">
        Your new password must be different from previously used passwords.
      </p>

      <form className="w-full space-y-4" onSubmit={handleSubmit}>
        <div>
          <label htmlFor="new-password" className="block text-[13px] font-bold text-[#1a1a1a] mb-1.5">
            New Password
          </label>
          <div className="relative">
            <input
              id="new-password"
              type={showPassword ? 'text' : 'password'}
              required
              disabled={loading}
              placeholder="Enter new password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-4 py-3 pr-11 text-sm focus:outline-none focus:border-[#7ac143] focus:ring-2 focus:ring-[#7ac143]/15 transition-colors disabled:bg-gray-50"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </div>

        <div>
          <label htmlFor="confirm-password" className="block text-[13px] font-bold text-[#1a1a1a] mb-1.5">
            Confirm Password
          </label>
          <div className="relative">
            <input
              id="confirm-password"
              type={showConfirmPassword ? 'text' : 'password'}
              required
              disabled={loading}
              placeholder="Confirm new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-4 py-3 pr-11 text-sm focus:outline-none focus:border-[#7ac143] focus:ring-2 focus:ring-[#7ac143]/15 transition-colors disabled:bg-gray-50"
            />
            <button
              type="button"
              onClick={() => setShowConfirmPassword((v) => !v)}
              aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </div>

        <div className="space-y-1.5 pt-1">
          {[
            { ok: hasMinLength, label: 'At least 8 characters' },
            { ok: hasUpper && hasLower, label: 'Uppercase and lowercase letters' },
            { ok: hasDigit, label: 'At least one number' },
            { ok: passwordsMatch, label: 'Passwords match' },
          ].map((rule) => (
            <div key={rule.label} className="flex items-center">
              <div
                className={`w-4 h-4 rounded-full border flex items-center justify-center mr-2 ${
                  rule.ok ? 'border-[#7ac143] bg-[#f2f8e9]' : 'border-gray-300'
                }`}
              >
                {rule.ok && <div className="w-2 h-2 rounded-full bg-[#7ac143]" />}
              </div>
              <span className={`text-[12px] ${rule.ok ? 'text-[#1a1a1a]' : 'text-[#888888]'}`}>
                {rule.label}
              </span>
            </div>
          ))}
        </div>

        {error && (
          <p role="alert" className="rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full flex items-center justify-center gap-2 bg-[#7ac143] text-white font-bold rounded-md py-3 hover:bg-[#68a837] transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {loading && <Loader2 size={16} className="animate-spin" />}
          {loading ? 'Resetting password...' : 'Reset password'}
        </button>
      </form>

      <div className="w-full flex justify-center mt-8">
        <Link
          to="/login"
          className="flex items-center text-[13px] font-bold text-[#1a1a1a] hover:text-[#7ac143] transition-colors"
        >
          <ArrowLeft size={16} className="mr-2" />
          Back to log in
        </Link>
      </div>
    </ForgotPasswordLayout>
  )
}
