import { Check } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function SuccessPage() {
  return (
    <main className="min-h-screen bg-[#eeeeee] px-4 py-6 flex items-center justify-center">
      <section className="w-full max-w-[440px] rounded-[20px] bg-white p-8 shadow-xl text-center">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-[#7ac143] text-white">
          <Check size={22} />
        </div>
        <h1 className="text-2xl font-semibold text-[#171717] mb-2">Account Verified</h1>
        <p className="text-sm text-[#666] mb-6">Your email has been verified. You can now log in to Afriva.</p>
        <Link to="/login" className="inline-block w-full rounded bg-[#7ac143] py-3 text-sm font-semibold text-white hover:bg-[#68a837]">
          Go to Login
        </Link>
      </section>
    </main>
  )
}

