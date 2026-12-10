import { useState } from 'react'
import { Check, Heart, Minus, Plus } from 'lucide-react'
import Stars from '../home/Stars'

export default function ProductInfo({ product, onAddToCart }) {
  const [liked, setLiked] = useState(true)
  const [color, setColor] = useState(product.colors[0].id)
  const [size, setSize] = useState(product.defaultSize)
  const [qty, setQty] = useState(1)

  return (
    <div className="min-w-0 flex-1">
      <div className="flex items-center gap-3">
        <h1 className="text-[28px] font-bold leading-tight text-black lg:text-[36px]">{product.name}</h1>
        <button
          type="button"
          onClick={() => setLiked((v) => !v)}
          aria-label={liked ? 'Remove from wishlist' : 'Add to wishlist'}
          aria-pressed={liked}
          className="hidden h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#FDECEC] sm:flex lg:h-10 lg:w-10"
        >
          <Heart size={18} className="text-[#FF3333]" fill={liked ? '#FF3333' : 'none'} />
        </button>
      </div>

      <div className="mt-3 flex items-start justify-between gap-4 lg:mt-3.5">
        <div>
          <div className="flex items-center gap-3">
            <Stars rating={product.rating} size={22} />
            <span className="text-[14px] text-black">
              {product.rating.toFixed(1)}
              <span className="text-black/60">/5</span>
            </span>
          </div>
          <p className="mt-3 text-[28px] font-bold leading-none text-black lg:mt-4 lg:text-[32px]">${product.price}</p>
        </div>
      </div>

      <p className="mt-4 text-[14px] leading-relaxed text-black/60 lg:mt-5 lg:text-[16px]">{product.description}</p>

      <hr className="my-5 border-black/10 lg:my-6" />

      <p className="text-[14px] text-black/60 lg:text-[16px]">Select Colors</p>
      <div className="mt-4 flex items-center gap-3 lg:gap-4">
        {product.colors.map((c) => (
          <button
            key={c.id}
            type="button"
            onClick={() => setColor(c.id)}
            aria-label={c.label}
            aria-pressed={color === c.id}
            style={{ backgroundColor: c.hex }}
            className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-white lg:h-[37px] lg:w-[37px]"
          >
            {color === c.id && <Check size={16} strokeWidth={2.5} />}
          </button>
        ))}
      </div>

      <hr className="my-5 border-black/10 lg:my-6" />

      <p className="text-[14px] text-black/60 lg:text-[16px]">Choose Size</p>
      <div className="mt-4 flex gap-2 overflow-x-auto [scrollbar-width:none] sm:flex-wrap lg:gap-3 [&::-webkit-scrollbar]:hidden">
        {product.sizes.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setSize(s)}
            aria-pressed={size === s}
            className={`shrink-0 cursor-pointer rounded-full px-4 py-2.5 text-[13px] transition sm:px-5 sm:text-[14px] lg:px-6 lg:py-3 lg:text-[16px] ${
              size === s ? 'bg-[#7A0000] text-white' : 'bg-[#F0F0F0] text-black/60 hover:bg-black/10'
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      <hr className="my-5 border-black/10 lg:my-6" />

      <div className="flex items-center gap-3 lg:gap-5">
        <div className="flex h-[48px] w-[110px] shrink-0 items-center justify-between rounded-full bg-[#F0F0F0] px-4 lg:h-[52px] lg:w-[170px] lg:px-5">
          <button
            type="button"
            aria-label="Decrease quantity"
            onClick={() => setQty((q) => Math.max(1, q - 1))}
            className="cursor-pointer text-black"
          >
            <Minus size={20} />
          </button>
          <span className="text-[14px] font-medium text-black lg:text-[16px]">{qty}</span>
          <button
            type="button"
            aria-label="Increase quantity"
            onClick={() => setQty((q) => q + 1)}
            className="cursor-pointer text-black"
          >
            <Plus size={20} />
          </button>
        </div>
        <button
          type="button"
          onClick={() => onAddToCart({ color, size, qty })}
          className="h-[48px] flex-1 cursor-pointer rounded-full bg-[#8CC63E] text-[14px] font-medium text-white transition hover:brightness-95 lg:h-[52px] lg:text-[16px]"
        >
          Add to Cart
        </button>
      </div>
    </div>
  )
}
