import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import ProductGallery from '../components/product/ProductGallery'
import ProductInfo from '../components/product/ProductInfo'
import ProductTabs from '../components/product/ProductTabs'
import RelatedProducts from '../components/product/RelatedProducts'
import { catalogApi } from '../api/catalogApi'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'

export default function ProductDetailPage() {
  const { id } = useParams()
  const { addItem } = useCart()
  const toast = useToast()

  const [product, setProduct] = useState(null)
  const [related, setRelated] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        let targetId = id
        if (!targetId) {
          const list = await catalogApi.listProducts({ page: 1, page_size: 1 })
          if (!list.items?.length) throw new Error('No products available.')
          targetId = list.items[0].id
        }
        const data = await catalogApi.getProduct(targetId)
        if (!active) return

        const ordered = [...(data.images || [])].sort((a, b) => Number(!!b.is_primary) - Number(!!a.is_primary))
        const images = ordered.map((img) => img.url).filter(Boolean)
        const formatted = {
          ...data,
          rating: Number(data.average_rating ?? data.rating ?? 0),
          price: Number(data.final_price ?? data.price ?? 0),
          reviewCount: Number(data.total_reviews || 0),
          images: images.length ? images : data.primary_image_url ? [data.primary_image_url] : [],
          colors: (data.colors || []).map((color, index) => ({
            id: color.id ?? index,
            label: color.name ?? String(color),
            hex: color.hex_code ?? color.hex ?? color.code ?? '#888888',
          })),
          sizes: data.sizes || [],
          badge: data.discount_percent > 0 ? `${data.discount_percent}% OFF` : '',
        }
        setProduct(formatted)

        catalogApi.getRelatedProducts(data.id, 4)
          .then((rel) => { if (active) setRelated(rel) })
          .catch(() => { if (active) setRelated([]) })
      } catch (err) {
        if (active) setError(err.message || 'Product not found')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [id])

  async function handleAddToCart({ colorId, colorLabel, sizeId, sizeLabel, qty }) {
    if (!product) return
    try {
      await addItem(
        {
          productId: product.id,
          id: product.id,
          name: product.name,
          image: product.images?.[0] || product.primary_image_url || '',
          price: product.price,
          color: colorLabel,
          colorId,
          size: sizeLabel,
          sizeId,
        },
        qty,
      )
      toast.success(`Added ${product.name} to your cart`)
    } catch (err) {
      toast.error(err.message || 'Could not add item to cart')
    }
  }

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-8 lg:px-6 lg:pb-24">
        {loading ? (
          <div className="py-16">
            <div className="grid gap-8 lg:grid-cols-2">
              <div className="aspect-square animate-pulse rounded-[20px] bg-black/5" />
              <div className="space-y-4">
                <div className="h-10 w-2/3 animate-pulse rounded bg-black/5" />
                <div className="h-6 w-1/3 animate-pulse rounded bg-black/5" />
                <div className="h-24 w-full animate-pulse rounded bg-black/5" />
              </div>
            </div>
          </div>
        ) : error || !product ? (
          <div className="py-20 text-center">
            <p className="text-lg font-medium text-black/70">{error || 'Product not found'}</p>
            <Link to="/category" className="mt-4 inline-block rounded-full bg-black px-6 py-2.5 text-sm font-medium text-white">
              Browse Products
            </Link>
          </div>
        ) : (
          <>
            <nav aria-label="Breadcrumb" className="flex items-center gap-2 py-5 text-[14px] text-black/60 lg:py-6 lg:text-[16px]">
              <Link to="/" className="transition hover:text-black">Home</Link>
              <ChevronRight size={16} />
              <Link to="/category" className="transition hover:text-black">Shop</Link>
              <ChevronRight size={16} />
              <span className="truncate text-black">{product.name}</span>
            </nav>

            <section className="mt-1 flex flex-col gap-6 lg:flex-row lg:gap-10">
              {product.images.length > 0 ? (
                <ProductGallery images={product.images} name={product.name} badge={product.badge} />
              ) : (
                <div className="flex aspect-square w-full items-center justify-center rounded-[20px] bg-[#F0EEED] text-black/40 lg:w-[48%]">
                  No image available
                </div>
              )}
              <ProductInfo product={product} onAddToCart={handleAddToCart} />
            </section>

            <ProductTabs
              product={product}
              totalCount={product.reviewCount}
              onReviewSubmitted={() => toast.success('Thanks for your valuable feedback')}
            />
            <RelatedProducts products={related} />
          </>
        )}
      </main>
      <Footer />
    </div>
  )
}
