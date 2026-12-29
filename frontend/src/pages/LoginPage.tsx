import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { CHARACTERS, Portrait } from '../components/Characters'
import { Button, Field, FormError } from '../components/ui'
import { api, type Clinician } from '../lib/api'
import { useTitle } from '../lib/hooks'

export function LoginPage() {
  useTitle('Sign in')
  const client = useQueryClient()
  const navigate = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const login = useMutation({
    mutationFn: (body: object) => api.post<Clinician>('/auth/login', body),
    onSuccess: (me) => {
      client.setQueryData(['me'], me)
      navigate(from, { replace: true })
    },
  })
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    login.mutate(Object.fromEntries(new FormData(event.currentTarget)))
  }
  return (
    <main className="grid min-h-dvh bg-surface lg:grid-cols-[1fr_1.15fr]">
      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm">
          <img src="/icon.svg" alt="" className="mb-8 size-14" />
          <h1 className="text-4xl leading-[1.1]">Digital Behaviour Assessment</h1>
          <p className="mt-3 mb-8 text-muted">Sign in to your clinic workspace.</p>
          <form onSubmit={submit} className="space-y-5">
            <Field label="E-mail"><input name="email" type="email" autoComplete="username" required autoFocus /></Field>
            <Field label="Password"><input name="password" type="password" autoComplete="current-password" required /></Field>
            <FormError>{login.error?.message}</FormError>
            <Button type="submit" variant="primary" busy={login.isPending} className="min-h-12 w-full text-base">Sign in</Button>
          </form>
        </div>
      </div>
      <div className="hidden p-4 lg:block">
        <div className="hero flex h-full flex-col items-center justify-center gap-10 rounded-[2rem] p-10">
          <div className="grid w-full max-w-xl grid-cols-4 gap-4">
            {CHARACTERS.map((c, i) => (
              <div key={c.id} className={`rise overflow-hidden rounded-3xl shadow-panel ${i % 2 ? 'translate-y-4' : ''}`} style={{ animationDelay: `${i * 60}ms` }}>
                <Portrait id={c.id} mood={i % 3 === 1 ? 'happy' : 'calm'} lively className="w-full" />
              </div>
            ))}
          </div>
          <p className="mt-4 max-w-lg text-center text-3xl leading-tight font-semibold tracking-[-0.02em] text-balance">
            Screen time tells you how long. A conversation tells you why.
          </p>
        </div>
      </div>
    </main>
  )
}
