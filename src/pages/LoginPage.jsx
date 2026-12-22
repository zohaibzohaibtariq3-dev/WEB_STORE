import { useState } from 'react'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'
import { useAuth } from '../context/AuthContext'

export default function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { completeLogin } = useAuth()
  const [showPassword, setShowPassword] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    if (loading) return
    setError('')
    setSuccess('')

    const trimmedEmail = email.trim()
    if (!trimmedEmail || !password) {
      setError('Please enter both your email and password.')
      return
    }

    setLoading(true)
    try {
      const tokens = await authApi.login({ email: trimmedEmail, password })
      await completeLogin(tokens)
      setSuccess('Logged in successfully. Redirecting...')
      const next = location.state?.from || '/'
      setTimeout(() => navigate(next, { replace: true }), 400)
    } catch (err) {
      setError(err.message || 'Unable to log in. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#eeeeee] px-4 py-5 sm:px-7 sm:py-8">
      <section className="mx-auto grid min-h-[calc(100vh-40px)] w-full max-w-[1280px] grid-cols-1 overflow-hidden rounded-[20px] bg-white p-3 shadow-[0_18px_50px_rgba(0,0,0,0.08)] sm:min-h-[calc(100vh-64px)] sm:p-4 lg:grid-cols-[0.88fr_1.12fr]">
        {/* Login Form */}
        <div className="flex items-center justify-center px-5 py-10 sm:px-10 lg:px-[7%] lg:py-12">
          <div className="w-full max-w-[430px]">
            <Link to="/" className="inline-block mb-6">
              <img
                src="/images/afriva-logo.webp"
                alt="Afriva"
                className="h-auto w-[125px] object-contain"
              />
            </Link>

            <h1 className="text-[28px] font-semibold leading-tight tracking-[-0.6px] text-[#171717]">
              Login
            </h1>
            <p className="mt-1 text-[14px] text-[#929292]">
              Welcome to Afriva - Login to your account
            </p>

            <form onSubmit={handleSubmit} className="mt-7">
              <div className="mb-4">
                <label htmlFor="email" className="mb-2 block text-[12px] font-medium text-[#222]">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  disabled={loading}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Enter email"
                  className="h-[42px] w-full rounded-[4px] border border-[#e7e7e7] bg-white px-3 text-[13px] text-[#171717] outline-none transition placeholder:text-[#aaa] focus:border-[#8bc541] focus:ring-2 focus:ring-[#8bc541]/15 disabled:bg-gray-50"
                />
              </div>

              <div>
                <label htmlFor="password" className="mb-2 block text-[12px] font-medium text-[#222]">
                  Password
                </label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    disabled={loading}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="h-[42px] w-full rounded-[4px] border border-[#e7e7e7] bg-white px-3 pr-11 text-[13px] text-[#171717] outline-none transition placeholder:text-[#aaa] focus:border-[#8bc541] focus:ring-2 focus:ring-[#8bc541]/15 disabled:bg-gray-50"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute inset-y-0 right-0 flex w-10 items-center justify-center text-[#999] hover:text-[#333]"
                  >
                    {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                  </button>
                </div>
              </div>

              <div className="mt-2 flex justify-end">
                <Link to="/forgot-password" className="text-[12px] font-medium text-[#333] hover:text-[#7ac143]">
                  Forgot Password?
                </Link>
              </div>

              {error && (
                <p role="alert" className="mt-4 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700">
                  {error}
                </p>
              )}

              {success && (
                <p role="status" className="mt-4 rounded-md border border-[#cde5b0] bg-[#f2f8e9] px-3 py-2.5 text-xs text-[#4b7520]">
                  {success}
                </p>
              )}

              <button
                type="submit"
                disabled={loading}
                className="mt-6 flex h-[44px] w-full items-center justify-center gap-2 rounded-[5px] bg-[#7ac143] text-[13px] font-semibold text-white shadow-[0_5px_12px_rgba(139,197,65,0.28)] transition hover:bg-[#68a837] focus:outline-none focus:ring-2 focus:ring-[#7ac143] focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading && <Loader2 size={16} className="animate-spin" />}
                {loading ? 'Logging in...' : 'Log In'}
              </button>
            </form>

            <p className="mt-8 text-center text-[12px] text-[#777]">
              Don’t have an account?{' '}
              <Link to="/signup" className="font-medium text-[#333] hover:text-[#7ac143]">
                Sign up
              </Link>
            </p>
          </div>
        </div>

        {/* Image Panel */}
        <div className="relative hidden min-h-[420px] overflow-hidden rounded-[17px] lg:block">
          <img
            src="/images/clothing-rack.webp"
            alt="Clothes displayed on wooden hangers in a clothing store"
            className="absolute inset-0 h-full w-full object-cover object-center"
          />
          <div className="absolute inset-0 bg-black/[0.03]" />
        </div>
      </section>
    </main>
  )
}
