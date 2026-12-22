import BrandLogo from '../common/BrandLogo'

/**
 * Reusable vertical stepper (logo + list of steps) used on multi-step flows
 * such as Forgot password. Steps before / at currentStep are highlighted.
 */
export default function StepsSidebar({ steps = [], currentStep = 0 }) {
  return (
    <div className="flex h-full flex-col px-10 pt-[72px]">
      <BrandLogo className="h-[58px] w-auto self-start" />

      <ol className="mt-[72px]">
        {steps.map((step, index) => {
          const Icon = step.icon
          const isReached = index <= currentStep
          const isLast = index === steps.length - 1

          return (
            <li
              key={step.title}
              className="relative flex gap-4 pb-[34px] last:pb-0"
              aria-current={index === currentStep ? 'step' : undefined}
            >
              {!isLast && (
                <span
                  aria-hidden="true"
                  className="absolute left-[19px] top-[46px] bottom-[6px] w-px bg-[#E5E7EB]"
                />
              )}

              <span
                className={`relative z-10 flex h-[40px] w-[40px] shrink-0 items-center justify-center rounded-full bg-white shadow-[0_2px_8px_rgba(16,24,40,0.08)] ${
                  isReached ? 'text-[#1F2937]' : 'text-[#B4B8C0]'
                }`}
              >
                <Icon size={16} strokeWidth={1.75} />
              </span>

              <div className="pt-[1px]">
                <p
                  className={`text-[14px] font-semibold leading-[1.3] ${
                    isReached ? 'text-[#1F2937]' : 'text-[#9CA3AF]'
                  }`}
                >
                  {step.title}
                </p>
                <p
                  className={`mt-0.5 text-[13px] leading-[1.35] ${
                    isReached ? 'text-[#4B5563]' : 'text-[#A8ADB5]'
                  }`}
                >
                  {step.description}
                </p>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
