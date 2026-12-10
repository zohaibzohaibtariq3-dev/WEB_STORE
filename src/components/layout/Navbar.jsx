import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, Heart, LogOut, Menu, Search, ShoppingCart, UserCircle, X } from 'lucide-react'
import BrandLogo from '../common/BrandLogo'
import defaultAvatar from '../../assets/default-avatar.png'
import NotificationBell from '../notifications/NotificationBell'
import MobileSidebar from './MobileSidebar'
import { currentUser } from '../../data/notificationsData'

export default function Navbar() {
  const [open, setOpen] = useState(false)
  // Mobile-only panel under the header: null | 'menu' | 'search'
  const [panel, setPanel] = useState(null)
  const [shopOpen, setShopOpen] = useState(false)
  const shopRef = useRef(null)
  const ref = useRef(null)
  const navigate = useNavigate()

  useEffect(() => {
    const onClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
      if (shopRef.current && !shopRef.current.contains(e.target)) setShopOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  return (
    <header className="sticky top-0 z-40 w-full border-b border-black/5 bg-white">
      <div className="mx-auto flex h-[72px] max-w-[1240px] items-center gap-4 px-4 sm:gap-6 lg:gap-10 lg:px-6">
        <button
          type="button"
          onClick={() => setPanel((v) => (v === 'menu' ? null : 'menu'))}
          aria-label={panel === 'menu' ? 'Close menu' : 'Open menu'}
          aria-expanded={panel === 'menu'}
          className="-mr-2 flex h-10 w-10 shrink-0 items-center justify-center md:hidden"
        >
          {panel === 'menu' ? <X size={24} /> : <Menu size={24} />}
        </button>

        <Link to="/" className="shrink-0">
          <BrandLogo className="h-[36px] w-auto sm:h-[44px]" />
        </Link>

        <nav className="hidden items-center gap-6 text-[14px] text-black md:flex">
          <div ref={shopRef} className="relative">
            <button
              type="button"
              onClick={() => setShopOpen((v) => !v)}
              aria-expanded={shopOpen}
              aria-haspopup="menu"
              className="flex cursor-pointer items-center gap-1 transition hover:opacity-60"
            >
              Shop
              <ChevronDown size={14} className={`transition ${shopOpen ? 'rotate-180' : ''}`} />
            </button>
            {shopOpen && (
              <div
                role="menu"
                className="absolute left-0 top-[calc(100%+14px)] w-[160px] rounded-lg bg-white p-2 shadow-[0_4px_20px_rgba(0,0,0,0.12)]"
              >
                {[
                  { label: 'T-shirts', href: '/#top-selling' },
                  { label: 'Shirts', href: '/#top-selling' },
                  { label: 'Jeans', href: '/#top-selling' },
                  { label: 'Shorts', href: '/#top-selling' },
                ].map((item) => (
                  <a
                    key={item.label}
                    role="menuitem"
                    href={item.href}
                    onClick={() => setShopOpen(false)}
                    className="block rounded-md px-3 py-2 text-[13px] text-black transition hover:bg-[#F0F0F0]"
                  >
                    {item.label}
                  </a>
                ))}
              </div>
            )}
          </div>
          <a href="/#new-arrivals" className="transition hover:opacity-60">New Arrivals</a>
          <a href="/#brands" className="transition hover:opacity-60">Brands</a>
        </nav>

        <label className="hidden h-[44px] flex-1 items-center gap-3 rounded-full bg-[#F0F0F0] px-4 md:flex">
          <Search size={18} className="text-black/40" />
          <input
            type="text"
            placeholder="Search for products..."
            className="w-full bg-transparent text-[13px] text-black outline-none placeholder:text-black/40"
          />
        </label>

        <div className="ml-auto flex items-center gap-4 md:ml-0">
          <button
            type="button"
            onClick={() => setPanel((v) => (v === 'search' ? null : 'search'))}
            aria-label="Search"
            aria-expanded={panel === 'search'}
            className="md:hidden"
          >
            <Search size={20} />
          </button>
          <button type="button" className="relative" aria-label="Cart">
            <ShoppingCart size={20} />
            <span className="absolute -right-2 -top-2 hidden h-[14px] min-w-[14px] items-center justify-center rounded-full bg-[#FF3333] px-1 text-[8px] font-semibold text-white md:flex">
              2
            </span>
          </button>
          <button type="button" aria-label="Wishlist" className="hidden sm:block">
            <Heart size={20} />
          </button>
          <div className="hidden md:block">
            <NotificationBell />
          </div>

          <div ref={ref} className="relative">
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              aria-label="Account"
              className="block md:h-8 md:w-8 md:overflow-hidden md:rounded-full md:ring-2 md:ring-[#bfe3f5]"
            >
              <UserCircle size={24} className="md:hidden" />
              <img src={defaultAvatar} alt="Profile" className="hidden h-full w-full object-cover md:block" />
            </button>

            {open && (
              <div className="absolute right-0 top-[calc(100%+10px)] w-[150px] rounded-lg bg-white p-3 shadow-[0_4px_20px_rgba(0,0,0,0.12)]">
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="flex w-full items-center gap-2 py-1.5 text-[11px] text-black hover:opacity-60"
                >
                  <UserCircle size={14} /> My Account
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/login')}
                  className="flex w-full items-center gap-2 py-1.5 text-[11px] text-[#E5252A] hover:opacity-70"
                >
                  <LogOut size={14} /> Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Mobile search panel */}
      {panel === 'search' && (
        <div className="border-t border-black/5 bg-white px-4 pb-5 pt-4 shadow-[0_12px_20px_-12px_rgba(0,0,0,0.15)] md:hidden">
          <label className="flex h-[44px] items-center gap-3 rounded-full bg-[#F0F0F0] px-4">
            <Search size={18} className="text-black/40" />
            <input
              autoFocus
              type="text"
              placeholder="Search for products..."
              className="w-full bg-transparent text-[14px] text-black outline-none placeholder:text-black/40"
            />
          </label>
        </div>
      )}

      <MobileSidebar
        isOpen={panel === 'menu'}
        onClose={() => setPanel(null)}
        user={currentUser}
        onLogout={() => navigate('/login')}
      />
    </header>
  )
}
