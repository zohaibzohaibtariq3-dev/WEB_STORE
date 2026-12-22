import { useEffect, useRef, useState } from 'react'
import { Bell } from 'lucide-react'
import NotificationPanel from './NotificationPanel'
import ReviewModal from './ReviewModal'
import { engagementApi } from '../../api/engagementApi'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'

export default function NotificationBell() {
  const { isAuthenticated } = useAuth()
  const toast = useToast()
  const [open, setOpen] = useState(false)
  const [items, setItems] = useState([])
  const [reviewing, setReviewing] = useState(null)
  const ref = useRef(null)

  useEffect(() => {
    if (!isAuthenticated) {
      setItems([])
      return
    }
    engagementApi
      .getNotifications({ page: 1, page_size: 10 })
      .then((res) => {
        const mapped = (res?.items || []).map((n) => ({
          id: n.id,
          title: n.title,
          message: n.message,
          unread: !n.is_read,
          time: n.created_at ? new Date(n.created_at).toLocaleDateString() : '',
          seller: n.title,
        }))
        setItems(mapped)
      })
      .catch(() => { /* ignore */ })
  }, [isAuthenticated])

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

  const markRead = async (id) => {
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, unread: false } : n)))
    try {
      await engagementApi.markNotificationRead(id)
    } catch {
      /* ignore */
    }
  }

  const markAllRead = async () => {
    setItems((prev) => prev.map((n) => ({ ...n, unread: false })))
    try {
      await engagementApi.markAllNotificationsRead()
    } catch {
      /* ignore */
    }
  }

  const handleSubmit = () => {
    if (reviewing) markRead(reviewing.id)
    setReviewing(null)
    toast.success('Thanks for your valuable feedback!')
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
          onMarkAllRead={markAllRead}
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
    </div>
  )
}
