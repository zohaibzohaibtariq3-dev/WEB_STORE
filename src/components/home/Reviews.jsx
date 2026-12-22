import { useRef } from 'react'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { reviews as fallbackReviews } from '../../data/homeData'
import Stars from './Stars'

export default function Reviews({ reviews }) {
  const trackRef = useRef(null)
  const items = reviews && reviews.length > 0
    ? reviews.map((r) => ({
        id: r.id,
        name: r.reviewer_name || 'Verified Customer',
        rating: Number(r.rating || 5),
        text: r.body || r.comment || r.title || 'Great quality and fit!',
      }))
    : fallbackReviews

  const scroll = (dir) => {
    const el = trackRef.current
    if (!el) return
    const card = el.firstElementChild
    const step = card ? card.getBoundingClientRect().width + 20 : 420
    el.scrollBy({ left: dir * step, behavior: 'smooth' })
  }

  return (
    <section className="mx-auto max-w-[1240px] px-4 py-12 lg:px-6 lg:py-20">
      <div className="flex items-end justify-between gap-4">
        <h2 className="text-[32px] font-extrabold uppercase leading-none text-black lg:text-[48px]">
          Our happy customers
        </h2>
        <div className="flex gap-4">
          <button type="button" onClick={() => scroll(-1)} aria-label="Previous" className="cursor-pointer transition hover:opacity-60">
            <ArrowLeft size={24} />
          </button>
          <button type="button" onClick={() => scroll(1)} aria-label="Next" className="cursor-pointer transition hover:opacity-60">
            <ArrowRight size={24} />
          </button>
        </div>
      </div>

      <div
        ref={trackRef}
        className="mt-8 flex snap-x snap-mandatory gap-5 overflow-x-auto pb-2 [scrollbar-width:none] lg:mt-10 [&::-webkit-scrollbar]:hidden"
      >
        {items.map((r) => (
          <article
            key={r.id}
            className="min-w-full flex-1 snap-start rounded-[20px] border border-black/10 p-6 sm:min-w-[340px] sm:max-w-[400px] lg:min-w-[390px] lg:px-8 lg:py-7"
          >
            <Stars rating={r.rating ?? 5} size={20} />
            <h3 className="mt-4 text-[18px] font-bold text-black">{r.name}</h3>
            <p className="mt-2 text-[14px] leading-relaxed text-black/60">“{r.text}”</p>
          </article>
        ))}
      </div>
    </section>
  )
}
