import { heroCouple, stats } from '../../data/homeData'

function FourPointStar({ className }) {
  return (
    <svg viewBox="0 0 100 100" className={className} fill="currentColor" aria-hidden="true">
      <path d="M50 0C52 28 72 48 100 50C72 52 52 72 50 100C48 72 28 52 0 50C28 48 48 28 50 0Z" />
    </svg>
  )
}

// Mobile: first two stats share a row, the third sits centered below. Desktop: one row with dividers.
const statClasses = [
  'max-lg:w-1/2 lg:pr-6',
  'max-lg:w-1/2 border-l border-black/10 lg:px-6',
  'max-lg:w-full lg:border-l lg:border-black/10 lg:px-6',
]

export default function Hero() {
  return (
    <section className="bg-[#F2F0F1]">
      <div className="mx-auto grid max-w-[1240px] items-center gap-6 px-4 pt-10 lg:grid-cols-2 lg:px-6 lg:pt-0">
        <div className="pb-6 lg:py-16">
          <h1 className="text-[length:clamp(32px,10vw,40px)] font-extrabold uppercase leading-[1.02] tracking-tight text-black sm:text-[52px] lg:text-[64px]">
            Find clothes
            <br />
            that matches
            <br />
            your style
          </h1>
          <p className="mt-6 max-w-[480px] text-[13px] leading-relaxed text-black/60 lg:text-[14px]">
            Browse through our diverse range of meticulously crafted garments, designed to bring out
            your individuality and cater to your sense of style.
          </p>
          <a
            href="#new-arrivals"
            className="mt-7 flex h-[46px] w-full items-center lg:inline-flex lg:w-[170px] justify-center rounded-full bg-[#8DC63F] text-[14px] font-semibold text-white transition hover:brightness-95"
          >
            Shop Now
          </a>

          <div className="mt-8 flex flex-wrap items-center gap-y-5 lg:mt-10">
            {stats.map((s, i) => (
              <div
                key={s.label}
                className={`max-lg:text-center ${statClasses[i] ?? statClasses[1]}`}
              >
                <p className="text-[24px] font-bold leading-none text-black lg:text-[32px]">{s.value}</p>
                <p className="mt-1 text-[11px] text-black/60 lg:text-[12px]">{s.label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex max-h-[440px] justify-center self-end overflow-hidden sm:max-h-[520px] lg:max-h-none lg:justify-end lg:overflow-visible">
          <FourPointStar className="absolute right-2 top-6 z-20 h-[48px] w-[48px] sm:h-[64px] sm:w-[64px] text-black lg:right-0 lg:top-14 lg:h-[104px] lg:w-[104px]" />
          <FourPointStar className="absolute left-2 top-[42%] z-20 h-[24px] w-[24px] sm:h-[28px] sm:w-[28px] text-black lg:-left-6 lg:h-[44px] lg:w-[44px]" />
          <img
            src={heroCouple}
            alt="Models wearing black denim jackets"
            className="relative z-10 block h-auto w-full max-w-[400px] object-contain object-top sm:max-w-[420px] lg:h-[660px] lg:w-auto lg:max-w-none"
          />
        </div>
      </div>
    </section>
  )
}
