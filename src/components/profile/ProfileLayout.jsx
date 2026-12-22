import Navbar from '../layout/Navbar'
import Footer from '../layout/Footer'
import ProfileSidebar from './ProfileSidebar'

/** Navbar + "My Profile" title + left menu + right content + footer. */
export default function ProfileLayout({ children }) {
  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-12 pt-6 lg:px-6 lg:pb-7 lg:pt-10">
        <h1 className="text-[32px] font-bold leading-none text-black lg:text-[40px]">My Profile</h1>
        <div className="mt-6 flex flex-col gap-5 lg:mt-10 lg:flex-row lg:items-start lg:gap-4">
          <aside className="lg:w-[354px] lg:shrink-0 lg:pt-5">
            <ProfileSidebar />
          </aside>
          <div className="min-w-0 flex-1 space-y-4">{children}</div>
        </div>
      </main>
      <Footer />
    </div>
  )
}
