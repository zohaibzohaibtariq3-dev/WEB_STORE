import { useState } from 'react'
import { Check, Heart, Minus, Plus } from 'lucide-react'
import Stars from '../home/Stars'
import { useWishlist } from '../../context/WishlistContext'
import { useToast } from '../../context/ToastContext'

export default function ProductInfo({ product, onAddToCart }) {
  const { isInWishlist, toggleItem } = useWishlist()
  const toast = useToast()
  const liked = isInWishlist(product.id)

  const colors = product.colors || []
  const sizes = (product.sizes || []).map((s, idx) =>
    typeof s === 'string' ? { id: null, label: s, key: `${s}-${idx}` } : { id: s.id ?? null, label: s.name ?? s.label ?? String(s), key: s.id ?? idx },
  )

  const [selectedColorId, setSelectedColorId] = useState(colors[0]?.id ?? null)
  const [selectedSize, setSelectedSize] = useState(sizes[0]?.label || '')
  const [qty, setQty] = useState(1)
  const [adding, setAdding] = useState(false)

  async function handleWishlistToggle() {
    try {
      const added = await toggleItem(product)
      toast.success(added ? 'Added to wishlist' : 'Removed from wishlist')
    } catch (err) {
      toast.error(err.message || 'Could not update wishlist')
    }
  }

  async function handleAdd() {
    if (adding) return
    const chosenColor = colors.find((c) => c.id === selectedColorId) || colors[0] || null
    const chosenSize = sizes.find((s) => s.label === selectedSize) || sizes[0] || null
    setAdding(true)
    try {
      await onAddToCart({
        colorId: chosenColor?.id ?? null,
        colorLabel: chosenColor?.label ?? 'Default',
        sizeId: chosenSize?.id ?? null,
        sizeLabel: chosenSize?.label ?? 'One Size',
        qty,
      })
    } finally {
      setAdding(false)
    }
  }

  const outOfStock = product.stock_quantity === 0 && (!product.variants || product.variants.length === 0)

  return (
    <div className="min-w-0 flex-1">
      <div className="flex items-center gap-3">
        <h1 className="text-[28px] font-bold leading-tight text-black lg:text-[36px]">{product.name}</h1>
        <button
          type="button"
          onClick={handleWishlistToggle}
          aria-label={liked ? 'Remove from wishlist' : 'Add to wishlist'}
          className="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#FDECEC] transition hover:scale-105 lg:h-10 lg:w-10"
        >
          <Heart size={18} className="text-[#FF3333]" fill={liked ? '#FF3333' : 'none'} />
        </button>
      </div>

      <div className="mt-3 flex items-center gap-3">
        <Stars rating={product.rating} size={22} />
        <span className="text-[14px]">
          {Number(product.rating || 0).toFixed(1)}
          <span className="text-black/60">/5</span>
        </span>
        {product.reviewCount > 0 && (
          <span className="text-[13px] text-black/50">({product.reviewCount} reviews)</span>
        )}
      </div>

      <div className="mt-3 flex items-center gap-3">
        <p className="text-[28px] font-bold">${Number(product.price || 0).toFixed(2)}</p>
        {product.originalPrice && product.originalPrice > product.price && (
          <>
            <span className="text-[22px] font-bold text-black/35 line-through">
              ${Number(product.originalPrice).toFixed(2)}
            </span>
            {product.discount > 0 && (
              <span className="rounded-full bg-[#FF3333]/10 px-3 py-1 text-[12px] font-semibold text-[#FF3333]">
                -{product.discount}%
              </span>
            )}
          </>
        )}
      </div>

      {product.description && (
        <p className="mt-4 text-[14px] leading-relaxed text-black/60 lg:text-[16px]">
          {product.description}
        </p>
      )}

      <hr className="my-5 border-black/10" />

      <p className="text-[14px] text-black/60">Select Colors</p>
      {colors.length ? (
        <div className="mt-4 flex items-center gap-3">
          {colors.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedColorId(c.id)}
              aria-label={c.label}
              title={c.label}
              style={{ backgroundColor: c.hex }}
              className="flex h-9 w-9 cursor-pointer items-center justify-center rounded-full border border-black/10 text-white"
            >
              {selectedColorId === c.id && <Check size={16} />}
            </button>
          ))}
        </div>
      ) : (
        <p className="mt-2 text-sm text-black/50">Standard color</p>
      )}

      <hr className="my-5 border-black/10" />

      <p className="text-[14px] text-black/60">Choose Size</p>
      {sizes.length ? (
        <div className="mt-4 flex flex-wrap gap-2">
          {sizes.map((s) => (
            <button
              key={s.key}
              type="button"
              onClick={() => setSelectedSize(s.label)}
              className={`cursor-pointer rounded-full px-5 py-2.5 text-sm transition ${
                selectedSize === s.label ? 'bg-[#7A0000] text-white' : 'bg-[#F0F0F0] text-black/60 hover:bg-black/10'
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
      ) : (
        <p className="mt-2 text-sm text-black/50">One Size</p>
      )}

      <hr className="my-5 border-black/10" />

      <div className="flex items-center gap-3 lg:gap-5">
        <div className="flex h-[48px] w-[110px] shrink-0 items-center justify-between rounded-full bg-[#F0F0F0] px-4">
          <button
            type="button"
            aria-label="Decrease quantity"
            onClick={() => setQty((q) => Math.max(1, q - 1))}
            className="cursor-pointer"
          >
            <Minus size={20} />
          </button>
          <span className="font-medium">{qty}</span>
          <button
            type="button"
            aria-label="Increase quantity"
            onClick={() => setQty((q) => q + 1)}
            className="cursor-pointer"
          >
            <Plus size={20} />
          </button>
        </div>
        <button
          type="button"
          disabled={adding || outOfStock}
          onClick={handleAdd}
          className="h-[48px] flex-1 cursor-pointer rounded-full bg-[#8CC63E] font-medium text-white transition hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {outOfStock ? 'Out of Stock' : adding ? 'Adding...' : 'Add to Cart'}
        </button>
      </div>
    </div>
  )
}
