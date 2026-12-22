import defaultAvatar from '../../assets/default-avatar.png'

function Info({ label, value, className = '' }) {
  return (
    <div className={className}>
      <p className="text-[18px] font-medium leading-[22px] text-black">{label}</p>
      <p className="mt-[3px] text-[14px] leading-[17px] text-[#868AA0]">{value}</p>
    </div>
  )
}

/** Green box with the customer's delivery details. */
export default function ShippingCard({ customer }) {
  return (
    <div className="relative rounded-[6px] border border-[#8CC63E] bg-[#F2F8EA] px-4 pb-5 pt-[17px] sm:px-[50px]">
      <div className="flex items-center gap-1">
        <img src={customer.avatar || defaultAvatar} alt="" className="h-12 w-12 rounded-full object-cover" />
        <h3 className="text-[24px] font-medium leading-none text-black">{customer.name}</h3>
      </div>
      <div className="mt-[18px] grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-[241px_1fr_auto] sm:gap-x-0">
        <Info label="Country" value={customer.country} />
        <Info label="City" value={customer.city} />
        <Info label="Phone Number" value={customer.phone} className="col-span-2 sm:col-span-1 sm:text-left" />
        <Info label="Address" value={customer.address} className="col-span-2 sm:col-span-3 sm:mt-1" />
      </div>
    </div>
  )
}
