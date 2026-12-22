import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import ReturnActions from '../components/orders/ReturnActions'

const box =
  'block h-[120px] w-full resize-none rounded-[4px] border border-[#DADCE3] bg-white p-3 text-[13px] text-black outline-none transition focus:border-[#8CC63E]'

/** Return step 3: package location + comments. */
export default function ReturnPackagePage() {
  const { orderId } = useParams()
  const [location, setLocation] = useState('')
  const [comments, setComments] = useState('')

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Return &amp; Refund</h2>
        <hr className="mb-5 mt-[19px] border-[#ECEDF1]" />

        <label htmlFor="pkg-location" className="flex items-center justify-between text-[13px] leading-[16px] text-black">
          <span>
            Package location<span className="text-[#E00]">*</span>
          </span>
          <ChevronRight size={14} className="text-[#4B5068]" aria-hidden="true" />
        </label>
        <textarea id="pkg-location" value={location} onChange={(e) => setLocation(e.target.value)} className={`${box} mt-[12px]`} />

        <p className="mt-10 text-[13px] font-medium leading-[16px] text-black">Details</p>
        <label htmlFor="pkg-comments" className="mt-3 block text-[13px] leading-[16px] text-black">
          Comments
        </label>
        <textarea id="pkg-comments" value={comments} onChange={(e) => setComments(e.target.value)} className={`${box} mt-[12px]`} />

        <ReturnActions className="mt-5" backTo={`/profile/orders/${orderId}/return`} nextTo={`/profile/orders/${orderId}/return/photos`} />
      </ProfileCard>
    </ProfileLayout>
  )
}

