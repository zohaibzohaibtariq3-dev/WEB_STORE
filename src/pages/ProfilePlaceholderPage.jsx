import { Link } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'

const content = {
  orders: { title: 'My Orders', text: 'You haven’t placed any orders yet.', cta: 'Start Shopping', to: '/category/casual' },
  payment: { title: 'Payment Method', text: 'No payment methods saved yet.', cta: 'Go to Cart', to: '/cart' },
}

/** Temporary screens for "My Orders" and "Payment Method" until their designs arrive. */
export default function ProfilePlaceholderPage({ section }) {
  const c = content[section]
  return (
    <ProfileLayout>
      <ProfileCard className="py-10 text-center sm:py-14">
        <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">{c.title}</h2>
        <p className="mt-2 text-[15px] text-[#868AA0] sm:text-[16px]">{c.text}</p>
        <Link
          to={c.to}
          className="mx-auto mt-6 flex h-[44px] w-fit items-center rounded-full bg-[#8CC63E] px-8 text-[14px] font-semibold text-white transition hover:brightness-95"
        >
          {c.cta}
        </Link>
      </ProfileCard>
    </ProfileLayout>
  )
}
