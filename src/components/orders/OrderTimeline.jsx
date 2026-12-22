// How far the green bar is filled for each stage.
const FILL = ['27%', '73%', '100%']

/** Progress bar with three dots and the step-by-step status text below it. */
export default function OrderTimeline({ stages, currentStage }) {
  return (
    <div>
      {/* progress bar */}
      <div className="px-3 sm:px-[41px]">
        <div className="relative flex h-6 items-center justify-between">
          <div className="absolute inset-x-3 top-1/2 h-[6px] -translate-y-1/2 rounded-full bg-[#E4E8FB]" />
          <div
            className="absolute left-3 top-1/2 h-[6px] -translate-y-1/2 rounded-full bg-[#7FC21B] transition-all"
            style={{ width: `calc((100% - 24px) * ${parseFloat(FILL[currentStage]) / 100})` }}
          />
          {stages.map((s, i) => (
            <span
              key={s.key}
              className={`relative h-6 w-6 rounded-full ${
                i <= currentStage ? 'bg-[#7FC21B] shadow-[0_0_0_2px_rgba(127,194,27,0.18)]' : 'bg-[#E4E8FB]'
              }`}
            />
          ))}
        </div>
        <div className="mt-[10px] flex items-start justify-between text-[14px] leading-[17px]">
          {stages.map((s, i) => (
            <span key={s.key} className={i === currentStage ? 'font-medium text-[#7FC21B]' : 'text-black'}>
              {s.label}
            </span>
          ))}
        </div>
      </div>

      {/* status details */}
      <ol className="mt-[24px] space-y-[24px]">
        {stages.map((s, i) => {
          const reached = i <= currentStage
          return (
            <li key={s.key}>
              <div className="flex items-center justify-between gap-3">
                <p className={`text-[14px] leading-[17px] ${reached ? 'font-medium text-black' : 'text-[#C9CCF2]'}`}>
                  {s.label}
                </p>
                {reached && s.date && (
                  <span className="rounded-[3px] bg-[#F4F5F8] px-[10px] py-[5px] text-[11px] leading-[13px] text-[#4B5068] sm:mr-0">
                    {s.date}
                  </span>
                )}
              </div>
              <p
                className={`mt-[8px] text-[11px] leading-[13px] ${
                  reached ? 'max-w-[470px] text-black' : i === 1 ? 'max-w-[620px] text-[#D3D6F6]' : 'max-w-[330px] text-[#D3D6F6]'
                }`}
              >
                {s.text}
              </p>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
