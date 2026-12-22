import { ArrowLeft, ArrowRight } from 'lucide-react'

/** Builds [1, 2, 3, '…', 8, 9, 10] style page lists. */
function getPages(page, total, compact) {
  if (total <= (compact ? 5 : 7)) return Array.from({ length: total }, (_, i) => i + 1)
  const set = compact
    ? new Set([1, 2, total - 1, total, page])
    : new Set([1, 2, 3, total - 2, total - 1, total, page - 1, page, page + 1])
  const pages = [...set].filter((p) => p >= 1 && p <= total).sort((a, b) => a - b)
  const out = []
  pages.forEach((p, i) => {
    if (i > 0 && p - pages[i - 1] > 1) out.push('…')
    out.push(p)
  })
  return out
}

export default function Pagination({ page, totalPages, onChange, compact = false }) {
  if (totalPages <= 1) return null
  const navBtn =
    'flex h-9 shrink-0 cursor-pointer items-center gap-2 rounded-lg border border-black/10 bg-white px-2.5 text-[13px] font-medium text-black transition hover:bg-[#F0F0F0] disabled:cursor-not-allowed disabled:opacity-60 sm:px-3 sm:text-[14px]'

  return (
    <nav aria-label="Pagination" className="flex items-center justify-between gap-2">
      <button type="button" onClick={() => onChange(page - 1)} disabled={page === 1} className={navBtn}>
        <ArrowLeft size={18} />
        <span>Previous</span>
      </button>

      <ul className="flex items-center gap-0.5">
        {getPages(page, totalPages, compact).map((p, i) =>
          p === '…' ? (
            <li key={`gap-${i}`} className="flex h-9 w-7 items-center justify-center text-[14px] text-black/50 sm:h-10 sm:w-8">…</li>
          ) : (
            <li key={p}>
              <button
                type="button"
                onClick={() => onChange(p)}
                aria-current={p === page ? 'page' : undefined}
                className={`flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg text-[13px] font-medium transition sm:h-10 sm:w-10 sm:text-[14px] ${
                  p === page ? 'bg-black/[0.06] text-black' : 'text-black/50 hover:text-black'
                }`}
              >
                {p}
              </button>
            </li>
          ),
        )}
      </ul>

      <button type="button" onClick={() => onChange(page + 1)} disabled={page === totalPages} className={navBtn}>
        <span>Next</span>
        <ArrowRight size={18} />
      </button>
    </nav>
  )
}
