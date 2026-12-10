import { useEffect } from 'react'
import { ArrowRight, X } from 'lucide-react'
import BrandLogo from '../common/BrandLogo'

/**
 * Full-screen mobile navigation drawer ("SideBar" in the design).
 */
export default function MobileSidebar({ isOpen, onClose, user, onLogout }) {
  useEffect(() => {
    if (!isOpen) return undefined
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = prev
    }
  }, [isOpen])

  if (!isOpen) return null

  const links = [
    { label: 'New Arrivals', href: '#new-arrivals' },
    { label: 'Brands', href: '#brands' },
  ]

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-white md:hidden" role="dialog" aria-modal="true" aria-label="Menu">
      <div className="relative z-10 flex items-start justify-between bg-white px-5 pb-3 pt-5 shadow-[0_8px_24px_rgba(0,0,0,0.06)]">
        <button type="button" onClick={onClose} aria-label="Close menu" className="mt-1 text-[#8E90A6] cursor-pointer">
          <X size={24} strokeWidth={2} />
        </button>
        <div className="flex flex-col items-center gap-1">
          <img src={user.avatar} alt="" className="h-6 w-6 rounded-full object-cover" />
          <span className="text-[11px] font-medium text-black">{user.name}</span>
        </div>
      </div>

      <nav className="relative flex flex-1 flex-col items-center gap-6 pt-12">
        <div className="pointer-events-none absolute inset-x-0 top-[170px] flex justify-center opacity-[0.12]" aria-hidden="true">
          <BrandLogo className="h-[90px] w-auto" />
        </div>
        {links.map((l) => (
          <a
            key={l.label}
            href={l.href}
            onClick={onClose}
            className="relative flex items-center gap-2 text-[22px] text-black transition hover:opacity-60"
          >
            {l.label}
            <ArrowRight size={18} className="text-[#8CC63E]" strokeWidth={2.2} />
          </a>
        ))}
      </nav>

      <button
        type="button"
        onClick={onLogout}
        className="mb-14 text-center text-[22px] font-medium text-[#E5252A] transition hover:opacity-70 cursor-pointer"
      >
        Logout
      </button>
    </div>
  )
}
