import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'

function BasketHeartIcon() {
  return (
    <svg viewBox="0 0 170 136" className="h-[110px] w-auto sm:h-[136px]" fill="none" aria-hidden="true">
      {/* handles */}
      <path d="M58 4 36 24" stroke="currentColor" strokeWidth="9" strokeLinecap="round" />
      <path d="M112 4l22 20" stroke="currentColor" strokeWidth="9" strokeLinecap="round" />
      {/* rim */}
      <rect x="2" y="34" width="166" height="25" rx="12.5" fill="currentColor" />
      {/* basket body */}
      <path d="M14 66h142l-11 54a19 19 0 0 1-18.6 15H43.6A19 19 0 0 1 25 120L14 66Z" fill="currentColor" />
      {/* heart */}
      <path
        d="M85 116s-17-10.3-17-22a9.6 9.6 0 0 1 17-6.2A9.6 9.6 0 0 1 102 94c0 11.7-17 22-17 22Z"
        fill="#fff"
      />
    </svg>
  )
}

export default function EmptyWishlist() {
  return (
    <div className="flex flex-col items-center px-2 pb-6 pt-12 text-center lg:pt-[72px]">
      <span className="text-black">
        <BasketHeartIcon />
      </span>
      <h2 className="mt-10 text-[22px] font-bold text-black sm:text-[28px]">Your Wishlist is Empty!</h2>
      <p className="mt-4 max-w-[640px] text-[15px] leading-[1.6] text-[#5F6C7B] sm:text-[20px] sm:leading-[1.45]">
        No favorites yet? Start exploring and find something you love! 🌟
        <br />
        Add some sparkle now! 🚀
      </p>
      <Link
        to="/category/casual"
        className="mt-10 flex h-[54px] w-full max-w-[615px] items-center justify-center gap-3 rounded-full bg-[#8CC63E] text-[15px] font-medium text-white transition hover:brightness-95 sm:h-[60px] sm:text-[16px]"
      >
        Shop Now
        <ArrowRight size={22} />
      </Link>
    </div>
  )
}
