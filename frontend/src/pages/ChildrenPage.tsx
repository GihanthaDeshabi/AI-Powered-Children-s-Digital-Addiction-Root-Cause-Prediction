import { useMutation } from '@tanstack/react-query'
import { Mic, Plus, Search } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { ChildForm } from '../components/ChildForm'
import { Avatar, Button, Empty, Failed, Loading, PageHeader } from '../components/ui'
import { api, type Assessment } from '../lib/api'
import { CAUSE, formatDate, plural } from '../lib/domain'
import { useChildren, useDebounced, useTitle } from '../lib/hooks'

export function useStartInterview() {
  const navigate = useNavigate()
  return useMutation({
    mutationFn: (childId: string) => api.post<Assessment>('/assessments', { child_id: childId }),
    onSuccess: (assessment) => navigate(`/interview/${assessment.id}`),
    onError: (error) => toast.error(error.message),
  })
}

export function ChildrenPage() {
  useTitle('Children')
  const [search, setSearch] = useState('')
  const [adding, setAdding] = useState(false)
  const navigate = useNavigate()
  const children = useChildren(useDebounced(search))
  const start = useStartInterview()
  return (
    <>
      <PageHeader title="Children" actions={<Button variant="primary" onClick={() => setAdding(true)}><Plus size={18} aria-hidden /> Add a child</Button>} />
      <div className="relative mb-6 max-w-sm">
        <Search size={18} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted" aria-hidden />
        <input type="search" aria-label="Search by name" placeholder="Search by name" className="field pl-10!" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      {children.error ? <Failed error={children.error} retry={() => void children.refetch()} /> : !children.data ? <Loading /> : (
        children.data.length === 0 ? (
          <div className="panel">{search ? <Empty title={`No child matches “${search}”`} /> : <Empty picture title="No children yet">Add a child and record the parents' consent to start an interview.</Empty>}</div>
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {children.data.map((child) => (
              <li key={child.id} className="panel relative flex flex-col p-5 transition-transform hover:-translate-y-0.5">
                <div className="flex items-center gap-4">
                  <Avatar avatar={child.avatar} name={child.name} className="size-16 text-lg" />
                  <div className="min-w-0">
                    <Link to={`/children/${child.id}`} className="text-lg leading-snug font-semibold after:absolute after:inset-0 after:rounded-3xl">{child.name}</Link>
                    <p className="text-sm text-muted">{child.age} years, with {child.guardian_name}</p>
                  </div>
                </div>
                <div className="mt-5 mb-5 flex-1 border-t border-line pt-4 text-sm">
                  {child.last_assessment_at && child.last_cause
                    ? <><p className="font-semibold">{CAUSE[child.last_cause].name}</p><p className="text-muted">{plural(child.assessment_count, 'report')}, last on {formatDate(child.last_assessment_at)}</p></>
                    : <p className="text-muted">No reports yet</p>}
                </div>
                <Button className="relative z-10 w-full" onClick={() => start.mutate(child.id)} busy={start.isPending && start.variables === child.id} aria-label={`${child.open_assessment_id ? 'Continue' : 'Start'} interview with ${child.name}`}>
                  <Mic size={16} aria-hidden /> {child.open_assessment_id ? 'Continue interview' : 'Start interview'}
                </Button>
              </li>
            ))}
          </ul>
        )
      )}
      {adding && <ChildForm onClose={() => setAdding(false)} onSaved={(child) => navigate(`/children/${child.id}`)} />}
    </>
  )
}
