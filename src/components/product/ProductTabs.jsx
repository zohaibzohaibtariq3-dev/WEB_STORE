import { useEffect, useState } from 'react'
import ProductReviews from './ProductReviews'
import { returnPolicy as fallbackReturnPolicy } from '../../data/productData'
import { returnsApi } from '../../api/returnsApi'

const TABS = [
  { id: 'details', label: 'Product Details' },
  { id: 'reviews', label: 'Rating & Reviews' },
  { id: 'returns', label: 'Return Policy' },
]

function TextPanel({ title, paragraphs }) {
  return (
    <div className="mt-6 lg:mt-8">
      <h2 className="text-[20px] font-bold text-black lg:text-[24px]">{title}</h2>
      <div className="mt-5 space-y-6 lg:mt-7 lg:space-y-8 lg:px-[26px] lg:pr-[90px]">
        {paragraphs.map((text, i) => (
          <p key={i} className="text-[14px] leading-[1.9] text-black/70 lg:text-[16px] lg:leading-[1.85] lg:text-black">
            {text}
          </p>
        ))}
      </div>
    </div>
  )
}

export default function ProductTabs({ product, totalCount, onReviewSubmitted }) {
  const [active, setActive] = useState('details')
  const [policyParagraphs, setPolicyParagraphs] = useState(fallbackReturnPolicy)

  useEffect(() => {
    returnsApi.getPolicy()
      .then((pol) => {
        if (pol?.window_days) {
          const lines = [
            `Returns are accepted within ${pol.window_days} days of delivery for eligible items in unworn, original condition with tags attached.`,
            ...(pol.instructions ? [pol.instructions] : []),
          ]
          if (lines.length > 0) setPolicyParagraphs(lines)
        }
      })
      .catch(() => { /* keep fallback */ })
  }, [])

  const detailsParagraphs = product?.description ? [product.description] : []

  return (
    <section className="mt-10 lg:mt-14">
      <div role="tablist" aria-label="Product information" className="-mx-4 flex overflow-x-auto border-b border-black/10 px-4 [scrollbar-width:none] md:mx-0 md:grid md:grid-cols-3 md:overflow-visible md:px-0 [&::-webkit-scrollbar]:hidden">
        {TABS.map((tab) => {
          const selected = active === tab.id
          return (
            <button
              key={tab.id}
              id={`tab-${tab.id}`}
              role="tab"
              type="button"
              aria-selected={selected}
              aria-controls={`panel-${tab.id}`}
              onClick={() => setActive(tab.id)}
              className={`-mb-px shrink-0 cursor-pointer whitespace-nowrap border-b-2 px-4 pb-4 text-center text-[14px] transition first:pl-0 md:px-1 md:first:pl-1 md:text-[16px] lg:text-[18px] ${
                selected
                  ? 'border-black font-medium text-black'
                  : 'border-transparent text-black/60 hover:text-black'
              }`}
            >
              {tab.label}
            </button>
          )
        })}
      </div>

      <div id={`panel-${active}`} role="tabpanel" aria-labelledby={`tab-${active}`}>
        {active === 'details' && (detailsParagraphs.length
          ? <TextPanel title="Product Details" paragraphs={detailsParagraphs} />
          : <p className="mt-6 text-[14px] text-black/50 lg:mt-8 lg:text-[16px]">No description has been provided for this product yet.</p>)}
        {active === 'reviews' && (
          <div className="mt-6 lg:mt-8">
            <ProductReviews
              productId={product?.id}
              productName={product?.name}
              totalCount={totalCount}
              onSubmitted={onReviewSubmitted}
            />
          </div>
        )}
        {active === 'returns' && <TextPanel title="Return Policy" paragraphs={policyParagraphs} />}
      </div>
    </section>
  )
}
