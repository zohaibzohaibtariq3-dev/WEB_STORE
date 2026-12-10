import ProductCard from '../home/ProductCard'

export default function RelatedProducts({ products }) {
  return (
    <section className="mt-12 lg:mt-20">
      <h2 className="text-center text-[28px] font-extrabold leading-none text-black lg:text-[48px]">
        You might also like
      </h2>
      <div className="-mx-4 mt-8 flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-px-4 px-4 pb-1 [scrollbar-width:none] md:mx-0 md:mt-10 md:grid md:grid-cols-4 md:gap-4 md:overflow-visible md:px-0 lg:mt-14 lg:gap-5 [&::-webkit-scrollbar]:hidden">
        {products.map((p) => (
          <div key={p.id} className="w-[56%] max-w-[240px] shrink-0 snap-start md:w-auto md:max-w-none">
            <ProductCard product={p} />
          </div>
        ))}
      </div>
    </section>
  )
}
