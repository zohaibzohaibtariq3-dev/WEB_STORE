import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { ChevronRight, SlidersVertical } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import ProductCard from '../components/home/ProductCard'
import FilterSidebar from '../components/category/FilterSidebar'
import SortDropdown from '../components/category/SortDropdown'
import Pagination from '../components/category/Pagination'
import { catalogApi } from '../api/catalogApi'
import {
  dressStyleOptions,
  PER_PAGE,
  PER_PAGE_MOBILE,
  PRICE_MAX,
  PRICE_MIN,
  sortOptions,
} from '../data/categoryData'

const noFilters = { category: null, price: [PRICE_MIN, PRICE_MAX], color: null, size: null }

function useIsWide() {
  const query = '(min-width: 768px)'
  const [wide, setWide] = useState(() => typeof window !== 'undefined' && window.matchMedia(query).matches)
  useEffect(() => {
    const mq = window.matchMedia(query)
    const onChange = (e) => setWide(e.matches)
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])
  return wide
}

const SORT_MAP = {
  popular: 'popular',
  newest: 'newest',
  'price-asc': 'price_asc',
  'price-desc': 'price_desc',
  rating: 'rating',
}

export default function CategoryPage() {
  const { slug } = useParams()
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()

  const searchQuery = searchParams.get('search') || ''
  const brandSlug = searchParams.get('brand') || ''
  const initialSort = searchParams.get('sort') || 'popular'

  const styleMatch = dressStyleOptions.find((s) => s.id === slug)
  const pageTitle = searchQuery
    ? `Search: "${searchQuery}"`
    : brandSlug
      ? brandSlug.replace(/-/g, ' ')
      : styleMatch?.label || (slug ? slug.replace(/-/g, ' ') : 'All Products')

  const [draft, setDraft] = useState(noFilters)
  const [applied, setApplied] = useState(noFilters)
  const [sort, setSort] = useState(initialSort)
  const [page, setPage] = useState(1)
  const [mobileFilters, setMobileFilters] = useState(false)

  const [products, setProducts] = useState([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const isWide = useIsWide()
  const perPage = isWide ? PER_PAGE : PER_PAGE_MOBILE

  useEffect(() => {
    setPage(1)
  }, [applied, sort, slug, searchQuery, brandSlug, perPage])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')

    const params = {
      page,
      page_size: perPage,
      sort: SORT_MAP[sort] || 'popular',
    }
    if (searchQuery) params.q = searchQuery
    if (brandSlug) params.brand_slug = brandSlug
    if (styleMatch) {
      params.dress_style = styleMatch.label
    } else if (slug && slug !== 'all') {
      params.category_slug = slug
    }
    if (applied.category) params.category_slug = applied.category
    if (applied.color) params.color = applied.color
    if (applied.size) params.size = applied.size
    if (applied.price[0] > PRICE_MIN) params.min_price = applied.price[0]
    if (applied.price[1] < PRICE_MAX) params.max_price = applied.price[1]

    catalogApi
      .listProducts(params)
      .then((res) => {
        if (!active) return
        setProducts(res.items || [])
        setTotal(Number(res.total || 0))
        setTotalPages(Math.max(1, Number(res.pages || 1)))
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load products.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => { active = false }
  }, [page, perPage, sort, slug, searchQuery, brandSlug, applied, styleMatch])

  useEffect(() => {
    document.body.style.overflow = mobileFilters ? 'hidden' : ''
    return () => { document.body.style.overflow = '' }
  }, [mobileFilters])

  const start = (page - 1) * perPage
  const showingText = loading
    ? 'Loading...'
    : total === 0
      ? 'No products found'
      : `Showing ${start + 1}-${start + products.length} of ${total} Products`

  const applyFilters = () => {
    setApplied(draft)
    setMobileFilters(false)
  }

  const clearAllFilters = () => {
    setDraft(noFilters)
    setApplied(noFilters)
    if (searchQuery || brandSlug) setSearchParams({})
    if (slug) navigate('/category')
  }

  const sidebarProps = {
    draft,
    setDraft,
    activeStyle: slug || '',
    onStyleChange: (id) => {
      setMobileFilters(false)
      navigate(`/category/${id}`)
    },
    onApply: applyFilters,
  }

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-12 lg:px-6 lg:pb-24">
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 py-5 text-[14px] text-black/60 lg:py-6 lg:text-[16px]">
          <Link to="/" className="transition hover:text-black">Home</Link>
          <ChevronRight size={16} />
          <span className="capitalize text-black">{pageTitle}</span>
        </nav>

        <div className="flex items-start gap-5">
          <aside className="hidden w-[295px] shrink-0 lg:block">
            <FilterSidebar {...sidebarProps} />
          </aside>

          <section className="min-w-0 flex-1">
            <div className="flex items-center justify-between gap-3">
              <div className="flex min-w-0 flex-wrap items-baseline gap-x-2 gap-y-1">
                <h1 className="text-[26px] font-bold capitalize leading-none text-black lg:text-[32px]">{pageTitle}</h1>
                <p className="text-[14px] text-black/60 md:hidden">{showingText}</p>
              </div>
              <div className="flex shrink-0 items-center gap-3">
                <p className="hidden text-[14px] text-black/60 md:block lg:text-[16px]">{showingText}</p>
                <div className="hidden md:block">
                  <SortDropdown options={sortOptions} value={sort} onChange={setSort} />
                </div>
                <button
                  type="button"
                  onClick={() => setMobileFilters(true)}
                  aria-label="Open filters"
                  className="flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#F0F0F0] text-black lg:hidden"
                >
                  <SlidersVertical size={16} />
                </button>
              </div>
            </div>

            {error && (
              <p role="alert" className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </p>
            )}

            {loading ? (
              <div className="mt-5 grid grid-cols-2 gap-x-3.5 gap-y-7 md:grid-cols-3 lg:mt-4 lg:gap-x-5 lg:gap-y-9">
                {[0, 1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="animate-pulse">
                    <div className="aspect-square rounded-[20px] bg-black/5" />
                    <div className="mt-3 h-4 w-3/4 rounded bg-black/5" />
                    <div className="mt-2 h-4 w-1/2 rounded bg-black/5" />
                  </div>
                ))}
              </div>
            ) : products.length > 0 ? (
              <div className="mt-5 grid grid-cols-2 gap-x-3.5 gap-y-7 md:grid-cols-3 lg:mt-4 lg:gap-x-5 lg:gap-y-9">
                {products.map((p) => (
                  <ProductCard key={p.id} product={p} />
                ))}
              </div>
            ) : (
              <div className="mt-10 rounded-[20px] bg-[#F0F0F0] px-6 py-16 text-center">
                <p className="text-[16px] font-medium text-black">No products match these filters.</p>
                <button
                  type="button"
                  onClick={clearAllFilters}
                  className="mt-4 h-[44px] cursor-pointer rounded-full bg-black px-6 text-[14px] font-medium text-white"
                >
                  Clear filters
                </button>
              </div>
            )}

            <hr className="mt-7 border-black/10 lg:mt-8" />
            <div className="mt-5">
              <Pagination
                page={page}
                totalPages={totalPages}
                onChange={(p) => {
                  setPage(p)
                  window.scrollTo({ top: 0, behavior: 'smooth' })
                }}
                compact={!isWide}
              />
            </div>
          </section>
        </div>
      </main>
      <Footer />

      {mobileFilters && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Filters">
          <div className="absolute inset-0 bg-black/40" onClick={() => setMobileFilters(false)} />
          <div className="absolute inset-x-0 bottom-0 top-[92px] overflow-y-auto overscroll-contain rounded-t-[20px] bg-white">
            <FilterSidebar {...sidebarProps} variant="sheet" onClose={() => setMobileFilters(false)} />
          </div>
        </div>
      )}
    </div>
  )
}
