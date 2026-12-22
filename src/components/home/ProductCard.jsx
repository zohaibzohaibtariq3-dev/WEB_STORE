import { useState } from 'react'
import { Link } from 'react-router-dom'
import Stars from './Stars'

export default function ProductCard({ product }) {
  const [imgError, setImgError] = useState(false)
  const rating = Number(product.rating ?? product.average_rating ?? 0)
  const price = Number(product.price ?? product.final_price ?? 0)
  const originalPrice = product.originalPrice ? Number(product.originalPrice) : null
  const discount = product.discount ? Number(product.discount) : 0

  return (
    <Link to={`/product/${product.id}`} className="group block cursor-pointer">
      <div className="relative aspect-square overflow-hidden rounded-[20px] bg-[#F0EEED]">
        {product.image && !imgError ? (
          <img
            src={product.image}
            alt={product.name}
            loading="lazy"
            onError={() => setImgError(true)}
            className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-[#F0EEED] px-4 text-center text-[13px] font-medium text-black/40">
            {product.name}
          </div>
        )}
      </div>
      <h3 className="mt-3 line-clamp-1 text-[15px] font-semibold leading-snug text-black lg:mt-4 lg:text-[18px]">
        {product.name}
      </h3>
      <div className="mt-1.5 flex items-center gap-2">
        <Stars rating={rating} />
        <span className="text-[13px] text-black">
          {rating.toFixed(1)}
          <span className="text-black/60">/5</span>
        </span>
      </div>
      <div className="mt-1 flex items-center gap-2 lg:mt-1.5">
        <p className="text-[20px] font-bold text-black lg:text-[22px]">${price.toFixed(2).replace(/\.00$/, '')}</p>
        {originalPrice && originalPrice > price && (
          <>
            <span className="text-[16px] font-bold text-black/40 line-through lg:text-[18px]">
              ${originalPrice.toFixed(2).replace(/\.00$/, '')}
            </span>
            {discount > 0 && (
              <span className="rounded-full bg-[#FF3333]/10 px-2.5 py-0.5 text-[11px] font-medium text-[#FF3333]">
                -{discount}%
              </span>
            )}
          </>
        )}
      </div>
    </Link>
  )
}
