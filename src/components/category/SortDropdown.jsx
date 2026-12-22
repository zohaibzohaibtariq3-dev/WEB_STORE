import { useEffect, useRef, useState } from 'react'
import { ChevronDown } from 'lucide-react'

export default function SortDropdown({ options, value, onChange }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const current = options.find((o) => o.id === value) ?? options[0]

  useEffect(() => {
    const onClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="listbox"
        aria-expanded={open}
        className="flex cursor-pointer items-center gap-1 text-[16px] text-black/60"
      >
        Sort by: <span className="font-medium text-black">{current.label}</span>
        <ChevronDown size={16} className={`text-black transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <ul
          role="listbox"
          className="absolute right-0 top-[calc(100%+8px)] z-30 w-[190px] rounded-lg bg-white p-2 shadow-[0_4px_20px_rgba(0,0,0,0.12)]"
        >
          {options.map((o) => (
            <li key={o.id}>
              <button
                type="button"
                role="option"
                aria-selected={o.id === value}
                onClick={() => {
                  onChange(o.id)
                  setOpen(false)
                }}
                className={`block w-full cursor-pointer rounded-md px-3 py-2 text-left text-[13px] transition hover:bg-[#F0F0F0] ${
                  o.id === value ? 'font-medium text-black' : 'text-black/70'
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
