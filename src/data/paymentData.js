// Demo data. Replace with data from the backend later.
// Only the last 4 digits of a card are ever kept on the frontend.
export const initialCards = [
  { id: 'c1', holder: 'Marcus Morris', brand: 'visa', last4: '1679', expiry: '09/24', primary: true },
  // The design reuses the Amex logo on the Mastercard rows, so `logo` overrides the brand icon.
  { id: 'c2', holder: 'Jhon Larson', brand: 'mastercard', logo: 'amex', last4: '1290', expiry: '09/24', badge: 'Primary' },
  { id: 'c3', holder: 'Jhon Larson', brand: 'mastercard', logo: 'amex', last4: '1290', expiry: '09/24', badge: 'Primary' },
  { id: 'c4', holder: 'Jhon Larson', brand: 'mastercard', logo: 'amex', last4: '1290', expiry: '09/24', badge: 'Primary' },
]

export const transactions = Array.from({ length: 8 }, (_, i) => ({
  id: `t${i + 1}`,
  method: 'paypal',
  reference: '1452 xxxx xxxx O354',
  date: '2 Jan, 24 - 12:00',
  amount: 55,
}))

export const brandNames = { visa: 'Visa', mastercard: 'Mastercard', amex: 'American Express' }

export const formatMoney = (n) => `$${n.toFixed(2)}`
