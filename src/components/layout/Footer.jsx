import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Mail } from 'lucide-react'
import BrandLogo from '../common/BrandLogo'
import { engagementApi } from '../../api/engagementApi'
import { useToast } from '../../context/ToastContext'

const footerLinkColumns = [
  {
    title: 'Company',
    links: [
      { label: 'About', to: '/about' },
      { label: 'Features', to: '/new-arrivals' },
      { label: 'Brands', to: '/brands' },
      { label: 'Shop All', to: '/category' },
    ],
  },
  {
    title: 'Help',
    links: [
      { label: 'Customer Support', to: '/faq' },
      { label: 'Delivery Details', to: '/profile/orders' },
      { label: 'Terms & Conditions', to: '/terms' },
      { label: 'Privacy Policy', to: '/privacy' },
    ],
  },
  {
    title: 'FAQ',
    links: [
      { label: 'Account', to: '/profile' },
      { label: 'Manage Deliveries', to: '/profile/orders' },
      { label: 'Orders', to: '/profile/orders' },
      { label: 'Payments', to: '/profile/payment-methods' },
    ],
  },
]

const socials = [
  {
    label: 'Twitter',
    href: 'https://twitter.com',
    path: 'M22 5.9c-.7.3-1.5.5-2.4.6.9-.5 1.5-1.3 1.8-2.3-.8.5-1.7.8-2.6 1a4.1 4.1 0 0 0-7 3.7C8.4 8.7 5.4 7.1 3.4 4.6a4.1 4.1 0 0 0 1.3 5.5c-.7 0-1.3-.2-1.9-.5 0 2 1.4 3.7 3.3 4.1-.6.2-1.2.2-1.8.1.5 1.6 2 2.8 3.8 2.9A8.3 8.3 0 0 1 2 18.4 11.7 11.7 0 0 0 8.3 20c7.6 0 11.7-6.300 11.700-11.700v-.5c.8-.6 1.500-1.300 2-2.100Z',
  },
  {
    label: 'Facebook',
    href: 'https://facebook.com',
    active: true,
    path: 'M14 8.5V6.800c0-.8.2-1.300 1.400-1.300H17V2.200c-.3 0-1.300-.2-2.400-.2-2.400 0-4 1.500-4 4.100v2.400H8v3.300h2.600V22H14v-9.200h2.500l.4-3.300H14Z',
  },
  {
    label: 'Instagram',
    href: 'https://instagram.com',
    path: 'M7.800 2h8.400A5.800 5.800 0 0 1 22 7.800v8.400a5.800 5.800 0 0 1-5.800 5.800H7.800A5.800 5.800 0 0 1 2 16.200V7.800A5.800 5.800 0 0 1 7.800 2Zm-.2 2A3.600 3.600 0 0 0 4 7.600v8.800A3.600 3.600 0 0 0 7.600 20h8.800a3.600 3.600 0 0 0 3.600-3.600V7.600A3.600 3.600 0 0 0 16.400 4H7.600Zm9.600 1.500a1.300 1.300 0 1 1 0 2.600 1.300 1.300 0 0 1 0-2.600ZM12 7a5 5 0 1 1 0 10 5 5 0 0 1 0-10Zm0 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
  },
  {
    label: 'GitHub',
    href: 'https://github.com',
    path: 'M12 2a10 10 0 0 0-3.200 19.500c.5.100.7-.2.700-.5v-1.700c-2.800.6-3.400-1.300-3.400-1.300-.5-1.200-1.100-1.500-1.100-1.500-.9-.6.100-.6.100-.6 1 .1 1.500 1 1.500 1 .9 1.500 2.300 1.100 2.900.8.1-.7.4-1.100.6-1.400-2.200-.3-4.600-1.100-4.600-5 0-1.100.4-2 1-2.700-.1-.3-.4-1.300.1-2.700 0 0 .8-.3 2.800 1a9.600 9.600 0 0 1 5 0c1.900-1.300 2.800-1 2.800-1 .5 1.400.2 2.400.1 2.700.6.700 1 1.600 1 2.700 0 3.900-2.400 4.700-4.600 5 .4.300.7.900.7 1.800v2.700c0 .3.200.6.700.5A10 10 0 0 0 12 2Z',
  },
]

const payments = [
  { label: 'VISA', className: 'text-[#1A1F71] font-bold italic' },
  { label: '●●', className: 'text-[#EB001B]' },
  { label: 'PayPal', className: 'text-[#003087] font-bold italic' },
  { label: ' Pay', className: 'text-black font-semibold' },
  { label: 'G Pay', className: 'text-[#5F6368] font-semibold' },
]

