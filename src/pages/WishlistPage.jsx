import { useState } from 'react'
import { Heart } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import ProductCard from '../components/home/ProductCard'
import EmptyWishlist from '../components/wishlist/EmptyWishlist'
import { useWishlist } from '../context/WishlistContext'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'

export default function WishlistPage() {
  const { items, count, loading, removeItem, clearWishlist } = useWishlist()
  const { addItem } = useCart()
  const toast = useToast()
  const [moving, setMoving] = useState(false)

  async function moveAllToBag() {
    if (moving || items.length === 0) return
    setMoving(true)
    try {
      for (const item of items) {
        await addItem({
          productId: item.id,
          id: item.id,
          name: item.name,
          image: item.image,
          price: item.price,
          size: 'One Size',
          color: 'Default',
        }, 1)
      }
      await clearWishlist()
      toast.success('All items moved to your bag')
    } catch (err) {
      toast.error(err.message || 'Could not move all items to bag')
    } finally {
      setMoving(false)
    }
  }

  async function handleRemove(id) {
    try {
      await removeItem(id)
      toast.success('Removed from wishlist')
    } catch (err) {
      toast.error(err.message || 'Could not remove item')
    }
  }

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-12 pt-6 lg:px-6 lg:pb-20 lg:pt-9">
        <div className="flex items-center justify-between gap-4">
          <h1 className="flex items-baseline gap-2.5 text-[32px] font-bold leading-none text-black lg:text-[40px]">
            Wishlist
            {count > 0 && <span className="text-[16px] font-normal text-black/60">({count})</span>}
          </h1>
          {count > 0 && (
            <button
              type="button"
              disabled={moving}
              onClick={moveAllToBag}
              className="h-[42px] shrink-0 cursor-pointer rounded-full border border-black/60 bg-white px-5 text-[14px] font-medium text-black transition hover:bg-black hover:text-white disabled:opacity-60 sm:h-[48px] sm:w-[223px] sm:text-[16px]"
            >
              {moving ? 'Moving...' : 'Move All To Bag'}
            </button>
          )}
        </div>

        {loading && count === 0 ? (
          <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-4">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="aspect-square animate-pulse rounded-[20px] bg-black/5" />
            ))}
          </div>
        ) : count === 0 ? (
          <EmptyWishlist />
        ) : (
          <div className="mt-6 grid grid-cols-2 gap-x-3.5 gap-y-7 md:grid-cols-3 lg:mt-10 lg:grid-cols-4 lg:gap-x-5 lg:gap-y-9">
            {items.map((item) => (
              <div key={item.id} className="relative">
                <ProductCard product={item} />
                <button
                  type="button"
                  onClick={() => handleRemove(item.id)}
                  aria-label={`Remove ${item.name} from wishlist`}
                  className="absolute right-2.5 top-2.5 z-10 flex h-[30px] w-[30px] cursor-pointer items-center justify-center rounded-full bg-white/80 transition hover:scale-110 lg:right-[15px] lg:top-[15px]"
                >
                  <Heart size={17} className="text-[#FF3333]" fill="#FF3333" strokeWidth={0} />
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
      <Footer />
    </div>
  )
}
