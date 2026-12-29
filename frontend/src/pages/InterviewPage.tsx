import { useMutation, useQuery } from '@tanstack/react-query'
import { Check, Keyboard, Mic, RotateCcw, Square, Volume2, X } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { CHARACTER, CHARACTERS, Portrait, isCharacter, type CharacterId } from '../components/Characters'
import { Button, Dialog, Failed, FormError, Loading } from '../components/ui'
import { api, type Assessment, type SavedAnswer } from '../lib/api'
import { useAssessment, useTitle } from '../lib/hooks'
import { UNSURE } from '../lib/domain'
import { useRecorder } from '../lib/recorder'

const big = 'inline-flex min-h-14 items-center justify-center gap-2.5 rounded-full px-8 text-lg font-semibold transition-transform active:scale-95 disabled:opacity-50'
const solid = `${big} bg-accent text-white shadow-[0_18px_34px_-14px_#2646d4] hover:bg-accent-hover`
const outline = `${big} bg-white shadow-panel hover:bg-sunken`
const small = 'inline-flex min-h-11 items-center gap-2 rounded-full px-4 font-medium text-ink/80 hover:bg-white hover:text-ink'
function Interview({ assessment, saved }: { assessment: Assessment; saved: SavedAnswer[] }) {
  const navigate = useNavigate()
  const { questions, id } = assessment
  const [answers, setAnswers] = useState<Record<string, string>>(() => Object.fromEntries(saved.map((s) => [s.question_id, s.transcript])))
  const firstOpen = questions.findIndex((q) => !(q.id in answers))
  const [index, setIndex] = useState(firstOpen === -1 ? questions.length : firstOpen)
  const [step, setStep] = useState<'choose' | 'ready' | 'ask' | 'heard'>(isCharacter(assessment.child_avatar) ? 'ready' : 'choose')
  const [friend, setFriend] = useState<CharacterId>(isCharacter(assessment.child_avatar) ? assessment.child_avatar : 'maya')
  const [picked, setPicked] = useState(isCharacter(assessment.child_avatar))
  const [talking, setTalking] = useState(false)
  const [unsure, setUnsure] = useState(false)
  const [typing, setTyping] = useState(false)
  const [typed, setTyped] = useState('')
  const [leaving, setLeaving] = useState(false)
  const stage = useRef<HTMLElement>(null)
  const player = useRef<HTMLAudioElement | null>(null)
  const question = questions[index]

  const hush = useCallback(() => {
    player.current?.pause()
    player.current = null
    setTalking(false)
  }, [])
  const play = (clip: string) => {
    hush()
    const audio = new Audio(`/audio/${clip}.mp3`)
    player.current = audio
    audio.onplaying = () => player.current === audio && setTalking(true)
    audio.onended = () => player.current === audio && setTalking(false)
    void audio.play().catch(() => undefined) // the words are also on the screen
  }
  const say = (questionId: string) => play(`${CHARACTER[friend].voice}/${questionId}`)
  useEffect(() => () => player.current?.pause(), [])

  const choose = useMutation({ mutationFn: (avatar: CharacterId) => api.put(`/children/${assessment.child_id}/avatar`, { avatar }) })
  const send = useMutation({
    mutationFn: ({ questionId, content }: { questionId: string; content: Blob | string }) => {
      const url = `/assessments/${id}/answers/${questionId}`
      if (typeof content === 'string') return api.put<SavedAnswer>(`${url}/text`, { text: content })
      const form = new FormData()
      form.append('audio', content, 'answer')
      return api.put<SavedAnswer>(`${url}/audio`, form)
    },
    onSuccess: (answer) => {
      setAnswers((old) => ({ ...old, [answer.question_id]: answer.transcript }))
      setUnsure(answer.speech_confidence !== null && answer.speech_confidence < UNSURE)
      setTyping(false)
      setTyped('')
      setStep('heard')
    },
  })
  const finish = useMutation({
    mutationFn: () => api.post<Assessment>(`/assessments/${id}/complete`),
    onSuccess: () => navigate(`/reports/${id}`, { replace: true }),
  })
  const recorder = useRecorder({
    onDone: (content) => send.mutate({ questionId: question.id, content }),
    onLevel: (level) => {
      stage.current?.style.setProperty('--level', level.toFixed(3))
    },
  })

  const go = (next: number) => {
    recorder.stop(false)
    send.reset()
    setIndex(next)
    setStep('ask')
    if (questions[next]) say(questions[next].id)
    else hush()
  }
  const record = () => {
    hush()
    send.reset()
    void recorder.start()
  }

  const done = index >= questions.length
  const count = Object.keys(answers).length
  const mood = done ? 'happy' : send.isPending ? 'thinking' : recorder.recording ? 'listening' : step === 'heard' ? 'happy' : 'calm'
  const problem = send.error?.message || recorder.error
  const name = CHARACTER[friend].name
  return (
    <main ref={stage} className="stage flex min-h-dvh flex-col" style={{ ['--friend' as string]: CHARACTER[friend].backdrop[0] }}>
      <header className="flex items-center gap-4 p-4 sm:p-6">
        <div role="progressbar" aria-label="Questions" aria-valuemin={0} aria-valuemax={questions.length} aria-valuenow={Math.min(index, questions.length)} className="mx-auto flex max-w-2xl flex-1 gap-1.5">
          {questions.map((q, i) => <span key={q.id} className={`h-2.5 flex-1 rounded-full transition-colors duration-500 ${step === 'choose' || step === 'ready' ? (q.id in answers ? 'bg-accent' : 'bg-ink/12') : i < index ? 'bg-accent' : i === index ? 'bg-[#ff8f6b]' : 'bg-ink/12'}`} />)}
        </div>
        <button type="button" aria-label="Leave the interview" className="grid size-11 place-items-center rounded-full bg-white/80 shadow-panel hover:bg-white" onClick={() => { recorder.stop(false); hush(); setLeaving(true) }}><X size={20} /></button>
      </header>

      {step === 'choose' && !done ? (
        <div className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center gap-8 px-5 pb-10 text-center">
          <div>
            <h1 className="text-4xl sm:text-5xl">Hi {assessment.child_name.split(' ')[0]}! Pick a friend</h1>
            <p className="mt-3 text-xl text-muted">Who would you like to talk with today?</p>
          </div>
          <div role="radiogroup" aria-label="Friends" className="grid w-full grid-cols-2 gap-4 sm:grid-cols-4 sm:gap-5">
            {CHARACTERS.map((c) => (
              <button
                key={c.id} type="button" role="radio" aria-checked={picked && c.id === friend} aria-label={c.name}
                onClick={() => { setFriend(c.id); setPicked(true); play(`hello/${c.id}`) }}
                className={`flex flex-col overflow-hidden rounded-[1.75rem] bg-white text-left shadow-panel transition-transform hover:-translate-y-1 ${picked && c.id === friend ? 'ring-5 ring-accent' : ''}`}
              >
                <Portrait id={c.id} mood={picked && c.id === friend ? 'happy' : 'calm'} lively talking={talking && c.id === friend} className="aspect-[1/0.88] w-full" />
                <span className="block px-4 pt-3 pb-4"><span className="block text-xl font-semibold">{c.name}</span><span className="block leading-snug text-muted">{c.hello}</span></span>
              </button>
            ))}
          </div>
          <button type="button" className={solid} disabled={!picked} onClick={() => { hush(); choose.mutate(friend); setStep('ready') }}>{picked ? `Talk with ${name}` : 'Tap a friend'}</button>
        </div>
      ) : (
        <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center gap-6 px-5 pb-8 text-center">
          <div className="relative size-[min(36dvh,18.5rem)] shrink-0">
            <span className="halo absolute inset-0 rounded-full bg-accent/10" style={{ ['--reach' as string]: 0.36 }} />
            <span className="halo absolute inset-0 rounded-full bg-accent/15" style={{ ['--reach' as string]: 0.18 }} />
            <span className="absolute inset-0 overflow-hidden rounded-full shadow-[0_24px_50px_-20px_rgb(16_23_46/0.35)] ring-8 ring-white">
              <Portrait id={friend} mood={mood} lively talking={talking} className="size-full" />
            </span>
          </div>

          {step === 'ready' && !done && (
            <>
              <h1 className="text-4xl sm:text-5xl">Hi {assessment.child_name.split(' ')[0]}, I'm {name}!</h1>
              <p className="max-w-xl text-xl text-muted">I have {questions.length} questions about games and screens. There are no wrong answers, and you can skip any question.</p>
              <div className="flex flex-wrap justify-center gap-3">
                <button type="button" className={outline} onClick={() => { hush(); setStep('choose') }}>Pick another friend</button>
                <button type="button" className={solid} onClick={() => go(index)}>{count ? "Let's carry on" : "Let's start"}</button>
              </div>
              <p className="max-w-md text-sm text-muted">For the adult: sit nearby in a quiet room, with the microphone about a hand's width from the child. Voice recordings are not kept.</p>
            </>
          )}

          {done && (
            <>
              <h1 className="text-4xl sm:text-5xl">All done. Thank you!</h1>
              <p className="max-w-xl text-xl text-muted">{count ? 'You can give this back to the grown-up now.' : 'No questions were answered.'}</p>
              <div className="flex flex-wrap justify-center gap-3">
                <button type="button" className={outline} onClick={() => go(count === questions.length ? 0 : Math.max(0, firstOpen))}><RotateCcw size={20} aria-hidden /> {count === questions.length ? 'Go through again' : 'Go back to skipped questions'}</button>
                <button type="button" className={solid} disabled={!count || finish.isPending} onClick={() => finish.mutate()}>{finish.isPending ? 'Preparing the report' : 'Finish and see the report'}</button>
              </div>
              {finish.error && <p role="alert">{finish.error.message}</p>}
            </>
          )}

          {step !== 'ready' && question && (
            <>
              <h1 key={question.id} className="rise max-w-2xl text-3xl leading-tight sm:text-[2.6rem]">{question.text}</h1>
              <div aria-live="polite" className="flex min-h-48 w-full flex-col items-center justify-start gap-4">
                {send.isPending ? <p className="pt-6 text-xl text-muted">{name} is thinking about what you said</p> : step === 'heard' && !recorder.recording ? (
                  <>
                    <div className="rise w-full max-w-xl rounded-3xl bg-white px-6 py-5 shadow-panel">
                      <p className="text-muted">I heard</p>
                      <p className="mt-1 font-voice text-[1.7rem] leading-snug">“{answers[question.id]}”</p>
                    </div>
                    {unsure && <p className="text-lg">I'm not sure I got that right. Can you say it once more?</p>}
                    <div className="flex flex-wrap justify-center gap-3">
                      <button type="button" className={unsure ? solid : outline} onClick={() => { setStep('ask'); say(question.id) }}><RotateCcw size={20} aria-hidden /> Say it again</button>
                      <button type="button" className={unsure ? outline : solid} onClick={() => go(index + 1)}><Check size={22} aria-hidden /> {index + 1 < questions.length ? 'Next question' : 'I am finished'}</button>
                    </div>
                  </>
                ) : recorder.recording ? (
                  <>
                    <button type="button" disabled={recorder.stopping} onClick={() => recorder.stop()} className={`${big} min-h-20 bg-[#c22f26] px-10 text-xl text-white shadow-[0_18px_34px_-14px_#c22f26]`}><Square size={22} fill="currentColor" aria-hidden /> I'm done talking</button>
                    <p className="text-lg text-muted">{name} is listening</p>
                  </>
                ) : (
                  <>
                    <button type="button" onClick={record} className={`${solid} min-h-20 px-11 text-xl`}><Mic size={26} aria-hidden /> Tap and talk</button>
                    {problem && <p role="alert" className="max-w-md rounded-2xl bg-white px-5 py-3 shadow-panel">{problem}</p>}
                    <div className="flex flex-wrap justify-center gap-x-2">
                      <button type="button" className={small} onClick={() => say(question.id)}><Volume2 size={19} aria-hidden /> Hear it again</button>
                      <button type="button" className={small} onClick={() => { hush(); send.reset(); setTyping(true) }}><Keyboard size={19} aria-hidden /> Type instead</button>
                      <button type="button" className={small} onClick={() => go(index + 1)}>Skip</button>
                    </div>
                  </>
                )}
              </div>
            </>
          )}
        </div>
      )}

      <Dialog open={typing} onClose={() => setTyping(false)} title="Type the answer" description={question?.text}>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); send.mutate({ questionId: question.id, content: typed }) }}>
          <textarea aria-label="Answer" className="field voice" rows={3} maxLength={2000} value={typed} onChange={(e) => setTyped(e.target.value)} autoFocus />
          <FormError>{send.error?.message}</FormError>
          <div className="flex justify-end gap-2"><Button onClick={() => setTyping(false)}>Cancel</Button><Button type="submit" variant="primary" disabled={!typed.trim()} busy={send.isPending}>Save answer</Button></div>
        </form>
      </Dialog>
      <Dialog open={leaving} onClose={() => setLeaving(false)} title="Leave the interview?" description="The answers so far are saved. You can continue later from the child's page.">
        <div className="flex justify-end gap-2"><Button onClick={() => setLeaving(false)}>Stay</Button><Button variant="primary" onClick={() => navigate(`/children/${assessment.child_id}`)}>Leave</Button></div>
      </Dialog>
    </main>
  )
}

export function InterviewPage() {
  const { id = '' } = useParams()
  useTitle('Interview')
  const assessment = useAssessment(id)
  const saved = useQuery({ queryKey: ['answers', id], queryFn: () => api.get<SavedAnswer[]>(`/assessments/${id}/answers`), gcTime: 0, staleTime: Infinity })
  const error = assessment.error ?? saved.error
  if (error) return <div className="p-8"><Failed error={error} /></div>
  if (!assessment.data || !saved.data) return <Loading />
  if (assessment.data.status !== 'in_progress') return <Navigate to={`/reports/${id}`} replace />
  return <Interview key={id} assessment={assessment.data} saved={saved.data} />
}
