/** Product thumbnail + order number + item list. */
export default function OrderSummaryRow({ order }) {
  return (
    <div className="flex items-start gap-3">
      {order.image && (
        <img src={order.image} alt={order.title} className="h-[80px] w-[80px] shrink-0 rounded-[4px] object-cover" />
      )}
      <div className="min-w-0 flex-1 pt-px">
        <p className="text-[16px] font-medium leading-[19px] text-black">Order # {order.id}</p>
        {order.itemsText && (
          <p className="mt-[10px] text-[12px] leading-[16px] text-black/70">{order.itemsText}</p>
        )}
        <p className="mt-1 text-[12px] text-black/50">
          Total: ${Number(order.price || 0).toFixed(2)}
          {order.status ? ` · ${String(order.status).replace(/_/g, ' ')}` : ''}
        </p>
      </div>
    </div>
  )
}
