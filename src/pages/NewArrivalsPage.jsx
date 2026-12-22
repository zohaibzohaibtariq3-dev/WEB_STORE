import { useEffect, useState } from 'react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import ProductCard from '../components/home/ProductCard'
import DressStyle from '../components/home/DressStyle'
import Reviews from '../components/home/Reviews'
import { catalogApi } from '../api/catalogApi'

export default function NewArrivalsPage() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        const items = await catalogApi.getNewArrivals(20)
        if (items.length > 0) {
          if (active) setProducts(items)
        } else {
          const fallback = await catalogApi.listProducts({ page: 1, page_size: 20, sort: 'newest' })
          if (active) setProducts(fallback.items || [])
        }
      } catch (err) {
        if (active) setError(err.message || 'Unable to load new arrivals.')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [])

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main>
        <section className="mx-auto max-w-[1240px] px-4 pb-12 pt-8 lg:px-6 lg:pb-20 lg:pt-12">
          <h1 className="text-center text-[32px] font-bold leading-none text-black lg:text-[48px]">New Arrivals</h1>

          {error && (
            <p role="alert" className="mt-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </p>
          )}

          {loading ? (
            <div className="mt-8 grid grid-cols-2 gap-x-3.5 gap-y-7 md:grid-cols-3 lg:mt-12 lg:grid-cols-4 lg:gap-x-5 lg:gap-y-9">
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="animate-pulse">
                  <div className="aspect-square rounded-[20px] bg-black/5" />
                  <div className="mt-3 h-4 w-3/4 rounded bg-black/5" />
                  <div className="mt-2 h-4 w-1/2 rounded bg-black/5" />
                </div>
              ))}
            </div>
          ) : products.length === 0 ? (
            <p className="mt-12 text-center text-[15px] text-black/50">No new arrivals available yet.</p>
          ) : (
            <div className="mt-8 grid grid-cols-2 gap-x-3.5 gap-y-7 md:grid-cols-3 lg:mt-12 lg:grid-cols-4 lg:gap-x-5 lg:gap-y-9">
              {products.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          )}
        </section>

        <DressStyle />
        <Reviews />
      </main>
      <Footer />
    </div>
  )
}
