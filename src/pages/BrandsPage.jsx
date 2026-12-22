import { useEffect, useState } from 'react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import DressStyle from '../components/home/DressStyle'
import Reviews from '../components/home/Reviews'
import BrandRow from '../components/brands/BrandRow'
import { catalogApi } from '../api/catalogApi'

export default function BrandsPage() {
  const [brands, setBrands] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        const res = await catalogApi.listBrands({ page: 1, page_size: 20 })
        const list = res.items || []
        const enriched = await Promise.all(
          list.map(async (b) => {
            try {
              const prodRes = await catalogApi.listProducts({ brand_id: b.id, page: 1, page_size: 8 })
              return { ...b, products: prodRes.items || [] }
            } catch {
              return { ...b, products: [] }
            }
          }),
        )
        if (active) setBrands(enriched)
      } catch (err) {
        if (active) setError(err.message || 'Unable to load brands.')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [])

  return (
    <div className="min-h-screen overflow-x-clip bg-white text-black">
      <Navbar />
      <main>
        <section className="mx-auto max-w-[1240px] px-4 pb-12 pt-8 lg:px-6 lg:pb-20 lg:pt-12">
          <h1 className="text-center text-[32px] font-bold leading-none text-black lg:text-[48px]">Brands</h1>

          {error && (
            <p role="alert" className="mt-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </p>
          )}

          {loading ? (
            <div className="mt-10 space-y-8">
              {[0, 1].map((i) => (
                <div key={i} className="h-48 animate-pulse rounded-[20px] bg-black/5" />
              ))}
            </div>
          ) : brands.length === 0 ? (
            <p className="mt-12 text-center text-[15px] text-black/50">No brands available yet.</p>
          ) : (
            <div className="mt-10 lg:mt-[90px]">
              {brands.map((b) => (
                <BrandRow key={b.id} brand={b} />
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
