import { useEffect, useState } from 'react'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { authApi } from '../api/authApi'
import { accountApi } from '../api/accountApi'

export default function CreateAccountPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    email: '',
    username: '',
    brand_name: '',
    phone_number: '',
    country_id: '',
    password: '',
    confirm_password: '',
  })
  const [countries, setCountries] = useState([])
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    accountApi.listCountries()
      .then((list) => { if (active && Array.isArray(list)) setCountries(list) })
      .catch(() => { /* country list unavailable; user can retry by reloading */ })
    return () => { active = false }
  }, [])

  async function handleSubmit(e) {
    e.preventDefault()
    if (loading) return
    setError('')
    if (!form.country_id) {
      setError('Please select your country so we can validate your phone number.')
      return
    }
    setLoading(true)
    try {
      await authApi.register({ ...form, country_id: Number(form.country_id) })
      sessionStorage.setItem('afriva_verify_email', form.email.trim().toLowerCase())
      navigate('/verify-email', { state: { email: form.email.trim().toLowerCase() } })
    } catch (err) {
      setError(err.message || 'Unable to create account.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#eeeeee] px-4 py-6 flex items-center justify-center">
      <section className="w-full max-w-[460px] rounded-[20px] bg-white p-8 shadow-xl">
        <Link to="/" className="inline-block mb-6">
          <img src="/images/afriva-logo.webp" alt="Afriva" className="h-auto w-[110px]" />
        </Link>
        <h1 className="text-[26px] font-semibold text-[#171717] mb-1">Create account</h1>
        <p className="text-[13px] text-[#777] mb-6">Join Afriva to start shopping</p>
        <form onSubmit={handleSubmit} className="space-y-3.5">
          <input type="email" required placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          <input type="text" required placeholder="Username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          <input type="text" required placeholder="Brand or display name" value={form.brand_name} onChange={(e) => setForm({ ...form, brand_name: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          <input type="tel" required placeholder="Phone number (e.g. +923001234567)" value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          <select required value={form.country_id} onChange={(e) => setForm({ ...form, country_id: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] bg-white px-3 text-sm text-[#171717]">
            <option value="">Select country</option>
            {countries.map((c) => (
              <option key={c.id} value={c.id}>{c.name}{c.dial_code ? ` (${c.dial_code})` : ''}</option>
            ))}
          </select>
          <div className="relative">
            <input type={showPassword ? 'text' : 'password'} required placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 pr-10 text-sm" />
            <button type="button" onClick={() => setShowPassword((v) => !v)} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
          <input type="password" required placeholder="Confirm password" value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} className="h-[42px] w-full rounded border border-[#e7e7e7] px-3 text-sm" />
          {error && <p role="alert" className="rounded bg-red-50 p-2.5 text-xs text-red-700">{error}</p>}
          <button type="submit" disabled={loading} className="w-full h-[44px] flex items-center justify-center gap-2 rounded bg-[#7ac143] text-white text-sm font-semibold hover:bg-[#68a837] disabled:opacity-60">
            {loading && <Loader2 size={16} className="animate-spin" />}
            {loading ? 'Creating account...' : 'Sign up'}
          </button>
        </form>
        <p className="mt-6 text-center text-xs text-[#777]">
          Already have an account? <Link to="/login" className="font-semibold text-[#1a1a1a] hover:text-[#7ac143]">Log in</Link>
        </p>
      </section>
    </main>
  )
}
