import ProductCard from './ProductCard'

export default function ProductSection({ id, title, products, divider = false }) {
  return (
    <section id={id} className="mx-auto max-w-[1240px] px-4 py-10 lg:px-6 lg:py-16">
      <h2 className="text-center text-[32px] font-extrabold uppercase leading-none text-black lg:text-[48px]">
        {title}
      </h2>
      {/* Mobile: swipeable row (edge-to-edge). md+: regular grid. */}
      <div className="-mx-4 mt-8 flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-px-4 px-4 pb-1 [scrollbar-width:none] md:mx-0 md:mt-10 md:grid md:grid-cols-4 md:gap-4 md:overflow-visible md:px-0 lg:mt-14 lg:gap-5 [&::-webkit-scrollbar]:hidden">
        {products.map((p) => (
          <div key={p.id} className="w-[56%] max-w-[240px] shrink-0 snap-start md:w-auto md:max-w-none">
            <ProductCard product={p} />
          </div>
        ))}
      </div>
      <div className="mt-8 flex justify-center lg:mt-10">
        <button
          type="button"
          className="h-[46px] w-full rounded-full md:w-[170px] border border-black/10 bg-white text-[14px] font-medium text-black transition hover:bg-black hover:text-white"
        >
          View All
        </button>
      </div>
      {divider && <hr className="mt-10 border-black/10 lg:mt-16" />}
    </section>
  )
}
