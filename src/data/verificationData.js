/**
 * Mock data for identity verification account types and available countries.
 * Replace with API responses when backend endpoints are integrated.
 */

export const ACCOUNT_TYPES = [
  { value: 'buyer', label: 'Buyer Account' },
  { value: 'seller', label: 'Seller / Merchant Account' },
  { value: 'business', label: 'Business Account' },
]

export const AVAILABLE_COUNTRIES = [
  { code: 'NG', name: 'Nigeria', stripes: ['#008751', '#FFFFFF', '#008751'], orientation: 'vertical' },
  { code: 'KE', name: 'Kenya', stripes: ['#111111', '#BB0000', '#006600'], orientation: 'horizontal' },
  { code: 'GH', name: 'Ghana', stripes: ['#CF0921', '#FCD20F', '#006B3F'], orientation: 'horizontal' },
  { code: 'ZA', name: 'South Africa', stripes: ['#E03C31', '#007749', '#001489'], orientation: 'horizontal' },
  { code: 'ET', name: 'Ethiopia', stripes: ['#078930', '#FCDD09', '#DA121A'], orientation: 'horizontal' },
  { code: 'EG', name: 'Egypt', stripes: ['#CE1126', '#FFFFFF', '#111111'], orientation: 'horizontal' },
  { code: 'MA', name: 'Morocco', stripes: ['#C1272D', '#006233', '#C1272D'], orientation: 'horizontal' },
  { code: 'TZ', name: 'Tanzania', stripes: ['#1EB53A', '#FCD116', '#00A3DD'], orientation: 'horizontal' },
  { code: 'UG', name: 'Uganda', stripes: ['#111111', '#FCDC04', '#D90000'], orientation: 'horizontal' },
  { code: 'RW', name: 'Rwanda', stripes: ['#00A1DE', '#FAD201', '#20603D'], orientation: 'horizontal' },
  { code: 'SN', name: 'Senegal', stripes: ['#00853F', '#FDEF42', '#E31B23'], orientation: 'vertical' },
  { code: 'CM', name: 'Cameroon', stripes: ['#007A5E', '#CE1126', '#FCD116'], orientation: 'vertical' },
]
