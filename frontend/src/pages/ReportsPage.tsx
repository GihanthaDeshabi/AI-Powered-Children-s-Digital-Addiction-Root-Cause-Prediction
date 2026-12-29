import { Search } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { AlertTag, Avatar, Button, Empty, Failed, Loading, PageHeader, StatusTag } from '../components/ui'
import { CAUSE, CONFIDENCE, formatDate, plural } from '../lib/domain'
import { useAssessments, useDebounced, useTitle } from '../lib/hooks'

const SIZE = 15

export function ReportsPage() {
  useTitle('Reports')
  const [params, setParams] = useSearchParams()
  const value = (name: string) => params.get(name) ?? ''
  const page = Math.max(1, Number(params.get('page')) || 1)
  const set = (name: string, next: string) =>
    setParams((old) => {
      const copy = new URLSearchParams(old)
      if (next) copy.set(name, next)
      else copy.delete(name)
      if (name !== 'page') copy.delete('page')
      return copy
    }, { replace: true })
  const search = useDebounced(value('search'))
  const list = useAssessments({ search, status: value('status'), cause: value('cause'), limit: SIZE, offset: (page - 1) * SIZE })
  const filtered = !!(value('search') || value('status') || value('cause'))
  return (
    <>
      <PageHeader title="Reports" />
      <div className="mb-5 flex flex-wrap gap-3">
        <div className="relative min-w-56 flex-1 sm:max-w-xs">
          <Search size={18} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted" aria-hidden />
          <input type="search" aria-label="Search by child" placeholder="Search by child" className="field pl-10!" value={value('search')} onChange={(e) => set('search', e.target.value)} />
        </div>
        <select aria-label="Status" className="field w-auto!" value={value('status')} onChange={(e) => set('status', e.target.value)}>
          <option value="">Any status</option><option value="completed">Awaiting review</option><option value="reviewed">Signed off</option><option value="in_progress">In progress</option>
        </select>
        <select aria-label="Cause" className="field w-auto!" value={value('cause')} onChange={(e) => set('cause', e.target.value)}>
          <option value="">Any cause</option>{Object.entries(CAUSE).map(([key, cause]) => <option key={key} value={key}>{cause.name}</option>)}
        </select>
      </div>
      {list.error ? <Failed error={list.error} retry={() => void list.refetch()} /> : !list.data ? <Loading /> : list.data.items.length === 0 ? (
        <div className="panel"><Empty title={filtered ? 'No reports match these filters' : 'No reports yet'} /></div>
      ) : (
        <>
          <div className="panel overflow-x-auto">
            <table className="w-full min-w-[46rem] text-left">
              <thead className="border-b border-line bg-sunken text-sm text-muted">
                <tr>{['Child', 'Cause', 'Confidence', 'Date', 'Status'].map((h) => <th key={h} scope="col" className="px-6 py-3 font-medium">{h}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.data.items.map((item) => (
                  <tr key={item.id} className="relative hover:bg-sunken/60">
                    <td className="px-6 py-3"><span className="flex items-center gap-3"><Avatar avatar={item.child_avatar} name={item.child_name} className="size-10" /><span><Link to={item.status === 'in_progress' ? `/interview/${item.id}` : `/reports/${item.id}`} className="font-semibold after:absolute after:inset-0">{item.child_name}</Link><span className="text-muted">, {item.age}</span></span></span></td>
                    <td className="px-6 py-3.5">{item.status === 'in_progress' ? <span className="text-muted">Not finished</span> : CAUSE[item.clinician_cause ?? item.primary_cause ?? 'uncertain'].name}{item.flagged && <span className="ml-3"><AlertTag /></span>}</td>
                    <td className="px-6 py-3.5 text-muted">{item.clinician_cause && item.clinician_cause !== item.primary_cause ? 'Set by clinician' : item.confidence && CONFIDENCE[item.confidence].split(' ')[0]}</td>
                    <td className="px-6 py-3.5 whitespace-nowrap text-muted tabular-nums">{formatDate(item.started_at)}</td>
                    <td className="px-6 py-3.5"><StatusTag status={item.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex items-center justify-between text-sm text-muted">
            <span>{plural(list.data.total, 'report')}</span>
            {list.data.total > SIZE && (
              <span className="flex items-center gap-3">
                <Button disabled={page === 1} onClick={() => set('page', String(page - 1))}>Previous</Button>
                Page {page} of {Math.ceil(list.data.total / SIZE)}
                <Button disabled={page * SIZE >= list.data.total} onClick={() => set('page', String(page + 1))}>Next</Button>
              </span>
            )}
          </div>
        </>
      )}
    </>
  )
}
