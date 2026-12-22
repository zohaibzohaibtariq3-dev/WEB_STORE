import { Link } from 'react-router-dom'
import ProductCard from './ProductCard'

export default function ProductSection({
  id,
  title,
  products = [],
  divider = false,
  loading = false,
  viewAllTo = '/category',
  emptyMessage = 'No products available yet.',
}) {
  return (
    <section id={id} className="mx-auto max-w-[1240px] px-4 py-10 lg:px-6 lg:py-16">
      <h2 className="text-center text-[32px] font-extrabold uppercase leading-none text-black lg:text-[48px]">
        {title}
      </h2>

      {loading ? (
        <div className="mt-8 grid grid-cols-2 gap-4 md:mt-10 md:grid-cols-4 lg:mt-14 lg:gap-5">
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="animate-pulse">
              <div className="aspect-square rounded-[20px] bg-black/5" />
              <div className="mt-4 h-5 w-3/4 rounded bg-black/5" />
              <div className="mt-2 h-4 w-1/2 rounded bg-black/5" />
              <div className="mt-2 h-6 w-1/3 rounded bg-black/5" />
            </div>
          ))}
        </div>
      ) : products.length === 0 ? (
        <p className="mt-8 text-center text-[14px] text-black/50">{emptyMessage}</p>
      ) : (
        <div className="-mx-4 mt-8 flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-px-4 px-4 pb-1 [scrollbar-width:none] md:mx-0 md:mt-10 md:grid md:grid-cols-4 md:gap-4 md:overflow-visible md:px-0 lg:mt-14 lg:gap-5 [&::-webkit-scrollbar]:hidden">
          {products.map((p) => (
            <div key={p.id} className="w-[56%] max-w-[240px] shrink-0 snap-start md:w-auto md:max-w-none">
              <ProductCard product={p} />
            </div>
          ))}
        </div>
      )}

      <div className="mt-8 flex justify-center lg:mt-10">
        <Link
          to={viewAllTo}
          className="flex h-[46px] w-full items-center justify-center rounded-full border border-black/10 bg-white text-[14px] font-medium text-black transition hover:bg-black hover:text-white md:w-[170px]"
        >
          View All
        </Link>
      </div>
      {divider && <hr className="mt-10 border-black/10 lg:mt-16" />}
    </section>
  )
}
