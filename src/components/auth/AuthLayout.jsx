import { Link } from 'react-router-dom'
import { AUTH_SHOWCASE_SLIDES } from '../../data/authSlides'
import BrandLogo from '../common/BrandLogo'
import AuthShowcaseSlider from './AuthShowcaseSlider'

/**
 * Reusable split-screen layout for Afriva authentication pages (Login, Create Account, etc.).
 */
export default function AuthLayout({
  title,
  subtitle,
  footerText,
  footerLinkLabel,
  footerLinkTo,
  slides = AUTH_SHOWCASE_SLIDES,
  initialSlideIndex = 0,
  children,
}) {
  return (
    <main className="min-h-screen w-full bg-white md:grid md:grid-cols-2 lg:grid-cols-[46.5%_53.5%]">
      {/* Left Column: Brand, Header & Form */}
      <section className="flex min-h-screen items-center justify-center px-6 py-10 sm:px-10 md:justify-start md:px-10 lg:pl-[64px] lg:pr-[64px] xl:pr-[92px]">
        <div className="w-full max-w-[514px] lg:-mt-4">
          <div className="mb-10">
            <BrandLogo className="h-[58px] w-auto" />
          </div>

          {title && (
            <>
              <header>
                <h1 className="text-[30px] font-bold tracking-[-0.02em] text-[#0D0D0D] leading-[1.2]">
                  {title}
                </h1>
                {subtitle && (
                  <p className="mt-2 text-[15px] font-normal text-[#7A7A7A] leading-[1.45]">
                    {subtitle}
                  </p>
                )}
              </header>

              <hr className="mt-5 mb-6 border-0 border-t border-[#ECECEC]" />
            </>
          )}

          {children}

          {footerText && footerLinkLabel && footerLinkTo && (
            <p className="mt-9 text-center text-[13px] text-[#6B7280]">
              {footerText}{' '}
              <Link
                to={footerLinkTo}
                className="font-medium text-[#5A7890] hover:text-[#445F74] transition-colors"
              >
                {footerLinkLabel}
              </Link>
            </p>
          )}
        </div>
      </section>

      {/* Right Column: Showcase Image Card (Tablet & Desktop) */}
      <aside className="hidden md:block md:h-screen md:p-5 lg:py-7 lg:pr-7 lg:pl-0">
        <AuthShowcaseSlider
          key={initialSlideIndex}
          slides={slides}
          initialIndex={initialSlideIndex}
        />
      </aside>
    </main>
  )
}
