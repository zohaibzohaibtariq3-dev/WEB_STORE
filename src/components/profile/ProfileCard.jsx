/** White rounded card used for every section on the profile pages. */
export default function ProfileCard({ children, className = '' }) {
  return (
    <section
      className={`rounded-[10px] bg-white px-5 py-5 shadow-[0_0_0_1px_rgba(0,0,0,0.04),0_2px_10px_rgba(0,0,0,0.05)] sm:px-6 ${className}`}
    >
      {children}
    </section>
  )
}
