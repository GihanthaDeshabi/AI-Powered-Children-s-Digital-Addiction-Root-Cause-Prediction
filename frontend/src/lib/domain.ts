import type { Cause, Confidence, Outcome } from './api'

export const CAUSE: Record<Cause, { name: string; about: string }> = {
  normal: { name: 'Normal / Tech Interest', about: 'Enjoyment, curiosity and learning, alongside other activities.' },
  attention: { name: 'Limited Parental Attention', about: 'A wish for more time, supervision or conversation with parents.' },
  loneliness: { name: 'Loneliness / Social Isolation', about: 'Few friends offline. Screens stand in for company.' },
  boredom: { name: 'Boredom / Lack of Activities', about: 'Empty time and few alternatives to a screen.' },
  peer: { name: 'Peer or Family Influence', about: 'Fitting in with friends, siblings or habits at home.' },
  stress: { name: 'Stress / Anxiety', about: 'Screens used to settle worry, fear or anger.' },
  avoidance: { name: 'Avoidance / Escape', about: 'Screens used to get away from tasks, people or situations.' },
  uncertain: { name: 'Uncertain', about: 'Not enough information to suggest a cause.' },
}
export const CAUSES = (Object.keys(CAUSE) as Cause[]).filter((c) => c !== 'uncertain')

export const EXPLORE: Partial<Record<Cause, string>> = {
  normal: 'Confirm that sleep, school and friendships are on track, and encourage the current balance.',
  attention: 'Ask the parents about daily routines, shared time and how devices are supervised at home.',
  loneliness: 'Ask about friendships, recent moves or school changes, and chances to meet other children.',
  boredom: 'Review what the child can do after school and which activities are realistic for the family.',
  peer: 'Ask about group chats, fear of missing out, teasing, and how the rest of the family uses devices.',
  stress: 'Consider a standard anxiety screen, and ask about sleep, school pressure and conflict at home.',
  avoidance: 'Find out what is being avoided, such as schoolwork, bullying or arguments at home.',
}

export const OUTCOME: Record<Outcome, string> = {
  typical: 'Looks like ordinary use',
  explore: 'Worth exploring',
  mixed: 'Mixed picture',
  inconclusive: 'Not enough information',
}
export const CONFIDENCE: Record<Confidence, string> = {
  high: 'High confidence', medium: 'Medium confidence', low: 'Low confidence',
}

const dateFormat = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
export const formatDate = (value: string) => dateFormat.format(new Date(value))
export const percent = (value: number) => `${Math.round(value * 100)}%`
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`
/** Today in the user's own time zone, as a date input expects it. */
export const today = () => new Date().toLocaleDateString('sv')
/** Below this certainty of the speech model about half of the words were wrong in our test (docs/MODELS.md). */
export const UNSURE = 0.8