export default function Footer() {
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const toast = useToast()

  async function handleSubscribe(e) {
    e.preventDefault()
    const trimmed = email.trim()
    if (!trimmed || !trimmed.includes('@')) {
      toast.error('Please enter a valid email address.')
      return
    }
    setSubmitting(true)
    try {
      const res = await engagementApi.subscribeNewsletter(trimmed, 'footer')
      toast.success(res?.message || 'Subscribed to Afriva newsletter!')
      setEmail('')
    } catch (err) {
      toast.error(err.message || 'Could not subscribe right now.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <footer className="relative bg-[#F0F0F0] lg:mt-[70px]">
      <div className="bg-[linear-gradient(to_bottom,#fff_50%,#F0F0F0_50%)] lg:bg-none">
        <div className="mx-auto max-w-[1240px] px-4 lg:px-6">
          <div className="rounded-[20px] bg-[#58779E] px-5 py-8 sm:px-8 lg:flex lg:-translate-y-1/2 lg:items-center lg:justify-between lg:rounded-[24px] lg:px-16 lg:py-9">
            <h2 className="text-[length:clamp(26px,8vw,32px)] font-extrabold uppercase leading-[1.1] text-white lg:max-w-[550px] lg:text-[40px]">
              Stay upto date about our latest offers
            </h2>
            <form onSubmit={handleSubscribe} className="mt-6 flex w-full flex-col gap-3 lg:mt-0 lg:max-w-[350px]">
              <label className="flex h-[48px] items-center gap-3 rounded-full bg-white px-4">
                <Mail size={18} className="text-black/40" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={submitting}
                  placeholder="Enter your email address"
                  className="w-full bg-transparent text-[14px] outline-none placeholder:text-black/40"
                />
              </label>
              <button
                type="submit"
                disabled={submitting}
                className="h-[48px] cursor-pointer rounded-full bg-white text-[14px] font-medium text-black transition hover:bg-black hover:text-white disabled:opacity-60"
              >
                {submitting ? 'Subscribing...' : 'Subscribe to Newsletter'}
              </button>
            </form>
          </div>
        </div>
      </div>

      <div className="mx-auto mt-10 max-w-[1240px] px-4 pb-10 lg:-mt-[20px] lg:px-6">
        <div className="grid gap-10 lg:grid-cols-[1.4fr_repeat(3,1fr)]">
          <div className="max-w-[260px]">
            <BrandLogo className="h-[44px] w-auto" />
            <p className="mt-4 text-[13px] leading-relaxed text-black/60">
              We have clothes that suits your style and which you’re proud to wear. From women to men.
            </p>
            <div className="mt-6 flex gap-3">
              {socials.map((s) => (
                <a
                  key={s.label}
                  href={s.href}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={s.label}
                  className={`flex h-7 w-7 items-center justify-center rounded-full border border-black/20 transition ${
                    s.active ? 'bg-black text-white' : 'bg-white text-black hover:bg-black hover:text-white'
                  }`}
                >
                  <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor">
                    <path d={s.path} />
                  </svg>
                </a>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-x-8 gap-y-8 sm:grid-cols-3 lg:col-span-3">
            {footerLinkColumns.map((col, i) => (
              <div
                key={col.title}
                className={i === 1 ? 'col-start-2 row-span-2 row-start-1 sm:col-auto sm:row-auto sm:row-span-1' : ''}
              >
                <h4 className="text-[13px] font-medium uppercase tracking-[0.2em] text-black">{col.title}</h4>
                <ul className="mt-5 space-y-3.5">
                  {col.links.map((l) => (
                    <li key={l.label}>
                      <Link to={l.to} className="text-[13px] text-black/60 transition hover:text-black">
                        {l.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        <hr className="mt-10 border-black/10 lg:mt-12" />
        <div className="mt-5 flex flex-col items-center justify-between gap-4 sm:flex-row">
          <p className="text-[12px] text-black/60">Afriva © 2026, All Rights Reserved</p>
          <div className="flex flex-wrap justify-center gap-2">
            {payments.map((p) => (
              <span
                key={p.label}
                className={`flex h-[28px] w-[46px] items-center justify-center rounded-md border border-black/10 bg-white text-[10px] ${p.className}`}
              >
                {p.label}
              </span>
            ))}
          </div>
        </div>
      </div>
    </footer>
  )
}
