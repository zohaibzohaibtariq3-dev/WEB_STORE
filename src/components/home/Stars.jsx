import { Star } from 'lucide-react'

/** Renders 5 stars with full / half / empty fill for a 0-5 rating. */
export default function Stars({ rating = 5, size = 18 }) {
  return (
    <div className="flex items-center gap-0.5" aria-label={`${rating} out of 5`}>
      {Array.from({ length: 5 }, (_, i) => {
        const fill = Math.max(0, Math.min(1, rating - i))
        return (
          <span key={i} className="relative inline-block" style={{ width: size, height: size }}>
            <Star size={size} className="absolute inset-0 text-[#d9d9d9]" fill="#d9d9d9" strokeWidth={0} />
            <span className="absolute inset-0 overflow-hidden" style={{ width: `${fill * 100}%` }}>
              <Star size={size} className="text-[#FFC633]" fill="#FFC633" strokeWidth={0} />
            </span>
          </span>
        )
      })}
    </div>
  )
}
