import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import AlertToast from '../components/common/AlertToast'
import ProductGallery from '../components/product/ProductGallery'
import ProductInfo from '../components/product/ProductInfo'
import ProductTabs from '../components/product/ProductTabs'
import RelatedProducts from '../components/product/RelatedProducts'
import { product, relatedProducts } from '../data/productData'

export default function ProductDetailPage() {
  const [toast, setToast] = useState('')
  const closeToast = useCallback(() => setToast(''), [])

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-8 lg:px-6 lg:pb-24">
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 py-5 text-[14px] text-black/60 lg:py-6 lg:text-[16px]">
          <Link to="/" className="transition hover:text-black">Home</Link>
          <ChevronRight size={16} />
          <a href="/#top-selling" className="transition hover:text-black">Shop</a>
          <ChevronRight size={16} />
          <span className="flex items-center gap-2 md:hidden">
            <a href="/#top-selling" className="transition hover:text-black">Men</a>
            <ChevronRight size={16} />
          </span>
          <span className="text-black">T-shirts</span>
        </nav>

        <section className="mt-1 flex flex-col gap-6 lg:flex-row lg:gap-10">
          <ProductGallery images={product.images} name={product.name} badge={product.badge} />
          <ProductInfo product={product} onAddToCart={() => setToast('Added to cart')} />
        </section>

        <ProductTabs
          productName={product.name}
          totalCount={product.reviewCount}
          onReviewSubmitted={() => setToast('Thanks for your valuable feedback 😍')}
        />
        <RelatedProducts products={relatedProducts} />
      </main>
      <Footer />
      <AlertToast open={!!toast} message={toast} onClose={closeToast} />
    </div>
  )
}
