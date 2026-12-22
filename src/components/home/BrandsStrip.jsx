import { Link } from 'react-router-dom'
import { brands as staticBrands } from '../../data/homeData'

export default function BrandsStrip({ brands }) {
  const items = brands && brands.length > 0 ? brands : staticBrands
  return (
    <section id="brands" className="bg-[#7A0000]">
      <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-center gap-x-10 gap-y-4 px-4 py-9 lg:justify-between lg:px-6">
        {items.map((b) => (
          <Link
            key={b.id || b.name}
            to={b.slug ? `/category?brand=${encodeURIComponent(b.slug)}` : '/brands'}
            className={`text-[24px] leading-none text-white transition hover:opacity-80 lg:text-[32px] ${b.className || 'font-bold tracking-wide'}`}
          >
            {b.name}
          </Link>
        ))}
      </div>
    </section>
  )
}
