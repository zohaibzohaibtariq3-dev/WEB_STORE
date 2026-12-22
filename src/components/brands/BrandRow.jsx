import { Link } from 'react-router-dom'
import ProductCard from '../home/ProductCard'

export default function BrandRow({ brand }) {
  return (
    <section aria-label={brand.name} className="mt-12 first:mt-0 lg:mt-[72px]">
      <div className="flex items-center justify-between gap-4">
        <h2 className={`text-[24px] font-bold leading-none text-black lg:text-[36px] ${brand.className || ''}`}>
          {brand.name}
        </h2>
        <Link
          to={`/category?brand=${encodeURIComponent(brand.slug || brand.name)}`}
          className="flex h-[40px] shrink-0 items-center rounded-full border border-black/10 bg-white px-6 text-[14px] font-medium text-black transition hover:bg-black hover:text-white lg:h-[52px] lg:w-[218px] lg:justify-center"
        >
          View All
        </Link>
      </div>

      {brand.products && brand.products.length > 0 ? (
        <div
          className="mt-5 flex snap-x gap-3.5 overflow-x-auto pb-1 [--gutter:16px] [scrollbar-width:none] lg:mt-6 lg:gap-5 lg:[--gutter:24px] [&::-webkit-scrollbar]:hidden"
          style={{
            marginRight: 'calc(-1 * (max(0px, (100vw - 1240px) / 2) + var(--gutter)))',
            paddingRight: 'calc(max(0px, (100vw - 1240px) / 2) + var(--gutter))',
          }}
        >
          {brand.products.map((p) => (
            <div
              key={p.id}
              className="w-[calc((100vw-46px)/2.2)] shrink-0 snap-start md:w-[calc((100vw-64px)/3.3)] lg:w-[calc((min(100vw,1240px)-108px)/4)]"
            >
              <ProductCard product={p} />
            </div>
          ))}
        </div>
      ) : (
        <p className="mt-4 text-[14px] text-black/50">No products listed under {brand.name} yet.</p>
      )}
    </section>
  )
}
