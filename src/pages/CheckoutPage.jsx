import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Check, ChevronRight, ShoppingCart } from 'lucide-react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import OrderSummary from '../components/cart/OrderSummary'
import FormField from '../components/checkout/FormField'
import PaymentMethods from '../components/checkout/PaymentMethods'
import { useCart } from '../context/CartContext'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { ordersApi } from '../api/ordersApi'
import { accountApi } from '../api/accountApi'

const fields = [
  { id: 'firstName', label: 'First Name', required: true, autoComplete: 'given-name' },
  { id: 'lastName', label: 'Last Name', required: true, autoComplete: 'family-name' },
  { id: 'company', label: 'Company Name', autoComplete: 'organization' },
  { id: 'street', label: 'Street Address', required: true, autoComplete: 'street-address' },
  { id: 'apartment', label: 'Apartment, floor, etc. (optional)', autoComplete: 'address-line2' },
  { id: 'city', label: 'Town/City', required: true, autoComplete: 'address-level2' },
  { id: 'postalCode', label: 'Postal Code', required: true, autoComplete: 'postal-code' },
  { id: 'phone', label: 'Phone Number', required: true, type: 'tel', autoComplete: 'tel', inputMode: 'tel' },
  { id: 'email', label: 'Email Address', required: true, type: 'email', autoComplete: 'email' },
]

const emptyForm = Object.fromEntries(fields.map((f) => [f.id, '']))

function validate(form) {
  const errors = {}
  fields.forEach((f) => {
    if (f.required && !form[f.id].trim()) errors[f.id] = `${f.label} is required.`
  })
  if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) errors.email = 'Please enter a valid email address.'
  if (form.phone && !/^[+\d][\d\s()-]{6,}$/.test(form.phone)) errors.phone = 'Please enter a valid phone number.'
  return errors
}

