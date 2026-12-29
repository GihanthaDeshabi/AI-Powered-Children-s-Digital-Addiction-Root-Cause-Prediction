import { ArrowRight, CircleCheck, Hourglass, Mic, ShieldAlert, UsersRound, type LucideIcon } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ActivityChart } from '../components/ActivityChart'
import { Portrait } from '../components/Characters'
import { AlertTag, Avatar, CauseBars, Empty, Failed, Loading, StatusTag, buttonClass } from '../components/ui'
import type { Clinician } from '../lib/api'
import { CAUSE, formatDate, plural } from '../lib/domain'
import { useAssessments, useOverview, useTitle } from '../lib/hooks'

function Tile({ to, icon: Icon, value, label, look }: { to: string; icon: LucideIcon; value: number; label: string; look: string }) {
  return (
    <Link to={to} className="panel flex flex-col items-start gap-3 p-4 sm:flex-row sm:items-center sm:gap-4 transition-transform hover:-translate-y-0.5 sm:p-5">
      <span className={`grid size-11 shrink-0 place-items-center rounded-2xl ${look}`}><Icon size={21} aria-hidden /></span>
      <span><span className="block text-2xl leading-tight font-semibold">{value}</span><span className="block text-sm leading-snug text-muted">{label}</span></span>
    </Link>
  )
}

const greeting = () => {
  const hour = new Date().getHours()
  return hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
}

export function OverviewPage({ me }: { me: Clinician }) {
  useTitle('Overview')
  const overview = useOverview()
  const waiting = useAssessments({ status: 'completed', limit: 6 })
  const recent = useAssessments({ limit: 5 })
  const error = overview.error ?? waiting.error ?? recent.error
  if (error) return <Failed error={error} retry={() => void Promise.all([overview.refetch(), waiting.refetch(), recent.refetch()])} />
  if (!overview.data || !waiting.data || !recent.data) return <Loading />
  const data = overview.data
  const queue = [...waiting.data.items].sort((a, b) => Number(b.flagged) - Number(a.flagged))
  return (
    <>
      <header className="hero relative mb-6 overflow-hidden rounded-[2rem] px-6 py-8 sm:px-10 sm:py-10">
        <div className="relative z-10 max-w-lg">
          <h1 className="text-3xl leading-tight sm:text-[2.6rem]">{greeting()}, {me.name.replace(/^(Dr\.?|Prof\.?) /, '$1\u00a0')}</h1>
          <p className="mt-3 text-ink/80 sm:text-lg">
            {data.awaiting_review ? `${plural(data.awaiting_review, 'report')} waiting for your review` : 'No reports are waiting for you'}
            {data.flagged > 0 && `, ${data.flagged} with a safeguarding alert`}.
          </p>
          <Link to="/children" className={`${buttonClass('primary')} mt-6 min-h-12 px-6 text-base`}><Mic size={18} aria-hidden /> Start an interview</Link>
        </div>
        <div className="pointer-events-none absolute right-2 -bottom-1 hidden items-end xl:flex">
          <Portrait id="amara" backdrop={false} lively className="-mr-14 w-48" />
          <Portrait id="leo" mood="happy" backdrop={false} lively className="z-10 w-60" />
          <Portrait id="zara" backdrop={false} lively className="-ml-14 w-48" />
        </div>
      </header>

      <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        <Tile to="/reports?status=completed" icon={Hourglass} value={data.awaiting_review} label="Awaiting review" look="bg-amber-tint text-amber" />
        <Tile to="/reports?status=completed" icon={ShieldAlert} value={data.flagged} label="Safeguarding alerts" look="bg-red-tint text-red" />
        <Tile to="/reports?status=reviewed" icon={CircleCheck} value={data.reviewed} label="Signed off" look="bg-green-tint text-green" />
        <Tile to="/children" icon={UsersRound} value={data.children} label="Children" look="bg-tint text-accent" />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-[1.45fr_1fr]">
        <div className="space-y-6">
          <section className="panel p-3">
            <h2 className="px-4 pt-3 pb-3 text-lg">Waiting for review</h2>
            {queue.length === 0 ? <Empty picture title="You are up to date">New reports appear here when an interview is finished.</Empty> : (
              <ul>
                {queue.map((item) => (
                  <li key={item.id}>
                    <Link to={`/reports/${item.id}`} className="group flex items-center gap-4 rounded-2xl px-4 py-3 hover:bg-sunken">
                      <Avatar avatar={item.child_avatar} name={item.child_name} className="size-13" />
                      <div className="min-w-0 flex-1">
                        <p className="flex flex-wrap items-center gap-x-3 gap-y-1"><span className="font-semibold">{item.child_name}, {item.age}</span>{item.flagged && <AlertTag />}</p>
                        <p className="text-sm text-muted">{CAUSE[item.primary_cause ?? 'uncertain'].name}, {formatDate(item.started_at)}</p>
                      </div>
                      <ArrowRight size={18} className="shrink-0 text-muted transition-transform group-hover:translate-x-1" aria-hidden />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <section className="panel p-3">
            <h2 className="px-4 pt-3 pb-3 text-lg">Latest interviews</h2>
            {recent.data.items.length === 0 ? <Empty title="No interviews yet">Add a child to start the first one.</Empty> : (
              <ul>
                {recent.data.items.map((item) => (
                  <li key={item.id}>
                    <Link to={item.status === 'in_progress' ? `/interview/${item.id}` : `/reports/${item.id}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-2xl px-4 py-2.5 hover:bg-sunken">
                      <Avatar avatar={item.child_avatar} name={item.child_name} className="size-9 text-xs" />
                      <span className="min-w-32 flex-1 font-medium">{item.child_name}</span>
                      <StatusTag status={item.status} />
                      <span className="hidden w-24 text-right text-sm text-muted tabular-nums sm:block">{formatDate(item.started_at)}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
        <div className="space-y-6">
          <section className="panel p-6">
            <h2 className="mb-2 text-lg">Finished interviews per month</h2>
            <ActivityChart data={data.activity} />
          </section>
          <section className="panel p-6">
            <h2 className="text-lg">Main cause per report</h2>
            <p className="mt-1 mb-5 text-sm text-muted">Your own conclusion counts when you changed it.</p>
            <CauseBars values={data.causes} format={String} />
            {!!data.causes.uncertain && <p className="mt-4 text-sm text-muted">{plural(data.causes.uncertain, 'report')} without a clear cause.</p>}
          </section>
        </div>
      </div>
    </>
  )
}
