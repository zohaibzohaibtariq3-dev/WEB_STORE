import { useCallback, useEffect, useRef, useState } from 'react'
import { Bell } from 'lucide-react'
import NotificationPanel from './NotificationPanel'
import ReviewModal from './ReviewModal'
import AlertToast from '../common/AlertToast'
import { initialNotifications } from '../../data/notificationsData'

/**
 * Bell icon + notifications dropdown + review modal + success alert.
 */
export default function NotificationBell() {
  const [open, setOpen] = useState(false)
  const [items, setItems] = useState(initialNotifications)
  const [reviewing, setReviewing] = useState(null)
  const [toast, setToast] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const onDown = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const hasUnread = items.some((n) => n.unread)
  const markRead = (id) => setItems((prev) => prev.map((n) => (n.id === id ? { ...n, unread: false } : n)))
  const closeToast = useCallback(() => setToast(false), [])

  const handleSubmit = () => {
    setItems((prev) =>
      prev.map((n) => (n.id === reviewing.id ? { ...n, unread: false, reviewed: true } : n)),
    )
    setReviewing(null)
    setToast(true)
  }

  return (
    <div ref={ref} className="sm:relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-label="Notifications"
        aria-expanded={open}
        className="relative block cursor-pointer"
      >
        <Bell size={20} />
        {hasUnread && (
          <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-[#8BC53F] ring-2 ring-white" />
        )}
      </button>

      {open && (
        <NotificationPanel
          items={items}
          onMarkAllRead={() => setItems((prev) => prev.map((n) => ({ ...n, unread: false })))}
          onReview={(n) => {
            setOpen(false)
            setReviewing(n)
          }}
          onView={(n) => markRead(n.id)}
        />
      )}

      <ReviewModal
        isOpen={Boolean(reviewing)}
        onClose={() => setReviewing(null)}
        sellerName={reviewing?.seller}
        onSubmit={handleSubmit}
      />
      <AlertToast open={toast} message="Thanks for your valuable feedback 😍" onClose={closeToast} />
    </div>
  )
}