export default function CheckoutPage() {
  const { items, summary, applyPromo, refreshCart } = useCart()
  const { user } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [form, setForm] = useState({
    ...emptyForm,
    firstName: user?.first_name || '',
    lastName: user?.last_name || '',
    phone: user?.phone_number || '',
    email: user?.email || '',
  })
  const [countryId, setCountryId] = useState(user?.country_id || '')
  const [countries, setCountries] = useState([])
  const [savedAddresses, setSavedAddresses] = useState([])
  const [selectedAddressId, setSelectedAddressId] = useState(null)
  const [shippingMethods, setShippingMethods] = useState([])
  const [shippingMethod, setShippingMethod] = useState('')
  const [errors, setErrors] = useState({})
  const [saveAddress, setSaveAddress] = useState(true)
  const [payment, setPayment] = useState('cod')
  const [placing, setPlacing] = useState(false)

  useEffect(() => {
    let active = true
    Promise.all([
      ordersApi.getCheckoutSummary().catch(() => null),
      accountApi.listAddresses().catch(() => []),
      accountApi.listCountries().catch(() => []),
    ]).then(([checkoutSummary, addrs, countryList]) => {
      if (!active) return
      setCountries(countryList || [])
      if (countryList?.length && !countryId) {
        setCountryId(user?.country_id || countryList[0].id)
      }
      setSavedAddresses(addrs || [])
      const defaultAddr = checkoutSummary?.address || addrs?.find((a) => a.is_default) || addrs?.[0]
      if (defaultAddr) {
        setSelectedAddressId(defaultAddr.id)
      }
      if (checkoutSummary?.shipping_methods?.length) {
        setShippingMethods(checkoutSummary.shipping_methods)
        setShippingMethod(
          checkoutSummary.selected_shipping_method || checkoutSummary.shipping_methods[0].code,
        )
      }
    })
    return () => { active = false }
  }, [user])

  const onChange = (e) => {
    const { name, value } = e.target
    setForm((f) => ({ ...f, [name]: value }))
    if (errors[name]) setErrors((er) => ({ ...er, [name]: undefined }))
  }

  const placeOrder = async (e) => {
    e.preventDefault()
    if (placing) return

    let addressId = selectedAddressId
    if (!addressId) {
      const found = validate(form)
      if (!countryId) found.countryId = 'Country is required.'
      setErrors(found)
      const firstError = Object.keys(found)[0]
      if (firstError) {
        document.getElementById(firstError)?.focus()
        return
      }
    }

    setPlacing(true)
    try {
      if (!addressId) {
        const created = await accountApi.createAddress({
          first_name: form.firstName.trim(),
          last_name: form.lastName.trim(),
          company_name: form.company.trim() || null,
          street_address: form.street.trim(),
          apartment: form.apartment.trim() || null,
          city: form.city.trim(),
          country_id: Number(countryId),
          postal_code: form.postalCode.trim(),
          phone: form.phone.trim(),
          is_default: saveAddress,
        })
        addressId = created.id
      }

      const order = await ordersApi.placeOrder({
        address_id: addressId,
        payment_method: payment,
        shipping_method: shippingMethod || undefined,
      })

      await refreshCart()

      if (order?.payment?.checkout_url) {
        window.location.href = order.payment.checkout_url
        return
      }

      toast.success(`Order ${order.order_number} placed successfully!`)
      navigate(`/profile/orders/${order.id}`)
    } catch (err) {
      toast.error(err.message || 'Failed to place order. Please try again.')
    } finally {
      setPlacing(false)
    }
  }

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-12 lg:px-6 lg:pb-20">
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 py-5 text-[14px] text-black/60 lg:py-6 lg:text-[16px]">
          <Link to="/" className="transition hover:text-black">Home</Link>
          <ChevronRight size={16} />
          <Link to="/cart" className="transition hover:text-black">Cart</Link>
          <ChevronRight size={16} />
          <span className="text-black">Checkout</span>
        </nav>

        <h1 className="text-[32px] font-bold leading-none text-black lg:text-[40px]">Checkout</h1>

        {items.length === 0 ? (
          <div className="mt-6 flex flex-col items-center rounded-[20px] border border-black/10 px-6 py-16 text-center">
            <ShoppingCart size={40} className="text-black/30" />
            <p className="mt-4 text-[18px] font-bold text-black">Nothing to checkout</p>
            <p className="mt-1 text-[14px] text-black/60">Your cart is empty. Add some products first.</p>
            <Link
              to="/category"
              className="mt-6 flex h-[48px] items-center rounded-full bg-[#8CC63E] px-8 text-[14px] font-medium text-white transition hover:brightness-95"
            >
              Continue Shopping
            </Link>
          </div>
        ) : (
          <div className="mt-5 flex flex-col gap-10 lg:mt-6 lg:flex-row lg:items-start lg:gap-20">
            <form id="checkout-form" noValidate onSubmit={placeOrder} className="min-w-0 lg:flex-[655]">
              {savedAddresses.length > 0 && (
                <div className="mb-8">
                  <h2 className="mb-3 text-[16px] font-semibold text-black">Saved Shipping Addresses</h2>
                  <div className="space-y-3">
                    {savedAddresses.map((addr) => (
                      <label
                        key={addr.id}
                        className={`flex cursor-pointer items-start gap-3 rounded-[12px] border p-4 transition ${
                          selectedAddressId === addr.id ? 'border-[#8CC63E] bg-[#F4FCE8]/50' : 'border-black/10'
                        }`}
                      >
                        <input
                          type="radio"
                          name="savedAddress"
                          checked={selectedAddressId === addr.id}
                          onChange={() => setSelectedAddressId(addr.id)}
                          className="mt-1"
                        />
                        <div className="text-[14px]">
                          <p className="font-semibold text-black">
                            {addr.first_name} {addr.last_name}
                            {addr.is_default && (
                              <span className="ml-2 rounded bg-black/10 px-2 py-0.5 text-[11px] font-medium">Default</span>
                            )}
                          </p>
                          <p className="text-black/60">
                            {addr.street_address}{addr.apartment ? `, ${addr.apartment}` : ''}, {addr.city} {addr.postal_code}
                          </p>
                          <p className="text-black/60">{addr.phone}</p>
                        </div>
                      </label>
                    ))}
                    <label
                      className={`flex cursor-pointer items-center gap-3 rounded-[12px] border p-4 transition ${
                        selectedAddressId === null ? 'border-[#8CC63E] bg-[#F4FCE8]/50' : 'border-black/10'
                      }`}
                    >
                      <input
                        type="radio"
                        name="savedAddress"
                        checked={selectedAddressId === null}
                        onChange={() => setSelectedAddressId(null)}
                      />
                      <span className="text-[14px] font-medium">Use a new shipping address</span>
                    </label>
                  </div>
                </div>
              )}

              {selectedAddressId === null && (
                <>
                  <div className="space-y-6 lg:-mt-2 lg:space-y-[26px]">
                    {fields.map(({ id, ...f }) => (
                      <FormField key={id} id={id} value={form[id]} onChange={onChange} error={errors[id]} {...f} />
                    ))}
                    <div>
                      <label htmlFor="countryId" className="mb-2 block text-[14px] text-black/60 sm:text-[16px]">
                        Country<span className="text-[#FF3333]">*</span>
                      </label>
                      <select
                        id="countryId"
                        value={countryId}
                        onChange={(e) => setCountryId(e.target.value)}
                        className="h-[50px] w-full rounded-[6px] bg-[#F5F5F5] px-4 text-[14px] text-black outline-none sm:text-[16px]"
                      >
                        <option value="">Select country</option>
                        {countries.map((c) => (
                          <option key={c.id} value={c.id}>{c.name}</option>
                        ))}
                      </select>
                      {errors.countryId && <p className="mt-1 text-xs text-[#FF3333]">{errors.countryId}</p>}
                    </div>
                  </div>

                  <label className="mt-8 flex w-fit cursor-pointer items-center gap-4 lg:mt-9">
                    <input
                      type="checkbox"
                      checked={saveAddress}
                      onChange={(e) => setSaveAddress(e.target.checked)}
                      className="peer sr-only"
                    />
                    <span
                      aria-hidden="true"
                      className={`flex h-6 w-6 items-center justify-center rounded-full transition peer-focus-visible:ring-2 peer-focus-visible:ring-black/30 ${
                        saveAddress ? 'bg-[#8CC63E] text-white' : 'border-[1.5px] border-black/30'
                      }`}
                    >
                      {saveAddress && <Check size={14} strokeWidth={3} />}
                    </span>
                    <span className="text-[14px] text-black sm:text-[16px]">Save Address to my profile</span>
                  </label>
                </>
              )}

              {shippingMethods.length > 0 && (
                <div className="mt-8">
                  <h2 className="mb-3 text-[16px] font-semibold text-black">Shipping Method</h2>
                  <div className="space-y-2.5">
                    {shippingMethods.map((m) => (
                      <label
                        key={m.code}
                        className={`flex cursor-pointer items-center justify-between rounded-[12px] border p-3.5 text-[14px] ${
                          shippingMethod === m.code ? 'border-[#8CC63E] bg-[#F4FCE8]/40' : 'border-black/10'
                        }`}
                      >
                        <span className="flex items-center gap-3">
                          <input
                            type="radio"
                            name="shippingMethod"
                            checked={shippingMethod === m.code}
                            onChange={() => setShippingMethod(m.code)}
                          />
                          <span>
                            <span className="font-medium text-black">{m.name}</span>
                            {m.estimated_days && <span className="ml-2 text-xs text-black/50">({m.estimated_days})</span>}
                          </span>
                        </span>
                        <span className="font-semibold">${Number(m.fee ?? m.base_fee ?? 0).toFixed(2)}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}
            </form>

            <div className="lg:flex-[505]">
              <OrderSummary
                summary={summary}
                onApplyPromo={applyPromo}
                ctaLabel={placing ? 'Placing Order…' : 'Place Order'}
                ctaType="submit"
                ctaForm="checkout-form"
                ctaDisabled={placing}
              >
                <PaymentMethods value={payment} onChange={setPayment} />
              </OrderSummary>
            </div>
          </div>
        )}
      </main>
      <Footer />
    </div>
  )
}
