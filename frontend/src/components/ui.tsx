import { CircleAlert, CircleCheck, CircleDashed, FileCheck, Hourglass, Loader2, ShieldAlert, X } from 'lucide-react'
import { Dialog as Radix } from 'radix-ui'
import { useId, type ButtonHTMLAttributes, type ReactElement, type ReactNode, cloneElement } from 'react'
import type { Cause, Outcome, Status } from '../lib/api'
import { CHARACTER, Portrait, isCharacter } from './Characters'
import { CAUSE, CAUSES, OUTCOME, percent } from '../lib/domain'

const STYLES = {
  primary: 'bg-accent text-on-accent shadow-[0_8px_18px_-8px_var(--accent)] hover:bg-accent-hover',
  secondary: 'border border-line bg-surface text-ink hover:bg-sunken',
  quiet: 'text-muted hover:bg-sunken hover:text-ink',
  danger: 'bg-red text-surface hover:opacity-90',
}
export const buttonClass = (variant: keyof typeof STYLES = 'secondary') =>
  `inline-flex min-h-11 items-center justify-center gap-2 whitespace-nowrap rounded-xl px-4.5 text-sm font-semibold transition-colors disabled:opacity-50 ${STYLES[variant]}`

export function Button({ variant, busy, children, className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: keyof typeof STYLES
  busy?: boolean
}) {
  return (
    <button type="button" {...props} disabled={busy || props.disabled} className={`${buttonClass(variant)} ${className}`}>
      {busy && <Loader2 size={16} className="animate-spin" aria-hidden />}
      {children}
    </button>
  )
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactElement<Record<string, unknown>> }) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold">{label}</label>
      {cloneElement(children, { id, className: 'field', 'aria-describedby': hint ? `${id}-hint` : undefined })}
      {hint && <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted">{hint}</p>}
    </div>
  )
}

export function FormError({ children }: { children?: ReactNode }) {
  if (!children) return null
  return (
    <p role="alert" className="flex items-start gap-2 rounded-xl bg-red-tint px-3.5 py-2.5 text-sm text-red">
      <CircleAlert size={17} className="mt-0.5 shrink-0" aria-hidden /> {children}
    </p>
  )
}

export function Dialog({ open, onClose, title, description, children }: {
  open: boolean; onClose: () => void; title: string; description?: string; children: ReactNode
}) {
  return (
    <Radix.Root open={open} onOpenChange={(value) => !value && onClose()}>
      <Radix.Portal>
        <Radix.Overlay className="fixed inset-0 z-40 bg-[#0c1122]/50 backdrop-blur-[2px]" />
        <Radix.Content
          aria-describedby={description ? undefined : ''}
          className="fixed top-1/2 left-1/2 z-50 max-h-[92dvh] w-[min(34rem,calc(100vw-2rem))] -translate-1/2 overflow-y-auto rounded-3xl bg-surface p-6 shadow-2xl sm:p-7"
        >
          <div className="mb-5 flex items-start justify-between gap-4">
            <div>
              <Radix.Title className="text-xl">{title}</Radix.Title>
              {description && <Radix.Description className="mt-1 text-muted">{description}</Radix.Description>}
            </div>
            <Radix.Close className="-m-2 rounded-lg p-2 text-muted hover:bg-sunken" aria-label="Close"><X size={20} /></Radix.Close>
          </div>
          {children}
        </Radix.Content>
      </Radix.Portal>
    </Radix.Root>
  )
}

export function Confirm({ open, onClose, onConfirm, title, description, action, busy }: {
  open: boolean; onClose: () => void; onConfirm: () => void; title: string; description: string; action: string; busy?: boolean
}) {
  return (
    <Dialog open={open} onClose={onClose} title={title} description={description}>
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="danger" onClick={onConfirm} busy={busy}>{action}</Button>
      </div>
    </Dialog>
  )
}

