import { Link } from 'react-router-dom'

export default function SetupProfilePage() {
  return (
    <main className="min-h-screen bg-[#eeeeee] px-4 py-6 flex items-center justify-center">
      <section className="w-full max-w-[440px] rounded-[20px] bg-white p-8 shadow-xl text-center">
        <img src="/images/afriva-logo.webp" alt="Afriva" className="h-auto w-[100px] mx-auto mb-6" />
        <h1 className="text-2xl font-semibold text-[#171717] mb-2">Profile Setup</h1>
        <p className="text-sm text-[#666] mb-6">Your account is ready to use.</p>
        <Link to="/login" className="inline-block w-full rounded bg-[#7ac143] py-3 text-sm font-semibold text-white hover:bg-[#68a837]">
          Continue to Login
        </Link>
      </section>
    </main>
  )
}
