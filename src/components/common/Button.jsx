/**
 * Reusable button component for Afriva UI actions.
 */
export default function Button({
  children,
  type = 'button',
  variant = 'primary',
  fullWidth = false,
  disabled = false,
  className = '',
  ...props
}) {
  const baseStyles =
    'inline-flex items-center justify-center rounded-[6px] text-[14.5px] font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#8CC63E]/50 cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed'

  const variantStyles = {
    primary:
      'h-[48px] px-5 bg-[#8CC63E] text-white shadow-[0_10px_24px_-4px_rgba(140,198,62,0.48)] hover:bg-[#7FB734] active:bg-[#74AA2E]',
    secondary:
      'h-[48px] px-5 bg-white text-[#1A1A1A] border border-[#EAEAEA] hover:bg-[#F9FAFB]',
  }

  return (
    <button
      type={type}
      disabled={disabled}
      className={`${baseStyles} ${variantStyles[variant] || variantStyles.primary} ${
        fullWidth ? 'w-full' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}
