import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, SlidersHorizontal } from 'lucide-react'
import Stars from '../home/Stars'
import ReviewModal from '../notifications/ReviewModal'
import { engagementApi } from '../../api/engagementApi'
import { resolveMediaUrl } from '../../api/client'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'

function ReviewCard({ review }) {
  return (
    <article className="rounded-[20px] border border-black/10 px-6 py-6 lg:px-8 lg:py-7">
      <div className="flex items-start justify-between">
        <Stars rating={review.rating} size={20} />
      </div>
      <h3 className="mt-3 text-[18px] font-bold text-black lg:text-[20px]">{review.name}</h3>
      <p className="mt-2 text-[14px] leading-relaxed text-black/60 lg:text-[16px]">&ldquo;{review.text}&rdquo;</p>
      {review.images && review.images.length > 0 && (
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

function mapReview(r) {
  return {
    id: r.id,
    name: r.reviewer_name || 'Verified Customer',
    rating: Number(r.rating || 5),
    text: r.body || r.title || 'Great product!',
    date: r.created_at
      ? new Date(r.created_at).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })
      : '',
    images: (r.images || []).map((img) => resolveMediaUrl(img.url || img)).filter(Boolean),
  }
}

export default function ProductReviews({ productId, productName, totalCount = 0, onSubmitted }) {
  const { isAuthenticated } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [reviews, setReviews] = useState([])
  const [total, setTotal] = useState(totalCount)
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [loading, setLoading] = useState(true)
  const [sort, setSort] = useState('latest')
  const [modalOpen, setModalOpen] = useState(false)

  useEffect(() => {
    if (!productId) {
      setLoading(false)
      return
    }
    let active = true
    setLoading(true)
    engagementApi
      .getProductReviews(productId, { page: 1, page_size: 6 })
      .then((res) => {
        if (!active) return
        setReviews((res.items || []).map(mapReview))
        setTotal(Number(res.total || 0))
        setPage(1)
        setPages(Number(res.pages || 1))
      })
      .catch(() => {
        if (active) setReviews([])
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [productId])

  const sorted = useMemo(() => sorters[sort](reviews), [reviews, sort])
  const left = sorted.filter((_, i) => i % 2 === 0)
  const right = sorted.filter((_, i) => i % 2 === 1)

  async function loadMore() {
    if (!productId || page >= pages) return
    const nextPage = page + 1
    try {
      const res = await engagementApi.getProductReviews(productId, { page: nextPage, page_size: 6 })
      setReviews((prev) => [...prev, ...(res.items || []).map(mapReview)])
      setPage(nextPage)
      setPages(Number(res.pages || 1))
    } catch (err) {
      toast.error(err.message || 'Could not load more reviews')
    }
  }

  async function submit({ rating, text }) {
    if (!isAuthenticated) {
      toast.error('Please log in to write a review.')
      navigate('/login')
      return
    }
    try {
      const created = await engagementApi.createReview({
        product_id: productId,
        rating,
        body: text || 'Great product!',
      })
      setReviews((prev) => [mapReview(created), ...prev])
      setTotal((t) => t + 1)
      setSort('latest')
      setModalOpen(false)
      onSubmitted?.()
    } catch (err) {
      toast.error(err.message || 'Could not submit review')
    }
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 lg:mt-8">
        <h2 className="whitespace-nowrap text-[20px] font-bold text-black lg:text-[24px]">
          All Reviews <span className="text-[14px] font-normal text-black/60 lg:text-[16px]">({total})</span>
        </h2>
        <div className="flex items-center gap-2 lg:gap-3">
          <button
            type="button"
            aria-label="Filter reviews"
            onClick={() => setSort((s) => (s === 'latest' ? 'highest' : 'latest'))}
            className="flex h-[40px] w-[40px] cursor-pointer items-center justify-center rounded-full bg-[#F0F0F0] lg:h-[48px] lg:w-[48px]"
          >
            <SlidersHorizontal size={18} />
          </button>
          <label className="relative hidden h-[40px] items-center rounded-full bg-[#F0F0F0] sm:flex lg:h-[48px]">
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
            onClick={() => {
              if (!isAuthenticated) {
                toast.error('Please log in to write a review.')
                navigate('/login')
                return
              }
              setModalOpen(true)
            }}
            className="h-[40px] cursor-pointer whitespace-nowrap rounded-full bg-black px-4 text-[13px] font-medium text-white transition hover:bg-black/80 lg:h-[48px] lg:px-7 lg:text-[16px]"
          >
            Write a Review
          </button>
        </div>
      </div>

      {loading ? (
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {[0, 1].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-[20px] bg-black/5" />
          ))}
        </div>
      ) : sorted.length === 0 ? (
        <p className="mt-8 rounded-[20px] border border-black/10 p-8 text-center text-[14px] text-black/50">
          No reviews yet for {productName}. Be the first to share your experience!
        </p>
      ) : (
        <>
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
        </>
      )}

      {page < pages && (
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
