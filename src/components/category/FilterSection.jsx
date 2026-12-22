import { useState } from 'react'
import { ChevronUp } from 'lucide-react'

/** Collapsible block used inside the filter sidebar (Price, Colors, Size, Dress Style). */
export default function FilterSection({ title, children, defaultOpen = true, last = false }) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <div className={`py-5 lg:py-6 ${last ? '' : 'border-b border-black/10'}`}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center justify-between text-left"
      >
        <span className="text-[20px] font-bold text-black">{title}</span>
        <ChevronUp size={18} className={`text-black transition ${open ? '' : 'rotate-180'}`} />
      </button>
      {open && <div className="mt-5">{children}</div>}
    </div>
  )
}
