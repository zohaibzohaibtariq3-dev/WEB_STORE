import { newArrivals, topSelling } from './homeData'

// New Arrivals page: 16 cards like the design (4 x 4), then "View All" shows the rest.
export const newArrivalsCatalog = [
  ...Array.from({ length: 16 }, (_, i) => ({ ...newArrivals[i % newArrivals.length], id: `na-${i + 1}` })),
  ...Array.from({ length: 8 }, (_, i) => ({ ...topSelling[i % topSelling.length], id: `na-${i + 17}` })),
]
export const NEW_ARRIVALS_INITIAL = 16

// Brands page. `className` styles the brand's wordmark.
const brandProducts = (prefix) =>
  [...newArrivals, newArrivals[3], ...topSelling.slice(0, 2)].map((p, i) => ({ ...p, id: `${prefix}-${i + 1}` }))

export const brandCollections = [
  { id: 'zara', name: 'ZARA', className: 'font-serif font-medium tracking-[0.06em] text-[44px] lg:text-[56px]', products: brandProducts('zara') },
  { id: 'prada', name: 'PRADA', className: 'font-serif font-bold tracking-[0.08em] text-[40px] lg:text-[52px]', products: brandProducts('prada') },
  { id: 'gucci', name: 'GUCCI', className: 'font-serif font-light tracking-[0.1em] text-[40px] lg:text-[52px]', products: brandProducts('gucci') },
  { id: 'versace', name: 'VERSACE', className: 'font-serif font-semibold tracking-wide text-[36px] lg:text-[48px]', products: brandProducts('versace') },
  { id: 'calvin-klein', name: 'Calvin Klein', className: 'font-sans font-light tracking-tight text-[34px] lg:text-[44px]', products: brandProducts('ck') },
]
export const BRANDS_INITIAL = 3