const tag = 'inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-[13px] font-medium'
export function StatusTag({ status }: { status: Status }) {
  if (status === 'reviewed') return <span className={`${tag} bg-green-tint text-green`}><FileCheck size={16} aria-hidden /> Signed off</span>
  if (status === 'completed') return <span className={`${tag} bg-amber-tint text-amber`}><Hourglass size={16} aria-hidden /> Awaiting review</span>
  return <span className={`${tag} bg-sunken text-muted`}><CircleDashed size={16} aria-hidden /> In progress</span>
}
export function AlertTag() {
  return <span className={`${tag} bg-red-tint text-red`}><ShieldAlert size={15} aria-hidden /> Safeguarding</span>
}
export function OutcomeTag({ outcome }: { outcome: Outcome }) {
  const typical = outcome === 'typical'
  const Icon = typical ? CircleCheck : CircleAlert
  return (
    <span className={`${tag} ${typical ? 'bg-green-tint text-green' : 'bg-amber-tint text-amber'}`}>
      <Icon size={16} aria-hidden /> {OUTCOME[outcome]}
    </span>
  )
}

export function PageHeader({ title, children, actions, picture }: { title: string; children?: ReactNode; actions?: ReactNode; picture?: ReactNode }) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="flex items-center gap-5">{picture}<div>
        <h1 className="text-[2rem] leading-tight">{title}</h1>
        {children && <div className="mt-1.5 max-w-2xl text-muted">{children}</div>}
      </div></div>
      {actions && <div className="no-print flex flex-wrap gap-2">{actions}</div>}
    </header>
  )
}

export function Loading({ label = 'Loading' }: { label?: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-2 py-20 text-muted">
      <Loader2 size={20} className="animate-spin" aria-hidden /> {label}
    </div>
  )
}
export function Failed({ error, retry }: { error: Error; retry?: () => void }) {
  return (
    <div role="alert" className="panel mx-auto max-w-lg p-8 text-center">
      <CircleAlert className="mx-auto mb-3 text-red" aria-hidden />
      <p>{error.message}</p>
      {retry && <Button className="mt-4" onClick={retry}>Try again</Button>}
    </div>
  )
}
export function Empty({ title, children, picture }: { title: string; children?: ReactNode; picture?: boolean }) {
  return (
    <div className="px-6 py-14 text-center">
      {picture && (
        <div className="mb-5 flex justify-center -space-x-4">
          {(['lily', 'kai', 'zara'] as const).map((id) => <Avatar key={id} avatar={id} className="size-16 ring-4 ring-surface" />)}
        </div>
      )}
      <p className="font-semibold">{title}</p>
      {children && <div className="mx-auto mt-1 max-w-md text-muted">{children}</div>}
    </div>
  )
}

/** Horizontal bars in one colour: the length is the value, the label is the identity. */
export function CauseBars({ values, format = percent, max, highlight, order }: {
  values: Partial<Record<string, number>>; format?: (value: number) => string; max?: number; highlight?: Cause | null; order?: Cause[]
}) {
  const causes = order ?? [...CAUSES].sort((a, b) => (values[b] ?? 0) - (values[a] ?? 0))
  const top = max ?? Math.max(...causes.map((c) => values[c] ?? 0), 0.0001)
  return (
    <ul className="space-y-3">
      {causes.map((cause) => {
        const value = values[cause] ?? 0
        return (
          <li key={cause} title={`${CAUSE[cause].name}: ${format(value)}. ${CAUSE[cause].about}`}>
            <div className="mb-1 flex justify-between gap-3 text-sm">
              <span className={cause === highlight ? 'font-semibold' : ''}>{CAUSE[cause].name}</span>
              <span className="tabular-nums text-muted">{format(value)}</span>
            </div>
            <div className="h-2.5 overflow-hidden rounded-r bg-track">
              <div className="h-full rounded-r bg-bar" style={{ width: `${(value / top) * 100}%` }} />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

/** The character a child picked, or the initials of the child until then. */
export function Avatar({ avatar, name = '', className = 'size-11' }: { avatar: string; name?: string; className?: string }) {
  if (isCharacter(avatar)) return <span className={`block shrink-0 overflow-hidden rounded-full ${className}`} title={name && `${name} picked ${CHARACTER[avatar].name}`}><Portrait id={avatar} className="size-full" /></span>
  const initials = name.split(/\s+/).map((part) => part[0]).slice(0, 2).join('').toUpperCase()
  return <span aria-hidden className={`grid shrink-0 place-items-center rounded-full bg-tint text-sm font-semibold text-accent ${className}`}>{initials}</span>
}
