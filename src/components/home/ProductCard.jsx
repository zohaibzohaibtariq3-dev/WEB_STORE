import Stars from './Stars'

export default function ProductCard({ product }) {
  return (
    <article className="group cursor-pointer">
      <div className="aspect-square overflow-hidden rounded-[20px] bg-[#F0EEED]">
        <img
          src={product.image}
          alt={product.name}
          loading="lazy"
          className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
        />
      </div>
      <h3 className="mt-3 text-[15px] font-semibold leading-snug text-black lg:mt-4 lg:text-[18px]">{product.name}</h3>
      <div className="mt-1.5 flex items-center gap-2">
        <Stars rating={product.rating} />
        <span className="text-[13px] text-black">
          {product.rating.toFixed(1)}
          <span className="text-black/60">/5</span>
        </span>
      </div>
      <p className="mt-1 text-[20px] font-bold text-black lg:mt-1.5 lg:text-[22px]">${product.price}</p>
    </article>
  )
}
