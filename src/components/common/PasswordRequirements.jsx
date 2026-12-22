import { CircleCheck } from 'lucide-react'

/**
 * Reusable checklist that turns green as each requirement is satisfied.
 * requirements: [{ id, label, met }]
 */
export default function PasswordRequirements({ requirements = [], className = '' }) {
  return (
    <ul className={`space-y-3 ${className}`} aria-label="Password requirements">
      {requirements.map((item) => (
        <li key={item.id} className="flex items-center gap-2.5">
          <CircleCheck
            size={16}
            strokeWidth={1.6}
            className={`shrink-0 transition-colors ${
              item.met ? 'text-[#8CC63E]' : 'text-[#C4C7CE]'
            }`}
          />
          <span
            className={`text-[12.5px] transition-colors ${
              item.met ? 'text-[#4B5563]' : 'text-[#6B7280]'
            }`}
          >
            {item.label}
          </span>
        </li>
      ))}
    </ul>
  )
}
