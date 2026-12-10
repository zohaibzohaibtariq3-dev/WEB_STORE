import { brands } from '../../data/homeData'

export default function BrandsStrip() {
  return (
    <section id="brands" className="bg-[#7A0000]">
      <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-center gap-x-10 gap-y-4 px-4 py-9 lg:justify-between lg:px-6">
        {brands.map((b) => (
          <span
            key={b.name}
            className={`text-[24px] leading-none text-white lg:text-[32px] ${b.className}`}
          >
            {b.name}
          </span>
        ))}
      </div>
    </section>
  )
}
