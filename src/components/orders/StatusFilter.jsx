import { useEffect, useRef, useState } from 'react'
import { ChevronDown } from 'lucide-react'

/** "Status  Active order ⌄" dropdown shown at the top right of the orders card. */
export default function StatusFilter({ value, options, onChange }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const current = options.find((o) => o.value === value) || options[0]

  useEffect(() => {
    const onDown = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [])

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="listbox"
        aria-expanded={open}
        className="flex cursor-pointer items-center gap-1 text-[12px] leading-[15px]"
      >
        <span className="text-[#868AA0]">Status</span>
        <span className="font-medium text-[#14151F]">{current.label}</span>
        <ChevronDown size={14} className={`text-[#868AA0] transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <ul
          role="listbox"
          className="absolute right-0 top-[calc(100%+8px)] z-10 min-w-[150px] overflow-hidden rounded-[6px] bg-white py-1 shadow-[0_4px_18px_rgba(0,0,0,0.12)]"
        >
          {options.map((o) => (
            <li key={o.value}>
              <button
                type="button"
                role="option"
                aria-selected={o.value === value}
                onClick={() => {
                  onChange(o.value)
                  setOpen(false)
                }}
                className={`block w-full cursor-pointer px-4 py-2 text-left text-[13px] hover:bg-[#F4FCE8] ${
                  o.value === value ? 'font-medium text-[#6BC40E]' : 'text-[#14151F]'
                }`}
              >
                {o.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
