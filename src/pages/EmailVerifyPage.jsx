import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'

export default function EmailVerifyPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState(
    location.state?.email || sessionStorage.getItem('afriva_verify_email') || '',
  )
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    if (loading) return
    setError('')
    setLoading(true)
    try {
      await authApi.verifyEmail({ email: email.trim().toLowerCase(), code: code.trim() })
      sessionStorage.removeItem('afriva_verify_email')
      navigate('/success')
    } catch (err) {
      setError(err.message || 'Invalid or expired verification code.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#eeeeee] px-4 py-6 flex items-center justify-center">
      <section className="w-full max-w-[440px] rounded-[20px] bg-white p-8 shadow-xl">
        <img src="/images/afriva-logo.webp" alt="Afriva" className="h-auto w-[100px] mb-6" />
        <h1 className="text-[24px] font-semibold text-[#171717] mb-2">Verify your email</h1>
        <p className="text-xs text-[#666] mb-6">Enter the 6-digit code sent to your email address.</p>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input type="email" required placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          <input type="text" inputMode="numeric" maxLength={6} required placeholder="6-digit code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm tracking-widest" />
          {error && <p role="alert" className="rounded bg-red-50 p-2.5 text-xs text-red-700">{error}</p>}
          <button type="submit" disabled={loading} className="w-full h-[44px] flex items-center justify-center gap-2 rounded bg-[#7ac143] text-white text-sm font-semibold hover:bg-[#68a837] disabled:opacity-60">
            {loading && <Loader2 size={16} className="animate-spin" />}
            Verify Email
          </button>
        </form>
        <p className="mt-6 text-center text-xs">
          <Link to="/login" className="text-[#1a1a1a] hover:text-[#7ac143]">Back to log in</Link>
        </p>
      </section>
    </main>
  )
}
