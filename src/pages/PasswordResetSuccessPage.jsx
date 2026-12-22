import { Check } from 'lucide-react'
import { Link } from 'react-router-dom'
import ForgotPasswordLayout from '../components/auth/ForgotPasswordLayout'

export default function PasswordResetSuccessPage() {
  return (
    <ForgotPasswordLayout activeStep={4}>
      <div className="relative w-36 h-36 sm:w-44 sm:h-44 flex items-center justify-center mb-6">
        <div className="absolute inset-0 rounded-full border border-gray-100" />
        <div className="absolute inset-4 rounded-full border border-gray-100" />
        <div className="absolute inset-8 rounded-full border border-gray-100" />
        <div className="w-12 h-12 bg-white rounded-full flex items-center justify-center border border-[#cde5b0] z-10 shadow-sm">
          <div className="w-6 h-6 rounded-full bg-[#7ac143] flex items-center justify-center">
            <Check size={14} className="text-white" strokeWidth={3} />
          </div>
        </div>
      </div>

      <h1 className="text-[26px] sm:text-[28px] font-bold text-[#1a1a1a] leading-tight mb-2 text-center">
        Password reset successfully
      </h1>
      <p className="text-[14px] text-[#666666] mb-8 text-center">
        Your Afriva password has been updated. You can now log in with your new password.
      </p>

      <Link
        to="/login"
        className="w-full bg-[#7ac143] text-white font-bold rounded-md py-3 text-center hover:bg-[#68a837] transition-colors"
      >
        Back to log in
      </Link>
    </ForgotPasswordLayout>
  )
}
