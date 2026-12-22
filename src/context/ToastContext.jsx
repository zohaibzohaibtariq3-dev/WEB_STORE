import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { AlertCircle, Check, X } from 'lucide-react'

const ToastContext = createContext(null)

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null)

  const dismiss = useCallback(() => setToast(null), [])

  const showToast = useCallback((message, type = 'success', duration = 4000) => {
    const id = Date.now()
    setToast({ id, message, type })
    if (duration > 0) {
      setTimeout(() => {
        setToast((curr) => (curr?.id === id ? null : curr))
      }, duration)
    }
  }, [])

  const value = useMemo(
    () => ({
      showToast,
      success: (msg, duration) => showToast(msg, 'success', duration),
      error: (msg, duration) => showToast(msg, 'error', duration),
      dismiss,
    }),
    [showToast, dismiss],
  )

  return (
    <ToastContext.Provider value={value}>
      {children}
      {toast && (
        <div
          role={toast.type === 'error' ? 'alert' : 'status'}
          aria-live="polite"
          style={{ animation: 'toast-in 220ms ease-out both' }}
          className="fixed left-1/2 top-4 z-[70] flex w-[calc(100%-32px)] max-w-[400px] -translate-x-1/2 items-center gap-3 rounded-[10px] border border-black/5 bg-white px-4 py-3 shadow-[0_6px_24px_rgba(0,0,0,0.12)]"
        >
          <span
            className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-white ${
              toast.type === 'error' ? 'bg-[#E5252A]' : 'bg-[#23AD28]'
            }`}
          >
            {toast.type === 'error' ? <AlertCircle size={12} strokeWidth={2.5} /> : <Check size={12} strokeWidth={3.2} />}
          </span>
          <p className={`flex-1 text-[14px] ${toast.type === 'error' ? 'text-[#E5252A]' : 'text-[#23AD28]'}`}>
            {toast.message}
          </p>
          <button
            type="button"
            onClick={dismiss}
            aria-label="Dismiss"
            className="shrink-0 cursor-pointer text-[#6B7A99] transition hover:text-[#111111]"
          >
            <X size={16} strokeWidth={1.8} />
          </button>
        </div>
      )}
    </ToastContext.Provider>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used inside <ToastProvider>')
  return ctx
}
