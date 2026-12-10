import { ArrowRight, CheckCheck } from 'lucide-react'

function ItemAction({ label, className, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex shrink-0 items-center gap-1 whitespace-nowrap text-[13px] font-medium cursor-pointer ${className}`}
    >
      {label}
      <ArrowRight size={12} strokeWidth={2} />
    </button>
  )
}

/**
 * Notifications dropdown. Two visual states from the design:
 * "New Notifications" (green badge, highlighted review card) and "Mark all as read".
 */
export default function NotificationPanel({ items, onMarkAllRead, onReview, onView }) {
  const unreadCount = items.filter((n) => n.unread).length

  return (
    <div
      role="dialog"
      aria-label="Notifications"
      style={{ animation: 'panel-in 160ms ease-out both' }}
      className="fixed inset-x-3 top-[80px] z-50 rounded-[16px] bg-white px-5 pb-4 pt-6 shadow-[0_12px_40px_rgba(0,0,0,0.16)] sm:absolute sm:inset-x-auto sm:right-0 sm:top-[calc(100%+16px)] sm:w-[400px]"
    >
      <div className="flex items-center justify-between border-b border-[#EEF0F3] pb-4">
        <div className="flex items-center gap-2.5">
          <h2 className="text-[20px] font-medium tracking-[-0.01em] text-[#3F4254]">Notifications</h2>
          {unreadCount > 0 && (
            <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-[#8BC53F] px-1.5 text-[11px] font-semibold text-white">
              {unreadCount}
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={onMarkAllRead}
          disabled={unreadCount === 0}
          className="flex items-center gap-2 text-[14px] text-black transition disabled:cursor-default disabled:text-[#9FA0A9] cursor-pointer"
        >
          Mark all as read
          <CheckCheck size={18} strokeWidth={1.8} />
        </button>
      </div>

      <ul className="mt-4 max-h-[420px] overflow-y-auto">
        {items.map((n) =>
          n.type === 'review' ? (
            <li
              key={n.id}
              className={`flex items-center gap-3 rounded-[10px] px-3 py-3 transition-colors ${
                n.unread ? 'bg-[#E8FFF3]' : ''
              }`}
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-[6px] bg-white">
                <img src={n.image} alt="" className="h-full w-full object-contain p-0.5" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="whitespace-nowrap text-[14px] font-medium leading-[1.35] text-black">
                  {n.title}
                  <br />
                  {n.subtitle}
                </p>
                <p className="mt-1 text-[13px] text-[#7E8299]">{n.meta}</p>
              </div>
              {!n.reviewed && (
                <ItemAction label="Review" className="text-[#8CC63E] hover:opacity-70" onClick={() => onReview(n)} />
              )}
            </li>
          ) : (
            <li
              key={n.id}
              className="group flex items-center justify-between gap-3 rounded-[10px] px-5 py-4 transition-colors hover:bg-[#FAFAFA]"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-[15px] text-[#3F4254]">{n.title}</p>
                <p className="mt-0.5 text-[13px] text-[#7E8299]">{n.meta}</p>
              </div>
              <span className="hidden group-hover:block">
                <ItemAction label="View" className="text-[#4D6A94] hover:opacity-70" onClick={() => onView(n)} />
              </span>
            </li>
          ),
        )}
      </ul>
    </div>
  )
}
