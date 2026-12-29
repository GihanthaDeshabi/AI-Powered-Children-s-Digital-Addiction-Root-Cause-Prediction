import { useQuery } from '@tanstack/react-query'
import { BookOpenText, CircleSlash, Mic, Sigma, SlidersHorizontal } from 'lucide-react'
import { Failed, Loading, PageHeader } from '../components/ui'
import { api, type Confidence, type Metrics } from '../lib/api'
import { CAUSE, CONFIDENCE, formatDate, percent } from '../lib/domain'
import { useTitle } from '../lib/hooks'
import type { Cause } from '../lib/api'

const step = 'grid size-9 shrink-0 place-items-center rounded-xl bg-tint text-accent'

export function MethodPage() {
  useTitle('How results are calculated')
  const { data, error } = useQuery({ queryKey: ['model'], queryFn: () => api.get<Metrics>('/model'), staleTime: Infinity })
  if (error) return <Failed error={error} />
  if (!data) return <Loading />
  const score = data.evaluation.embeddings_and_rules
  return (
    <>
      <PageHeader title="How results are calculated">Everything runs on this computer. Recordings are turned into text in memory and are never stored.</PageHeader>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <section className="panel p-6 sm:p-7">
          <h2 className="mb-4 text-lg">From voice to report</h2>
          <ol className="space-y-4">
            <li className="flex gap-4"><span className={step}><Mic size={18} aria-hidden /></span><span>A speech model writes down what the child said, and asks again when it is unsure.</span></li>
            <li className="flex gap-4"><span className={step}><BookOpenText size={18} aria-hidden /></span><span>A sentence model compares the meaning of the answer with {data.training_rows.toLocaleString('en')} example answers.</span></li>
            <li className="flex gap-4"><span className={step}><SlidersHorizontal size={18} aria-hidden /></span><span>Word patterns adjust the result by 30%. A bare yes or no is read together with its question.</span></li>
            <li className="flex gap-4"><span className={step}><Sigma size={18} aria-hidden /></span><span>Vague answers count as uncertain. The other answers are averaged, and each counts the same.</span></li>
            <li className="flex gap-4"><span className={step}><CircleSlash size={18} aria-hidden /></span><span>With fewer than four informative answers, no cause is suggested.</span></li>
          </ol>
        </section>
        <section className="panel p-6 sm:p-7">
          <h2 className="text-lg">What to keep in mind</h2>
          <ul className="mt-4 list-disc space-y-3 pl-5 marker:text-accent">
            <li>The example answers were written for this project. They are <strong>not</strong> recordings of real children, and no clinic has validated the results.</li>
            <li>The {data.evaluation_rows} test sentences were written by the same authors, so the figures below are likely to be better than in practice.</li>
            <li>Young children are harder to understand. Check the transcripts before you sign off.</li>
            <li>The safeguarding alert looks for certain phrases. It can miss a disclosure.</li>
          </ul>
        </section>
        <section className="panel p-6 sm:p-7">
          <h2 className="text-lg">Accuracy on {data.evaluation_rows} test sentences</h2>
          <p className="mt-3 text-5xl font-semibold tracking-tight">{percent(score.accuracy)}</p>
          <p className="mb-5 text-muted">of single answers were placed in the right category. Choosing at random would give about 13%.</p>
          <table className="w-full text-left text-sm">
            <thead className="text-muted"><tr><th scope="col" className="py-2 font-medium">Shown as</th><th scope="col" className="py-2 text-right font-medium">Correct</th></tr></thead>
            <tbody className="divide-y divide-line border-t border-line">
              {(Object.keys(data.confidence_bands) as Confidence[]).map((band) => (
                <tr key={band}><th scope="row" className="py-2 font-normal">{CONFIDENCE[band]}</th><td className="py-2 text-right tabular-nums">{data.confidence_bands[band].correct} of {data.confidence_bands[band].answers}</td></tr>
              ))}
            </tbody>
          </table>
          <p className="mt-4 text-sm text-muted">Trained on {formatDate(data.trained_at)}.</p>
        </section>
        <section className="panel p-6 sm:p-7">
          <h2 className="mb-3 text-lg">By category</h2>
          <table className="w-full text-left text-sm">
            <thead className="text-muted"><tr><th scope="col" className="py-2 font-medium">Category</th><th scope="col" className="py-2 text-right font-medium" title="How often this result is right">Precision</th><th scope="col" className="py-2 text-right font-medium" title="How many of these answers are found">Recall</th></tr></thead>
            <tbody className="divide-y divide-line border-t border-line">
              {(Object.keys(data.per_label) as Cause[]).map((label) => (
                <tr key={label}><th scope="row" className="py-2 font-normal">{CAUSE[label].name}</th><td className="py-2 text-right tabular-nums">{percent(data.per_label[label].precision)}</td><td className="py-2 text-right tabular-nums">{percent(data.per_label[label].recall)}</td></tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </>
  )
}
