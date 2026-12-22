/** Small inline brand logos (no image files needed). */
function Visa() {
  return (
    <svg viewBox="0 0 60 22" className="h-[24px] w-auto" aria-label="Visa" role="img">
      <text
        x="30"
        y="17"
        textAnchor="middle"
        fontFamily="Arial Black, Arial, Helvetica, sans-serif"
        fontWeight="900"
        fontStyle="italic"
        fontSize="19"
        fill="#1A1F71"
      >
        VISA
      </text>
    </svg>
  )
}

function Mastercard() {
  return (
    <svg viewBox="0 0 40 26" className="h-[24px] w-auto" aria-label="Mastercard" role="img">
      <circle cx="14" cy="13" r="11" fill="#EB001B" />
      <circle cx="26" cy="13" r="11" fill="#F79E1B" fillOpacity="0.92" />
    </svg>
  )
}

function Amex() {
  return (
    <svg viewBox="0 0 52 28" className="h-[24px] w-auto" aria-label="American Express" role="img">
      <rect x="1" y="3" width="50" height="22" fill="none" stroke="#1F72CD" strokeWidth="1.2" />
      <text x="26" y="13" textAnchor="middle" fontFamily="Arial, sans-serif" fontWeight="800" fontSize="7.4" fill="#1F72CD">
        AMERICAN
      </text>
      <text x="26" y="21.5" textAnchor="middle" fontFamily="Arial, sans-serif" fontWeight="800" fontSize="7.4" fill="#1F72CD">
        EXPRESS
      </text>
    </svg>
  )
}

export function PayPalMark({ className = 'h-[24px] w-[24px]' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-label="PayPal" role="img">
      <path
        fill="#009CDE"
        d="M21.22 6.92a3.35 3.35 0 0 0-.61-.54c-.01.08-.03.18-.04.26-.93 4.78-4 7.2-9.14 7.2H9.24a.56.56 0 0 0-.55.48l-1.19 7.53H7l-.24 1.52a.56.56 0 0 0 .55.65h3.88c.46 0 .85-.33.92-.79.06-.26.76-4.85.82-5.09a.93.93 0 0 1 .92-.79h.58c3.76 0 6.7-1.53 7.57-5.95.36-1.85.17-3.39-.78-4.47Z"
      />
      <path
        fill="#003087"
        d="M7.08 21.34H2.47a.64.64 0 0 1-.63-.74L4.94.9C5.03.38 5.47 0 6 0h7.46c2.57 0 4.58.54 5.69 1.81 1.01 1.15 1.3 2.42 1.01 4.29-.02.14-.05.29-.08.44-.98 5.05-4.35 6.8-8.65 6.8H9.25c-.53 0-.97.38-1.05.9l-1.12 7.1Z"
      />
    </svg>
  )
}

const logos = { visa: Visa, mastercard: Mastercard, amex: Amex }

/** Grey rounded box with the card brand logo inside. */
export default function CardLogo({ brand, className = '' }) {
  const Logo = logos[brand]
  return (
    <span
      className={`flex h-[44px] w-[76px] shrink-0 items-center justify-center rounded-[4px] bg-[#F5F5F7] ${className}`}
    >
      {Logo ? <Logo /> : null}
    </span>
  )
}
