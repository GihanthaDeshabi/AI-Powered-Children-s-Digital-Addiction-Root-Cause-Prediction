import type { Overview } from '../lib/api'
import { plural } from '../lib/domain'

const short = new Intl.DateTimeFormat('en-GB', { month: 'short', timeZone: 'UTC' })
const long = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' })

/** Finished interviews per month. Every column carries its value, so no axis is needed. */
export function ActivityChart({ data }: { data: Overview['activity'] }) {
  const top = Math.max(...data.map((d) => d.interviews), 1)
  return (
    <ul className="flex h-48 items-stretch gap-2 sm:gap-4">
      {data.map(({ month, interviews }) => {
        const date = new Date(`${month}-01T00:00:00Z`)
        return (
          <li key={month} className="group flex flex-1 flex-col text-center text-sm" title={`${long.format(date)}: ${plural(interviews, 'interview')}`}>
            <div className="flex flex-1 flex-col justify-end border-b border-line">
              <span className={`mb-1 tabular-nums ${interviews ? 'font-semibold' : 'text-muted'}`}>{interviews}</span>
              <span className="mx-auto w-full max-w-10 rounded-t bg-bar transition-opacity group-hover:opacity-80" style={{ height: `${(interviews / top) * 78}%` }} />
            </div>
            <span className="pt-2 text-muted">{short.format(date)}</span>
          </li>
        )
      })}
    </ul>
  )
}
