import { useState } from 'react'
import { ArrowLeft, Key, Loader2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'
import ForgotPasswordLayout from '../components/auth/ForgotPasswordLayout'

export default function ForgotPasswordPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    if (loading) return
    setError('')

    const trimmed = email.trim().toLowerCase()
    if (!trimmed || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      setError('Please enter a valid email address.')
      return
    }

    setLoading(true)
    try {
      await authApi.forgotPassword({ email: trimmed })
      sessionStorage.setItem('afriva_reset_email', trimmed)
      sessionStorage.setItem('afriva_reset_otp_sent_at', String(Date.now()))
      sessionStorage.removeItem('afriva_reset_token')
      navigate('/check-email', { state: { email: trimmed } })
    } catch (err) {
      setError(err.message || 'Unable to send verification code. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <ForgotPasswordLayout activeStep={1}>
      <div className="relative w-36 h-36 sm:w-44 sm:h-44 flex items-center justify-center mb-6">
        <div className="absolute inset-0 rounded-full border border-gray-100" />
        <div className="absolute inset-4 rounded-full border border-gray-100" />
        <div className="absolute inset-8 rounded-full border border-gray-100" />
        <div className="w-12 h-12 bg-[#f9fafb] rounded-full flex items-center justify-center border border-gray-200 z-10">
          <Key size={20} className="text-[#666666]" />
        </div>
      </div>

      <h1 className="text-[26px] sm:text-[28px] font-bold text-[#1a1a1a] leading-tight mb-2 text-center">
        Forgot password?
      </h1>
      <p className="text-[14px] text-[#666666] mb-8 text-center">
        No worries, we&apos;ll send a 6-digit verification code to your email.
      </p>

      <form className="w-full space-y-4" onSubmit={handleSubmit}>
        <div>
          <label htmlFor="forgot-email" className="block text-[13px] font-bold text-[#1a1a1a] mb-1.5">
            Email
          </label>
          <input
            id="forgot-email"
            type="email"
            required
            disabled={loading}
            placeholder="Enter your email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full border border-gray-300 rounded-md px-4 py-3 text-sm focus:outline-none focus:border-[#7ac143] focus:ring-2 focus:ring-[#7ac143]/15 transition-colors disabled:bg-gray-50"
          />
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
          {loading ? 'Sending code...' : 'Continue'}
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
