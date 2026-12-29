import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ChevronsUpDown, FileText, KeyRound, LayoutDashboard, LockKeyhole, LogOut, Moon, Scale, Sun, UsersRound } from 'lucide-react'
import { DropdownMenu } from 'radix-ui'
import { useState, type FormEvent } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { toast } from 'sonner'
import { api, type Clinician } from '../lib/api'
import { Button, Dialog, Field, FormError } from './ui'

const LINKS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/children', label: 'Children', icon: UsersRound },
  { to: '/reports', label: 'Reports', icon: FileText },
]
const METHOD = { to: '/method', label: 'How it works', icon: Scale }

function PasswordDialog({ onClose }: { onClose: () => void }) {
  const save = useMutation({
    mutationFn: (body: object) => api.post('/auth/password', body),
    onSuccess: () => {
      toast.success('Password changed. Other devices have been signed out.')
      onClose()
    },
  })
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    save.mutate(Object.fromEntries(new FormData(event.currentTarget)))
  }
  return (
    <Dialog open onClose={onClose} title="Change password">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Current password"><input name="current_password" type="password" autoComplete="current-password" required /></Field>
        <Field label="New password" hint="At least 10 characters."><input name="new_password" type="password" autoComplete="new-password" minLength={10} required /></Field>
        <FormError>{save.error?.message}</FormError>
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" variant="primary" busy={save.isPending}>Change password</Button></div>
      </form>
    </Dialog>
  )
}

export function Shell({ me }: { me: Clinician }) {
  const client = useQueryClient()
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const [password, setPassword] = useState(false)
  const toggleTheme = () => {
    document.documentElement.classList.toggle('dark', !dark)
    localStorage.setItem('theme', dark ? 'light' : 'dark')
    setDark(!dark)
  }
  const signOut = async () => {
    await api.post('/auth/logout').catch(() => null)
    client.clear()
    window.location.assign('/login')
  }
  const item = 'flex cursor-pointer items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm outline-none data-highlighted:bg-sunken'
  const initials = me.name.replace(/^Dr\.?\s+/i, '').split(/\s+/).map((part) => part[0]).slice(0, 2).join('')
  const account = (compact: boolean) => (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger aria-label="Account" className={`flex items-center gap-3 rounded-2xl p-2 text-left hover:bg-sunken ${compact ? '' : 'w-full'}`}>
        <span className="grid size-10 shrink-0 place-items-center rounded-full bg-ink text-sm font-semibold text-surface">{initials}</span>
        {!compact && <><span className="min-w-0 flex-1 text-sm leading-tight"><span className="block truncate font-semibold">{me.name}</span><span className="block truncate text-muted">{me.job_title || me.email}</span></span><ChevronsUpDown size={16} className="text-muted" aria-hidden /></>}
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content align={compact ? 'end' : 'start'} sideOffset={8} className="z-50 w-60 rounded-2xl border border-line bg-surface p-1.5 shadow-xl">
          <p className="truncate px-3 py-2 text-sm text-muted">{me.email}</p>
          <DropdownMenu.Item className={item} onSelect={toggleTheme}>{dark ? <Sun size={17} /> : <Moon size={17} />} {dark ? 'Light mode' : 'Dark mode'}</DropdownMenu.Item>
          <DropdownMenu.Item className={item} onSelect={() => setPassword(true)}><KeyRound size={17} /> Change password</DropdownMenu.Item>
          <DropdownMenu.Item className={item} onSelect={signOut}><LogOut size={17} /> Sign out</DropdownMenu.Item>
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  )
  const brand = (
    <NavLink to="/" className="flex items-center gap-3 font-semibold tracking-tight">
      <img src="/icon.svg" alt="" className="size-10" />
      <span className="leading-tight">Digital Behaviour<br /><span className="text-sm font-medium text-muted">Assessment</span></span>
    </NavLink>
  )
  return (
    <div className="min-h-dvh lg:pl-68 print:pl-0">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-surface focus:p-3">Skip to content</a>
      <aside className="no-print fixed inset-y-0 left-0 z-30 hidden w-68 flex-col border-r border-line bg-surface p-4 lg:flex">
        <div className="px-2 pt-2 pb-8">{brand}</div>
        <nav aria-label="Main" className="space-y-1">
          {[...LINKS, METHOD].map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex min-h-11 items-center gap-3 rounded-xl px-3 font-medium transition-colors ${isActive ? 'bg-tint text-accent' : 'text-muted hover:bg-sunken hover:text-ink'}`}>
              <Icon size={19} aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto">
          <div className="mb-3 rounded-2xl bg-sunken p-4 text-sm [@media(max-height:620px)]:hidden">
            <p className="flex items-center gap-2 font-semibold"><LockKeyhole size={16} className="text-accent" aria-hidden /> Private by design</p>
            <p className="mt-1 text-muted">Voices are turned into text on this computer and never stored.</p>
          </div>
          {account(false)}
        </div>
      </aside>
      <header className="no-print flex h-17 items-center justify-between border-b border-line bg-surface px-4 lg:hidden">{brand}{account(true)}</header>
      <main id="main" className="mx-auto max-w-[76rem] px-4 pt-6 pb-10 sm:px-8 lg:pt-10"><Outlet /></main>
      <footer className="no-print mx-auto max-w-[76rem] px-4 pb-28 text-sm text-muted sm:px-8 lg:pb-10">
        Supports a clinical decision and does not replace one. <NavLink to="/method" className="underline underline-offset-2 hover:text-ink">See how results are calculated</NavLink>
      </footer>
      <nav aria-label="Main" className="no-print fixed inset-x-0 bottom-0 z-30 grid grid-cols-3 border-t border-line bg-surface lg:hidden">
        {LINKS.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex flex-col items-center gap-1 py-2.5 text-xs font-semibold ${isActive ? 'text-accent' : 'text-muted'}`}>
            <Icon size={21} aria-hidden /> {label}
          </NavLink>
        ))}
      </nav>
      {password && <PasswordDialog onClose={() => setPassword(false)} />}
    </div>
  )
}
