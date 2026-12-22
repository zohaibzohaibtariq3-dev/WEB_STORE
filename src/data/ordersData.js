import productImg from '../assets/orders-product.jpg'
import customerImg from '../assets/orders-customer.jpg'

// Demo order. Replace with data from the backend later.
export const demoOrder = {
  id: '92287157',
  items: '1 Skirt, 1 Gucci Bag, 1 Glasses',
  image: productImg,
  customer: {
    name: 'Harry Kane',
    avatar: customerImg,
    country: 'Pakistan',
    city: 'Islamabad',
    phone: '+91-800 301 0108',
    address: '43, Electronics City Phase 1, Electronic City',
  },
  // index of the stage the order has reached (0 = Packed)
  currentStage: 2,
  stages: [
    {
      key: 'packed',
      label: 'Packed',
      date: '16 April, 12:31',
      text: 'Your parcel is packed and will be handed over to our delivery partner.',
    },
    {
      key: 'shipped',
      label: 'Shipped',
      date: '16 April, 12:31',
      text: 'Lorem ipsum dolor sit amet, consectetur sadipscing elitr, sed diam nonumy eirmod tempor invidunt ut labore.',
    },
    {
      key: 'delivered',
      label: 'Delivered',
      date: '16 April, 12:31',
      text: 'Lorem ipsum dolor sit amet, consectetur sadipscing elitr, sed diam nonumy eirmod tempor invidunt ut labore.',
    },
  ],
}

// List rows for the "My Orders" page. Replace with backend data later.
const row = (key) => ({
  key,
  id: '92287157',
  items: '1 Skirt, 1 Gucci Bag, 1 Glasses',
  image: productImg,
  count: 3,
})

export const activeOrders = [
  { ...row('a1'), status: 'Packed' },
  { ...row('a2'), status: 'Packed' },
]

export const completeOrders = [row('c1'), row('c2'), row('c3')]

export const orderStatusFilters = [
  { value: 'active', label: 'Active order' },
  { value: 'complete', label: 'Complete orders' },
]

// Demo data for the "Reverse Details" page. Replace with backend data later.
export const demoReturn = {
  steps: ['Pick up/\nDrop off', 'Ship to\nwarehouse', 'Pending review', 'Refund on its\nway', 'Refund\nissued'],
  currentStep: 0,
  message: 'Your refund is being processed',
  reason: 'Item does not fit me',
  refundTo: 'Debit/Credit card',
  refundTime: 'Jan 05,2024',
  amount: '12$',
  requestTime: 'Jan 05, 2024',
  orderNumber: '154422819834369',
  seller: 'ZARA',
}
