import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, Heart, LogIn, LogOut, Menu, Package, Search, ShoppingCart, UserCircle, X } from 'lucide-react'
import BrandLogo from '../common/BrandLogo'
import defaultAvatar from '../../assets/default-avatar.png'
import NotificationBell from '../notifications/NotificationBell'
import MobileSidebar from './MobileSidebar'
import { useAuth } from '../../context/AuthContext'
import { useCart } from '../../context/CartContext'
import { useWishlist } from '../../context/WishlistContext'
import { resolveMediaUrl } from '../../api/client'
import { catalogApi } from '../../api/catalogApi'

export default function Navbar() {
  const [open, setOpen] = useState(false)
  const [panel, setPanel] = useState(null)
  const [shopOpen, setShopOpen] = useState(false)
  const [categories, setCategories] = useState([])
  const [searchTerm, setSearchTerm] = useState('')
  const shopRef = useRef(null)
  const ref = useRef(null)
  const navigate = useNavigate()

  const { user, isAuthenticated, logout } = useAuth()
  const { count: cartCount } = useCart()
  const { count: wishlistCount } = useWishlist()

  const avatarSrc = resolveMediaUrl(user?.profile_picture_url) || defaultAvatar
  const displayName = [user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username || user?.email || 'Guest'

  useEffect(() => {
    const onClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
      if (shopRef.current && !shopRef.current.contains(e.target)) setShopOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  useEffect(() => {
    let active = true
    catalogApi.listCategories({ page: 1, page_size: 12 })
      .then((res) => { if (active && res?.items?.length) setCategories(res.items) })
      .catch(() => {})
    return () => { active = false }
  }, [])

  function handleSearchSubmit(e) {
    e.preventDefault()
    const q = searchTerm.trim()
    setPanel(null)
    navigate(q ? `/category?search=${encodeURIComponent(q)}` : '/category')
  }

  async function handleLogout() {
    setOpen(false)
    await logout()
    navigate('/login')
  }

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
                className="absolute left-0 top-[calc(100%+14px)] w-[180px] rounded-lg bg-white p-2 shadow-[0_4px_20px_rgba(0,0,0,0.12)]"
              >
                {[
                  { label: 'All Products', to: '/category' },
                  ...categories.map((c) => ({ label: c.name, to: `/category/${c.slug}` })),
                ].map((item) => (
                  <Link
                    key={item.label}
                    role="menuitem"
                    to={item.to}
                    onClick={() => setShopOpen(false)}
                    className="block rounded-md px-3 py-2 text-[13px] text-black transition hover:bg-[#F0F0F0]"
                  >
                    {item.label}
                  </Link>
                ))}
              </div>
            )}
          </div>
          <Link to="/new-arrivals" className="transition hover:opacity-60">New Arrivals</Link>
          <Link to="/brands" className="transition hover:opacity-60">Brands</Link>
        </nav>

        <form
          onSubmit={handleSearchSubmit}
          className="hidden h-[44px] flex-1 items-center gap-3 rounded-full bg-[#F0F0F0] px-4 md:flex"
        >
          <Search size={18} className="shrink-0 text-black/40" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search for products..."
            aria-label="Search for products"
            className="w-full bg-transparent text-[13px] text-black outline-none placeholder:text-black/40"
          />
        </form>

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

          <Link to="/cart" className="relative" aria-label="Cart">
            <ShoppingCart size={20} />
            {cartCount > 0 && (
              <span className="absolute -right-2 -top-2 flex h-[15px] min-w-[15px] items-center justify-center rounded-full bg-[#FF3333] px-1 text-[9px] font-semibold text-white">
                {cartCount}
              </span>
            )}
          </Link>

          <Link to="/wishlist" aria-label="Wishlist" className="relative hidden sm:block">
            <Heart size={20} />
            {wishlistCount > 0 && (
              <span className="absolute -right-2 -top-2 flex h-[15px] min-w-[15px] items-center justify-center rounded-full bg-black px-1 text-[9px] font-semibold text-white">
                {wishlistCount}
              </span>
            )}
          </Link>

          {isAuthenticated && (
            <div className="hidden md:block">
              <NotificationBell />
            </div>
          )}

          <div ref={ref} className="relative">
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              aria-label="Account"
              className="block cursor-pointer md:h-8 md:w-8 md:overflow-hidden md:rounded-full md:ring-2 md:ring-[#bfe3f5]"
            >
              <UserCircle size={24} className="md:hidden" />
              <img src={avatarSrc} alt={displayName} className="hidden h-full w-full object-cover md:block" />
            </button>

            {open && (
              <div className="absolute right-0 top-[calc(100%+10px)] w-[180px] rounded-lg bg-white p-3 shadow-[0_4px_20px_rgba(0,0,0,0.12)]">
                {isAuthenticated ? (
                  <>
                    <div className="mb-2 border-b border-black/10 pb-2">
                      <p className="truncate text-[12px] font-semibold text-black">{displayName}</p>
                      <p className="truncate text-[10px] text-black/50">{user?.email}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false)
                        navigate('/profile')
                      }}
                      className="flex w-full cursor-pointer items-center gap-2 py-1.5 text-[12px] text-black hover:opacity-60"
                    >
                      <UserCircle size={14} /> My Account
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false)
                        navigate('/profile/orders')
                      }}
                      className="flex w-full cursor-pointer items-center gap-2 py-1.5 text-[12px] text-black hover:opacity-60"
                    >
                      <Package size={14} /> My Orders
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false)
                        navigate('/wishlist')
                      }}
                      className="flex w-full cursor-pointer items-center gap-2 py-1.5 text-[12px] text-black hover:opacity-60"
                    >
                      <Heart size={14} /> Wishlist
                    </button>
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="mt-1 flex w-full cursor-pointer items-center gap-2 border-t border-black/10 pt-2 text-[12px] text-[#E5252A] hover:opacity-70"
                    >
                      <LogOut size={14} /> Logout
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false)
                        navigate('/login')
                      }}
                      className="flex w-full cursor-pointer items-center gap-2 py-1.5 text-[12px] font-medium text-black hover:opacity-60"
                    >
                      <LogIn size={14} /> Login
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOpen(false)
                        navigate('/signup')
                      }}
                      className="flex w-full cursor-pointer items-center gap-2 py-1.5 text-[12px] text-black hover:opacity-60"
                    >
                      <UserCircle size={14} /> Create Account
                    </button>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {panel === 'search' && (
        <div className="border-t border-black/5 bg-white px-4 pb-5 pt-4 shadow-[0_12px_20px_-12px_rgba(0,0,0,0.15)] md:hidden">
          <form onSubmit={handleSearchSubmit} className="flex h-[44px] items-center gap-3 rounded-full bg-[#F0F0F0] px-4">
            <Search size={18} className="text-black/40" />
            <input
              autoFocus
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search for products..."
              className="w-full bg-transparent text-[14px] text-black outline-none placeholder:text-black/40"
            />
          </form>
        </div>
      )}

      <MobileSidebar
        isOpen={panel === 'menu'}
        onClose={() => setPanel(null)}
        user={{ name: displayName, avatar: avatarSrc }}
        isAuthenticated={isAuthenticated}
        onLogout={handleLogout}
      />
    </header>
  )
}
