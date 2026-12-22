import BrandLogo from '../common/BrandLogo'
import StepsSidebar from './StepsSidebar'

/**
 * Reusable layout: left stepper sidebar + centered content area.
 * On small screens the sidebar is hidden and the logo shows above the content.
 */
export default function StepsLayout({ steps, currentStep = 0, children }) {
  return (
    <main className="min-h-screen w-full bg-white md:flex">
      <aside className="hidden bg-[#F9FAFB] md:block md:w-[300px] lg:w-[31%] lg:max-w-[444px] shrink-0">
        <StepsSidebar steps={steps} currentStep={currentStep} />
      </aside>

      <section className="flex min-h-screen flex-1 flex-col items-center justify-center overflow-x-clip px-6 py-10">
        <div className="mb-8 md:hidden">
          <BrandLogo className="h-[48px] w-auto" />
        </div>

        <div className="w-full max-w-[360px]">{children}</div>
      </section>
    </main>
  )
}
