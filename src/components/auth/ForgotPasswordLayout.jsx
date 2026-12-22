import { CheckCircle, Lock, Mail, User } from 'lucide-react'
import { Link } from 'react-router-dom'

const STEPS = [
  {
    id: 1,
    title: 'Your details',
    subtitle: 'Enter your account email.',
    icon: User,
  },
  {
    id: 2,
    title: 'Verify OTP',
    subtitle: 'Enter the 6-digit code sent to Gmail.',
    icon: Mail,
  },
  {
    id: 3,
    title: 'Choose a password',
    subtitle: 'Set a strong new password.',
    icon: Lock,
  },
  {
    id: 4,
    title: 'Successfully',
    subtitle: 'Return to log in to your account.',
    icon: CheckCircle,
  },
]

export default function ForgotPasswordLayout({ activeStep, children }) {
  return (
    <main className="min-h-screen bg-[#e5e5e5] px-4 py-6 flex flex-col items-center justify-center">
      <section className="w-full max-w-[1280px] bg-white rounded-[24px] overflow-hidden shadow-xl flex flex-col lg:flex-row min-h-[680px]">
        {/* Left Sidebar Steps */}
        <aside className="hidden lg:flex lg:w-[310px] bg-[#f9fafb] p-10 flex-col border-r border-gray-100">
          <Link to="/" className="mb-12 inline-block">
            <img
              src="/images/afriva-logo.webp"
              alt="Afriva Logo"
              className="h-auto w-[110px] object-contain"
            />
          </Link>

          <div className="flex flex-col space-y-8 relative">
            {STEPS.map((step) => {
              const Icon = step.icon
              const isActive = step.id === activeStep
              const isDone = step.id < activeStep
              return (
                <div
                  key={step.id}
                  className={`flex items-start relative z-10 ${
                    isActive ? '' : isDone ? 'opacity-80' : 'opacity-55'
                  }`}
                >
                  <div
                    className={`w-8 h-8 rounded-full bg-white border flex items-center justify-center mr-4 shrink-0 ${
                      isActive
                        ? 'border-[#7ac143] text-[#7ac143] shadow-sm'
                        : isDone
                          ? 'border-[#7ac143]/60 text-[#7ac143]'
                          : 'border-gray-300 text-gray-400'
                    }`}
                  >
                    <Icon size={16} />
                  </div>
                  <div>
                    <h3
                      className={`text-[13px] font-bold ${
                        isActive ? 'text-[#1a1a1a]' : 'text-[#666666]'
                      }`}
                    >
                      {step.title}
                    </h3>
                    <p className="text-[11px] text-[#888888] mt-1">{step.subtitle}</p>
                  </div>
                </div>
              )
            })}
            <div className="absolute left-[15px] top-8 bottom-8 w-[2px] bg-gray-200 -z-0" />
          </div>
        </aside>

        {/* Mobile Header */}
        <div className="flex items-center justify-between border-b border-gray-100 px-6 py-4 lg:hidden">
          <Link to="/">
            <img
              src="/images/afriva-logo.webp"
              alt="Afriva Logo"
              className="h-auto w-[90px] object-contain"
            />
          </Link>
          <span className="text-xs font-medium text-[#666666]">
            Step {activeStep} of 4
          </span>
        </div>

        {/* Right Content */}
        <div className="flex-1 p-6 sm:p-12 lg:p-16 flex flex-col justify-center items-center relative">
          <div className="w-full max-w-[420px] flex flex-col items-center">
            {children}

            {/* Pagination Dots */}
            <div className="flex justify-center space-x-2 mt-12">
              {STEPS.map((step) => (
                <span
                  key={step.id}
                  className={`w-2 h-2 rounded-full ${
                    step.id === activeStep ? 'bg-[#7ac143]' : 'bg-gray-200'
                  }`}
                />
              ))}
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
