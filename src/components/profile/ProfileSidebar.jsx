import { NavLink } from 'react-router-dom'

function UserIcon() {
  return (
    <svg viewBox="0 0 20 20" className="h-5 w-5" fill="currentColor" aria-hidden="true">
      <circle cx="10" cy="10" r="9" opacity="0.35" />
      <circle cx="10" cy="8" r="3" />
      <path d="M4.5 15.2a6.5 6.5 0 0 1 11 0A8.96 8.96 0 0 1 10 19a8.96 8.96 0 0 1-5.5-3.8Z" />
    </svg>
  )
}
function BagIcon() {
  return (
    <svg viewBox="0 0 20 20" className="h-5 w-5" fill="currentColor" aria-hidden="true">
      <path d="M6.5 7V5.5a3.5 3.5 0 0 1 7 0V7" fill="none" stroke="currentColor" strokeWidth="1.6" opacity="0.6" />
      <path d="M3.2 7.6A1.6 1.6 0 0 1 4.8 6h10.4a1.6 1.6 0 0 1 1.6 1.6l-.8 9A2.6 2.6 0 0 1 13.4 19H6.6A2.6 2.6 0 0 1 4 16.6l-.8-9Z" />
    </svg>
  )
}
function CardIcon() {
  return (
    <svg viewBox="0 0 24 20" className="h-5 w-6" fill="currentColor" aria-hidden="true">
      <rect x="5" y="1" width="18" height="12" rx="2" opacity="0.45" />
      <rect x="1" y="5" width="18" height="13" rx="2" />
      <rect x="1" y="8" width="18" height="2.4" fill="#fff" />
      <rect x="3.5" y="13" width="6" height="1.8" rx="0.9" fill="#fff" />
    </svg>
  )
}

const links = [
  { to: '/profile', label: 'Profile Settings', icon: UserIcon, end: true },
  { to: '/profile/orders', label: 'My Orders', icon: BagIcon },
  { to: '/profile/payment-methods', label: 'Payment Method', icon: CardIcon },
]

export default function ProfileSidebar() {
  return (
    <nav aria-label="Account" className="-mx-4 overflow-x-auto px-4 [scrollbar-width:none] lg:mx-0 lg:overflow-visible lg:px-0 [&::-webkit-scrollbar]:hidden">
      <ul className="flex gap-2 lg:flex-col lg:gap-5">
        {links.map(({ to, label, icon: Icon, end }) => (
          <li key={to} className="shrink-0">
            <NavLink
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex h-[42px] items-center gap-3 rounded-[4px] px-4 text-[15px] font-medium transition lg:h-[42px] lg:text-[16px] ${
                  isActive ? 'bg-[#F4FCE8] text-[#8CC63E]' : 'text-[#868AA0] hover:bg-black/[0.03] hover:text-[#4B5068]'
                }`
              }
            >
              <Icon />
              {label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
