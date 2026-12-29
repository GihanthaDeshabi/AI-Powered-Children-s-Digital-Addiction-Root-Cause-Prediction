import { useMutation } from '@tanstack/react-query'
import type { FormEvent } from 'react'
import { api, type Child } from '../lib/api'
import { today } from '../lib/domain'
import { CHARACTERS, Portrait } from './Characters'
import { Button, Dialog, Field, FormError } from './ui'

const ring = 'block cursor-pointer overflow-hidden rounded-full ring-offset-2 ring-offset-surface transition-shadow hover:ring-2 hover:ring-line has-checked:ring-3 has-checked:ring-accent has-focus-visible:ring-3 has-focus-visible:ring-ink'

export function ChildForm({ child, onClose, onSaved }: { child?: Child; onClose: () => void; onSaved: (child: Child) => void }) {
  const save = useMutation({
    mutationFn: (body: object) => (child ? api.put<Child>(`/children/${child.id}`, body) : api.post<Child>('/children', body)),
    onSuccess: onSaved,
  })
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    save.mutate(Object.fromEntries(new FormData(event.currentTarget)))
  }
  return (
    <Dialog open onClose={onClose} title={child ? 'Edit details' : 'Add a child'} description={child ? undefined : 'The interview is made for children aged 3 to 12.'}>
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Child's name"><input name="name" defaultValue={child?.name} maxLength={120} required autoFocus /></Field>
          <Field label="Date of birth"><input name="date_of_birth" type="date" max={today()} defaultValue={child?.date_of_birth} required /></Field>
          <Field label="Parent or guardian"><input name="guardian_name" defaultValue={child?.guardian_name} maxLength={120} required /></Field>
          <Field label="Consent given on"><input name="consent_date" type="date" max={today()} defaultValue={child?.consent_date} required /></Field>
        </div>
        <fieldset>
          <legend className="mb-1 text-sm font-semibold">Interview friend</legend>
          <div className="grid grid-cols-5 gap-3 py-1 sm:grid-cols-9">
            <label className={`${ring} grid aspect-square place-items-center bg-sunken text-center text-xs leading-tight font-medium text-muted`}>
              <input type="radio" name="avatar" value="" defaultChecked={!child?.avatar} className="sr-only" aria-label="The child picks" /><span aria-hidden>Child picks</span>
            </label>
            {CHARACTERS.map((c) => (
              <label key={c.id} className={ring} title={c.name}>
                <input type="radio" name="avatar" value={c.id} defaultChecked={child?.avatar === c.id} className="sr-only" aria-label={c.name} />
                <Portrait id={c.id} className="w-full" />
              </label>
            ))}
          </div>
        </fieldset>
        <Field label="Background (optional)" hint="Reason for referral or anything useful to know."><textarea name="background" rows={3} maxLength={4000} defaultValue={child?.background} /></Field>
        <FormError>{save.error?.message}</FormError>
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" variant="primary" busy={save.isPending}>{child ? 'Save changes' : 'Add child'}</Button></div>
      </form>
    </Dialog>
  )
}
