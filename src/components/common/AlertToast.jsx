import { useEffect } from 'react'
import { Check, X } from 'lucide-react'

/**
 * Top-center success alert ("Alert on top" in the design). Auto-dismisses.
 */
export default function AlertToast({ open, message, onClose, duration = 4000 }) {
  useEffect(() => {
    if (!open) return undefined
    const id = setTimeout(onClose, duration)
    return () => clearTimeout(id)
  }, [open, duration, onClose])

  if (!open) return null

  return (
    <div
      role="status"
      aria-live="polite"
      style={{ animation: 'toast-in 220ms ease-out both' }}
      className="fixed left-1/2 top-4 z-[60] flex w-[calc(100%-32px)] max-w-[380px] items-center gap-3 rounded-[10px] bg-white px-4 py-3 shadow-[0_6px_24px_rgba(0,0,0,0.12)]"
    >
      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#23AD28] text-white">
        <Check size={12} strokeWidth={3.2} />
      </span>
      <p className="flex-1 text-[14px] text-[#23AD28]">{message}</p>
      <button
        type="button"
        onClick={onClose}
        aria-label="Dismiss"
        className="shrink-0 text-[#6B7A99] transition hover:text-[#111111] cursor-pointer"
      >
        <X size={16} strokeWidth={1.8} />
      </button>
    </div>
  )
}
