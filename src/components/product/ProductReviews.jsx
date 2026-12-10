import { useMemo, useState } from 'react'
import { ChevronDown, MoreHorizontal, SlidersHorizontal } from 'lucide-react'
import Stars from '../home/Stars'
import ReviewModal from '../notifications/ReviewModal'
import { moreProductReviews, productReviews } from '../../data/productData'

function ReviewCard({ review }) {
  return (
    <article className="rounded-[20px] border border-black/10 px-6 py-6 lg:px-8 lg:py-7">
      <div className="flex items-start justify-between">
        <Stars rating={review.rating} size={20} />
        {review.images && (
          <button type="button" aria-label="More options" className="cursor-pointer text-black/40">
            <MoreHorizontal size={20} />
          </button>
        )}
      </div>
      <h3 className="mt-3 text-[18px] font-bold text-black lg:text-[20px]">{review.name}</h3>
      <p className="mt-2 text-[14px] leading-relaxed text-black/60 lg:text-[16px]">&ldquo;{review.text}&rdquo;</p>
      {review.images && (
        <div className="mt-3 flex gap-2">
          {review.images.map((src, i) => (
            <img key={i} src={src} alt="" className="h-14 w-14 rounded-[8px] object-cover lg:h-16 lg:w-16" />
          ))}
        </div>
      )}
      <p className="mt-4 text-[13px] text-black/60 lg:text-[15px]">Posted on {review.date}</p>
    </article>
  )
}

const sorters = {
  latest: (list) => list,
  highest: (list) => [...list].sort((a, b) => b.rating - a.rating),
  lowest: (list) => [...list].sort((a, b) => a.rating - b.rating),
}

export default function ProductReviews({ productName, totalCount, onSubmitted }) {
  const [reviews, setReviews] = useState(productReviews)
  const [loadedMore, setLoadedMore] = useState(false)
  const [sort, setSort] = useState('latest')
  const [modalOpen, setModalOpen] = useState(false)

  const sorted = useMemo(() => sorters[sort](reviews), [reviews, sort])
  // Deal cards alternately into two columns (matches the design's masonry layout).
  const left = sorted.filter((_, i) => i % 2 === 0)
  const right = sorted.filter((_, i) => i % 2 === 1)

  const loadMore = () => {
    setReviews((prev) => [...prev, ...moreProductReviews])
    setLoadedMore(true)
  }

  const submit = ({ rating, text, images }) => {
    setReviews((prev) => [
      {
        id: Date.now(),
        name: 'You',
        rating,
        text: text || 'Great product!',
        date: new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }),
        images: images.length ? images.map((f) => URL.createObjectURL(f)) : undefined,
      },
      ...prev,
    ])
    setSort('latest')
    setModalOpen(false)
    onSubmitted?.()
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 lg:mt-8">
        <h2 className="whitespace-nowrap text-[20px] font-bold text-black lg:text-[24px]">
          All Reviews <span className="text-[14px] font-normal text-black/60 lg:text-[16px]">({totalCount + reviews.length - productReviews.length})</span>
        </h2>
        <div className="flex items-center gap-2 lg:gap-3">
          <button
            type="button"
            aria-label="Filter reviews"
            className="flex h-[40px] w-[40px] cursor-pointer items-center justify-center rounded-full bg-[#F0F0F0] lg:h-[48px] lg:w-[48px]"
          >
            <SlidersHorizontal size={18} />
          </button>
          <label className="relative hidden h-[40px] items-center sm:flex rounded-full bg-[#F0F0F0] lg:h-[48px]">
            <select
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              aria-label="Sort reviews"
              className="h-full cursor-pointer appearance-none rounded-full bg-transparent pl-5 pr-10 text-[14px] text-black outline-none lg:pl-6 lg:pr-12 lg:text-[16px]"
            >
              <option value="latest">Latest</option>
              <option value="highest">Highest rated</option>
              <option value="lowest">Lowest rated</option>
            </select>
            <ChevronDown size={16} className="pointer-events-none absolute right-4 lg:right-5" />
          </label>
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="h-[40px] cursor-pointer whitespace-nowrap rounded-full bg-black px-4 text-[13px] font-medium text-white transition hover:bg-black/80 lg:h-[48px] lg:px-7 lg:text-[16px]"
          >
            Write a Review
          </button>
        </div>
      </div>

      {/* Mobile: single column. md+: two independent columns */}
      <div className="mt-6 flex flex-col gap-4 md:hidden">
        {sorted.map((r) => (
          <ReviewCard key={r.id} review={r} />
        ))}
      </div>
      <div className="mt-6 hidden items-start gap-5 md:flex lg:mt-8">
        <div className="flex flex-1 flex-col gap-4 lg:gap-5">
          {left.map((r) => (
            <ReviewCard key={r.id} review={r} />
          ))}
        </div>
        <div className="flex flex-1 flex-col gap-4 lg:gap-5">
          {right.map((r) => (
            <ReviewCard key={r.id} review={r} />
          ))}
        </div>
      </div>

      {!loadedMore && (
        <div className="mt-8 flex justify-center lg:mt-9">
          <button
            type="button"
            onClick={loadMore}
            className="h-[46px] w-full cursor-pointer rounded-full border border-black/10 bg-white text-[14px] font-medium text-black transition hover:bg-black hover:text-white sm:w-[170px] lg:h-[52px] lg:w-[220px] lg:text-[16px]"
          >
            Load More Reviews
          </button>
        </div>
      )}

      <ReviewModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        sellerName={productName}
        onSubmit={submit}
      />
    </div>
  )
}
