import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, Loader2, MailOpen } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'
import ForgotPasswordLayout from '../components/auth/ForgotPasswordLayout'

const OTP_LENGTH = 6
const OTP_EXPIRY_SECONDS = 5 * 60
const RESEND_COOLDOWN_SECONDS = 60

export default function CheckEmailPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const email = location.state?.email || sessionStorage.getItem('afriva_reset_email') || ''

  const [digits, setDigits] = useState(Array(OTP_LENGTH).fill(''))
  const [loading, setLoading] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [expiryRemaining, setExpiryRemaining] = useState(OTP_EXPIRY_SECONDS)
  const [resendCooldown, setResendCooldown] = useState(RESEND_COOLDOWN_SECONDS)
  const inputRefs = useRef([])

  useEffect(() => {
    if (!email) {
      navigate('/forgot-password', { replace: true })
    }
  }, [email, navigate])

  useEffect(() => {
    const sentAtRaw = Number(sessionStorage.getItem('afriva_reset_otp_sent_at') || Date.now())
    const tick = () => {
      const elapsed = Math.floor((Date.now() - sentAtRaw) / 1000)
      setExpiryRemaining(Math.max(0, OTP_EXPIRY_SECONDS - elapsed))
      setResendCooldown(Math.max(0, RESEND_COOLDOWN_SECONDS - elapsed))
    }
    tick()
    const timer = setInterval(tick, 1000)
    return () => clearInterval(timer)
  }, [statusMessage])

  const formatTime = (secs) => {
    const m = Math.floor(secs / 60)
    const s = secs % 60
    return `${m}:${String(s).padStart(2, '0')}`
  }

  function handleChange(index, value) {
    const clean = value.replace(/\D/g, '')
    if (!clean) {
      const next = [...digits]
      next[index] = ''
      setDigits(next)
      return
    }

    if (clean.length > 1) {
      const next = Array(OTP_LENGTH).fill('')
      clean.slice(0, OTP_LENGTH).split('').forEach((ch, idx) => {
        next[idx] = ch
      })
      setDigits(next)
      const focusIdx = Math.min(clean.length, OTP_LENGTH - 1)
      inputRefs.current[focusIdx]?.focus()
      return
    }

    const next = [...digits]
    next[index] = clean
    setDigits(next)
    if (index < OTP_LENGTH - 1) {
      inputRefs.current[index + 1]?.focus()
    }
  }

  function handleKeyDown(index, e) {
    if (e.key === 'Backspace' && !digits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus()
    }
  }

  function handlePaste(e) {
    e.preventDefault()
    const pasted = (e.clipboardData.getData('text') || '').replace(/\D/g, '').slice(0, OTP_LENGTH)
    if (!pasted) return
    const next = Array(OTP_LENGTH).fill('')
    pasted.split('').forEach((ch, idx) => {
      next[idx] = ch
    })
    setDigits(next)
    inputRefs.current[Math.min(pasted.length, OTP_LENGTH - 1)]?.focus()
  }

  async function handleVerify(e) {
    e.preventDefault()
    if (loading || resending) return
    setError('')
    setStatusMessage('')

    if (expiryRemaining <= 0) {
      setError('This verification code has expired. Please click Resend code to get a new one.')
      return
    }

    const otp = digits.join('')
    if (!/^\d{6}$/.test(otp)) {
      setError('Please enter all 6 digits of your verification code.')
      return
    }

    setLoading(true)
    try {
      const data = await authApi.verifyResetOtp({ email, otp })
      sessionStorage.setItem('afriva_reset_token', data.reset_token)
      navigate('/reset-password', {
        state: { email, resetToken: data.reset_token },
      })
    } catch (err) {
      setError(err.message || 'Invalid or expired verification code.')
    } finally {
      setLoading(false)
    }
  }

  async function handleResend() {
    if (resending || loading || resendCooldown > 0) return
    setError('')
    setStatusMessage('')
    setResending(true)
    try {
      await authApi.forgotPassword({ email })
      sessionStorage.setItem('afriva_reset_otp_sent_at', String(Date.now()))
      setDigits(Array(OTP_LENGTH).fill(''))
      setStatusMessage('A new 6-digit verification code has been sent to your email.')
      inputRefs.current[0]?.focus()
    } catch (err) {
      setError(err.message || 'Unable to resend verification code right now.')
    } finally {
      setResending(false)
    }
  }

  return (
    <ForgotPasswordLayout activeStep={2}>
      <div className="relative w-36 h-36 sm:w-44 sm:h-44 flex items-center justify-center mb-6">
        <div className="absolute inset-0 rounded-full border border-gray-100" />
        <div className="absolute inset-4 rounded-full border border-gray-100" />
        <div className="absolute inset-8 rounded-full border border-gray-100" />
        <div className="w-12 h-12 bg-[#f9fafb] rounded-full flex items-center justify-center border border-gray-200 z-10">
          <MailOpen size={20} className="text-[#666666]" />
        </div>
      </div>

      <h1 className="text-[26px] sm:text-[28px] font-bold text-[#1a1a1a] leading-tight mb-2 text-center">
        Check your email
      </h1>
      <p className="text-[14px] text-[#666666] mb-6 text-center">
        We sent a 6-digit verification code to <br />
        <span className="font-semibold text-[#1a1a1a]">{email}</span>
      </p>

      <form className="w-full" onSubmit={handleVerify}>
        <div className="flex justify-center gap-2 sm:gap-3 mb-4" onPaste={handlePaste}>
          {digits.map((digit, index) => (
            <input
              key={index}
              ref={(el) => {
                inputRefs.current[index] = el
              }}
              type="text"
              inputMode="numeric"
              autoComplete={index === 0 ? 'one-time-code' : 'off'}
              maxLength={1}
              disabled={loading || resending}
              value={digit}
              aria-label={`OTP digit ${index + 1}`}
              onChange={(e) => handleChange(index, e.target.value)}
              onKeyDown={(e) => handleKeyDown(index, e)}
              onFocus={(e) => e.target.select()}
              className="w-11 h-12 sm:w-12 sm:h-14 text-center text-xl font-bold text-[#1a1a1a] border border-gray-300 rounded-lg focus:outline-none focus:border-[#7ac143] focus:ring-2 focus:ring-[#7ac143]/20 transition-colors disabled:bg-gray-50"
            />
          ))}
        </div>

        <p className="text-center text-xs text-[#666666] mb-4">
          {expiryRemaining > 0 ? (
            <>Code expires in <span className="font-semibold text-[#1a1a1a]">{formatTime(expiryRemaining)}</span></>
          ) : (
            <span className="font-semibold text-red-600">Code expired. Please request a new code.</span>
          )}
        </p>

        {error && (
          <p role="alert" className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700">
            {error}
          </p>
        )}

        {statusMessage && (
          <p role="status" className="mb-4 rounded-md border border-[#cde5b0] bg-[#f2f8e9] px-3 py-2.5 text-xs text-[#4b7520]">
            {statusMessage}
          </p>
        )}

        <button
          type="submit"
          disabled={loading || resending}
          className="w-full flex items-center justify-center gap-2 bg-[#7ac143] text-white font-bold rounded-md py-3 mb-5 hover:bg-[#68a837] transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {loading && <Loader2 size={16} className="animate-spin" />}
          {loading ? 'Verifying...' : 'Verify code'}
        </button>
      </form>

      <p className="text-center text-[12px] text-[#666666] mb-6">
        Didn&apos;t receive the email?{' '}
        <button
          type="button"
          onClick={handleResend}
          disabled={resending || loading || resendCooldown > 0}
          className="font-semibold text-[#1a1a1a] hover:text-[#7ac143] hover:underline disabled:text-gray-400 disabled:no-underline disabled:cursor-not-allowed"
        >
          {resending
            ? 'Resending...'
            : resendCooldown > 0
              ? `Resend in ${resendCooldown}s`
              : 'Click to resend'}
        </button>
      </p>

      <div className="w-full flex justify-center">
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
