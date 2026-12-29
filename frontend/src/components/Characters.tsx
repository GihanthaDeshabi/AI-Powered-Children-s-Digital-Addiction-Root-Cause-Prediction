import { useId, type ReactNode } from 'react'

/**
 * The cast of the interview: four girls and four boys. Every face is drawn from the same parts, so
 * all of them can blink, listen, think, smile and move their mouth while a question is read aloud.
 */
export type Mood = 'calm' | 'listening' | 'thinking' | 'happy'
export type CharacterId = 'maya' | 'leo' | 'zara' | 'arjun' | 'lily' | 'omar' | 'amara' | 'kai'

interface Skin { base: string; shade: string; blush: string; line: string }
const SKIN: Record<'fair' | 'light' | 'tan' | 'brown' | 'deep', Skin> = {
  fair: { base: '#ffdcc4', shade: '#f5bd9b', blush: '#ff9d8c', line: '#a85a40' },
  light: { base: '#f9cda6', shade: '#e9ab7d', blush: '#f58d76', line: '#96502f' },
  tan: { base: '#e3a877', shade: '#cb8854', blush: '#dd7458', line: '#7a3f1f' },
  brown: { base: '#b97a4d', shade: '#9c6038', blush: '#c4583f', line: '#5b2d16' },
  deep: { base: '#8a5436', shade: '#6f3f26', blush: '#a8483a', line: '#3d1c0e' },
}

export interface Character {
  id: CharacterId
  name: string
  kind: 'girl' | 'boy'
  hello: string
  voice: 'girl-1' | 'girl-2' | 'boy-1' | 'boy-2'
  backdrop: [string, string]
  skin: Skin
  iris: string
  hair: [string, string]
  back?: ReactNode
  front: ReactNode
  outfit: ReactNode
  extra?: ReactNode
}

const collar = (skin: Skin) => <path d="M126 236c4 18 44 18 48 0l4 10c-6 24-50 24-56 0z" fill={skin.shade} />
const shoulders = 'M48 330c0-52 26-78 74-84 8 16 48 16 56 0 48 6 74 32 74 84z'

export const CHARACTERS: Character[] = [
  {
    id: 'maya', name: 'Maya', kind: 'girl', hello: 'I love painting and mangoes.',
    voice: 'girl-1', backdrop: ['#ffe9d6', '#ffc9a3'], skin: SKIN.brown, iris: '#3b1d10', hair: ['#2b1a18', '#4a2d28'],
    back: (
      <>
        <path d="M66 128c-18 40-20 92-6 128 10 12 30 8 34-6l4-110zM234 128c18 40 20 92 6 128-10 12-30 8-34-6l-4-110z" fill="var(--hair)" />
        <path d="M58 206c10 7 26 7 38 1M204 207c12 6 28 6 38-1" stroke="#ff6f59" strokeWidth="9" strokeLinecap="round" fill="none" />
      </>
    ),
    front: (
      <>
        <path d="M66 150C56 82 96 44 150 44s94 38 84 106c-6-26-22-46-50-54-12 10-24 14-34 14s-22-4-34-14c-28 8-44 28-50 54z" fill="var(--hair)" />
        <path d="M150 46v62" stroke="#1a0f0d" strokeWidth="2.500" opacity="0.450" />
        <path d="M92 78c12-14 28-20 44-21" stroke="#8a5d52" strokeWidth="5" strokeLinecap="round" fill="none" opacity="0.550" />
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#ff7a5c" />
        <path d="M104 251l8 79h76l8-79c-8 5-14 6-20 6-14 14-38 14-52 0-6 0-12-1-20-6z" fill="#fff3e6" />
        <circle cx="150" cy="298" r="13" fill="#ffc94d" /><circle cx="150" cy="298" r="5.500" fill="#ff7a5c" />
      </>
    ),
  },
  {
    id: 'leo', name: 'Leo', kind: 'boy', hello: 'I build things with bricks.',
    voice: 'boy-1', backdrop: ['#dff0ff', '#a9d4ff'], skin: SKIN.fair, iris: '#2f6f9f', hair: ['#c9722c', '#eb9a4a'],
    front: (
      <>
        <path d="M66 146c-8-34 2-62 22-76-2-10 4-18 14-20 12-14 38-20 58-14 20-8 46 0 54 18 18 8 26 44 20 92-6-18-12-32-24-42-10 6-22 6-32 0-10 10-30 12-42 4-8 8-24 10-36 4-18 8-28 20-34 34z" fill="var(--hair)" />
        <path d="M108 62c14-10 32-13 46-10M176 58c12 2 20 8 25 17" stroke="#ffc685" strokeWidth="5.500" strokeLinecap="round" fill="none" opacity="0.750" />
      </>
    ),
    extra: (
      <g fill="#d9835c" opacity="0.750">
        <circle cx="101" cy="172" r="2.400" /><circle cx="110" cy="178" r="2.400" /><circle cx="116" cy="169" r="2.400" />
        <circle cx="199" cy="172" r="2.400" /><circle cx="190" cy="178" r="2.400" /><circle cx="184" cy="169" r="2.400" />
      </g>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#fff" />
        <path d="M54 296h192v14H51zM66 268h168l7 14H59z" fill="#2f7fe0" />
        <path d="M122 246c8 20 48 20 56 0" stroke="#2f7fe0" strokeWidth="7" fill="none" />
      </>
    ),
  },
  {
    id: 'zara', name: 'Zara', kind: 'girl', hello: 'I collect facts about space.',
    voice: 'girl-2', backdrop: ['#efe6ff', '#cfb8ff'], skin: SKIN.tan, iris: '#4a2a14', hair: ['#6b4bd1', '#8a6bea'],
    back: <path d="M150 34c-66 0-100 46-98 112 2 52 10 92 26 112h144c16-20 24-60 26-112 2-66-32-112-98-112z" fill="var(--hair)" />,
    front: (
      <>
        <path d="M58 172C48 88 92 38 150 38s102 50 92 134c-2 44-22 72-46 86 22-24 34-54 34-92 0-54-34-80-80-80s-80 26-80 80c0 38 12 68 34 92-24-14-44-42-46-86z" fill="var(--hair)" />
        <path d="M84 92c16-22 40-32 66-33" stroke="#b9a3ff" strokeWidth="6" strokeLinecap="round" fill="none" opacity="0.700" />
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#33407d" />
        <path d="M88 236c22 26 102 26 124 0 10 18 6 34-10 42-32 14-72 14-104 0-16-8-20-24-10-42z" fill="var(--hair)" />
        <path d="M98 262c28 13 76 13 104 0" stroke="#5636b8" strokeWidth="3.500" fill="none" opacity="0.600" />
        <path d="M150 292l4 9 10 1-7 7 2 10-9-5-9 5 2-10-7-7 10-1z" fill="#ffd257" />
      </>
    ),
  },
  {
    id: 'arjun', name: 'Arjun', kind: 'boy', hello: 'I play cricket after school.',
    voice: 'boy-2', backdrop: ['#dcf7ea', '#a2e4c6'], skin: SKIN.tan, iris: '#38200f', hair: ['#1d1a24', '#3a3546'],
    front: (
      <>
        <path d="M68 142c-10-50 14-92 62-98 44-10 92 8 100 50 4 18 4 34 2 48-6-16-12-28-22-36-32 4-74-2-98-20-6 22-32 26-44 56z" fill="var(--hair)" />
        <path d="M120 62c26-9 58-6 78 12" stroke="#77708a" strokeWidth="6" strokeLinecap="round" fill="none" opacity="0.600" />
      </>
    ),
    extra: (
      <g fill="#fff" fillOpacity="0.180" stroke="#20304a" strokeWidth="5">
        <rect x="90" y="132" width="50" height="42" rx="19" /><rect x="160" y="132" width="50" height="42" rx="19" />
        <path d="M140 149c6-5 14-5 20 0" fill="none" />
      </g>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#11936b" />
        <path d="M118 247l32 30 32-30 10 8-30 36h-24l-30-36z" fill="#fff" />
        <circle cx="150" cy="306" r="4" fill="#fff" />
      </>
    ),
  },
  {
    id: 'lily', name: 'Lily', kind: 'girl', hello: 'I have a cat called Biscuit.',
    voice: 'girl-2', backdrop: ['#ffe4ec', '#ffb9cd'], skin: SKIN.light, iris: '#3a2618', hair: ['#201d2b', '#454056'],
    back: <path d="M150 42c-62 0-92 42-92 100 0 34 0 62 6 78 4 12 26 14 40 8h92c14 6 36 4 40-8 6-16 6-44 6-78 0-58-30-100-92-100z" fill="var(--hair)" />,
    front: (
      <>
        <path d="M66 158C54 86 94 42 150 42s96 44 84 116c-3-14-6-24-12-34-46 10-98 10-144 0-6 10-9 20-12 34z" fill="var(--hair)" />
        <path d="M96 84c30-15 78-15 108 0" stroke="#8c86a3" strokeWidth="6" strokeLinecap="round" fill="none" opacity="0.550" />
        <path d="M206 82c-4-14 8-24 18-16 10-8 22 2 18 16-4 10-12 12-18 6-6 6-14 4-18-6z" fill="#ff5f8a" /><circle cx="224" cy="79" r="5" fill="#fff" />
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#ffd9e4" />
        <path d="M100 252c14 22 32 26 50 14 18 12 36 8 50-14l12 6c-12 34-40 42-62 28-22 14-50 6-62-28z" fill="#fff" />
        <path d="M150 272l-14 14 14 8 14-8z" fill="#ff5f8a" />
      </>
    ),
  },
  {
    id: 'omar', name: 'Omar', kind: 'boy', hello: 'I tell the best jokes.',
    voice: 'boy-2', backdrop: ['#fff3cf', '#ffdb80'], skin: SKIN.light, iris: '#4b2d16', hair: ['#3a241b', '#61402f'],
    front: (
      <>
        <g fill="var(--hair)">
          <circle cx="86" cy="96" r="25" /><circle cx="106" cy="68" r="26" /><circle cx="138" cy="54" r="27" /><circle cx="172" cy="55" r="27" />
          <circle cx="201" cy="72" r="26" /><circle cx="216" cy="99" r="24" /><circle cx="76" cy="122" r="16" /><circle cx="224" cy="123" r="16" />
          <circle cx="122" cy="88" r="22" /><circle cx="154" cy="84" r="22" /><circle cx="184" cy="90" r="21" />
        </g>
        <g stroke="#97705a" strokeWidth="4" strokeLinecap="round" fill="none" opacity="0.650">
          <path d="M96 66a15 15 0 0 1 16-11M129 46a15 15 0 0 1 17-7M165 46a15 15 0 0 1 17-3M196 63a14 14 0 0 1 14 4" />
        </g>
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#f2a516" />
        <path d="M110 244c-12 26 4 46 40 46s52-20 40-46l-12 2c-4 22-52 22-56 0z" fill="#db8c05" />
        <path d="M134 286v26M166 286v26" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
      </>
    ),
  },
  {
    id: 'amara', name: 'Amara', kind: 'girl', hello: 'I dance to every song.',
    voice: 'girl-1', backdrop: ['#d9f5f6', '#98dfe4'], skin: SKIN.deep, iris: '#23110a', hair: ['#1d1412', '#43302b'],
    back: (
      <g fill="var(--hair)">
        <circle cx="70" cy="82" r="42" /><circle cx="230" cy="82" r="42" />
        <circle cx="42" cy="66" r="19" /><circle cx="258" cy="66" r="19" /><circle cx="66" cy="44" r="20" /><circle cx="234" cy="44" r="20" />
        <circle cx="42" cy="100" r="18" /><circle cx="258" cy="100" r="18" />
      </g>
    ),
    front: (
      <>
        <path d="M68 146c-8-56 30-94 82-94s90 38 82 94c-8-32-34-52-82-52s-74 20-82 52z" fill="var(--hair)" />
        <path d="M150 53v40M116 60c2 14 5 25 9 35M184 60c-2 14-5 25-9 35" stroke="#0e0807" strokeWidth="2.500" opacity="0.450" fill="none" />
        <path d="M86 103c4-9 9-15 16-21M214 103c-4-9-9-15-16-21" stroke="#ffc83d" strokeWidth="10" strokeLinecap="round" />
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#ffc83d" />
        <path d="M122 246c8 20 48 20 56 0l9 2c-8 32-66 32-74 0z" fill="#fff" />
        <path d="M78 300l14-12 14 12 14-12 14 12 16-12 16 12 14-12 14 12 14-12 14 12" stroke="#f0592a" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      </>
    ),
  },
  {
    id: 'kai', name: 'Kai', kind: 'boy', hello: 'I am learning to skateboard.',
    voice: 'boy-1', backdrop: ['#e5e9ff', '#b6c1ff'], skin: SKIN.deep, iris: '#28140b', hair: ['#17120f', '#3b2f29'],
    front: (
      <>
        <path d="M70 134c-4-24 0-42 8-54h144c8 12 12 30 8 54-6-14-10-22-16-28H86c-6 6-10 14-16 28z" fill="var(--hair)" />
        <path d="M70 100c0-44 34-66 80-66s80 22 80 66c-50-10-110-10-160 0z" fill="#4257d6" />
        <path d="M70 100c-10 2-18 8-20 16 60-14 130-14 178-4 12 2 14-10 2-12-50-10-110-10-160 0z" fill="#2f41b4" />
        <path d="M112 50c14-7 32-9 48-7" stroke="#95a4ff" strokeWidth="6" strokeLinecap="round" fill="none" opacity="0.850" />
        <circle cx="150" cy="36" r="6" fill="#2f41b4" />
      </>
    ),
    outfit: (
      <>
        <path d={shoulders} fill="#4257d6" />
        <path d="M118 247l32 83 32-83 8 2 10 81H100l10-81z" fill="#fff" />
        <path d="M118 248l-14 34 22 10zM182 248l14 34-22 10z" fill="#2f41b4" />
      </>
    ),
  },
]
export const CHARACTER = Object.fromEntries(CHARACTERS.map((c) => [c.id, c])) as Record<CharacterId, Character>
export const isCharacter = (id: unknown): id is CharacterId => typeof id === 'string' && id in CHARACTER

function Eye({ x, iris, mood, line }: { x: number; iris: string; mood: Mood; line: string }) {
  const up = mood === 'thinking'
  return (
    <g>
      <ellipse cx={x} cy="152" rx="12.500" ry="14.500" fill="#fff" />
      <circle cx={x + (up ? 4 : 0)} cy={up ? 146 : 153.500} r="9.600" fill={iris} />
      <circle cx={x + (up ? 4 : 0)} cy={up ? 146 : 153.500} r="5.200" fill="#0d0d14" />
      <circle cx={x + (up ? 7.500 : 3.500)} cy={up ? 142 : 149} r="3.300" fill="#fff" />
      <circle cx={x + (up ? 1 : -3)} cy={up ? 150 : 157.500} r="1.700" fill="#fff" opacity="0.800" />
      <path d={`M${x - 14} 147c4-10 24-10 28 0`} stroke={line} strokeWidth="4" strokeLinecap="round" fill="none" />
    </g>
  )
}

/** `lively` adds blinking and breathing, and `talking` moves the mouth while a question is read aloud. */
export function Portrait({ id, mood = 'calm', className = '', backdrop = true, lively, talking }: {
  id: CharacterId; mood?: Mood; className?: string; backdrop?: boolean; lively?: boolean; talking?: boolean
}) {
  const c = CHARACTER[id]
  const uid = useId().replaceAll(':', '')
  const url = (name: string) => `url(#${uid}${name})`
  const lift = mood === 'thinking' ? -5 : mood === 'listening' ? -3 : 0
  const smile = { calm: 'M132 188c10 12 26 12 36 0', thinking: 'M140 191c6 5 15 4 20-3', listening: 'M139 189c7 7 15 7 22 0', happy: '' }[mood]
  return (
    <svg viewBox="0 0 300 300" preserveAspectRatio="xMidYMid slice" className={`${className} ${lively ? 'lively' : ''} ${talking ? 'talking' : ''}`} aria-hidden
      style={{ ['--hair' as string]: url('hair') }}>
      <defs>
        <linearGradient id={`${uid}hair`} x1="0.2" y1="0" x2="0.7" y2="1"><stop stopColor={c.hair[1]} /><stop offset="0.75" stopColor={c.hair[0]} /></linearGradient>
        <radialGradient id={`${uid}bg`} cx="0.35" cy="0.25" r="0.95"><stop stopColor={c.backdrop[0]} /><stop offset="1" stopColor={c.backdrop[1]} /></radialGradient>
        <radialGradient id={`${uid}skin`} cx="0.42" cy="0.35" r="0.75"><stop offset="0.45" stopColor={c.skin.base} /><stop offset="1" stopColor={c.skin.shade} /></radialGradient>
        <radialGradient id={`${uid}blush`}><stop stopColor={c.skin.blush} stopOpacity="0.55" /><stop offset="1" stopColor={c.skin.blush} stopOpacity="0" /></radialGradient>
      </defs>
      {backdrop && <rect width="300" height="300" fill={url('bg')} />}
      <g className="figure">
        <g className="figure-head"><g className="hair">{c.back}</g></g>
        <path d="M126 206h48v44c-8 16-40 16-48 0z" fill={c.skin.shade} />
        <g className="hair">{c.outfit}</g>
        {c.id !== 'zara' && collar(c.skin)}
        <g className="figure-head">
          {c.id !== 'zara' && <><ellipse cx="69" cy="160" rx="13" ry="17" fill={c.skin.shade} /><ellipse cx="231" cy="160" rx="13" ry="17" fill={c.skin.shade} /></>}
          <path d="M150 62c54 0 82 36 82 86 0 52-36 84-82 84s-82-32-82-84c0-50 28-86 82-86z" fill={url('skin')} />
          <ellipse cx="96" cy="184" rx="20" ry="14" fill={url('blush')} /><ellipse cx="204" cy="184" rx="20" ry="14" fill={url('blush')} />
          <g className="figure-eyes"><Eye x={115} iris={c.iris} mood={mood} line={c.skin.line} /><Eye x={185} iris={c.iris} mood={mood} line={c.skin.line} /></g>
          <path d="M145 172c3 4 8 4 11 0" stroke={c.skin.line} strokeWidth="3.500" strokeLinecap="round" fill="none" opacity="0.700" />
          <g className="figure-mouth">
            {mood === 'happy'
              ? <><path d="M126 185c4 26 44 26 48 0-14 4-34 4-48 0z" fill="#7a1f2b" /><path d="M129 187c14 3 28 3 42 0l-2 6c-12 3-26 3-38 0z" fill="#fff" /><path d="M138 203c6-6 18-6 24 0-6 4-18 4-24 0z" fill="#ff7d7d" /></>
              : <path d={smile} stroke={c.skin.line} strokeWidth="4.500" strokeLinecap="round" fill="none" />}
          </g>
          <g className="figure-talk"><ellipse cx="150" cy="193" rx="13" ry="10" fill="#7a1f2b" /><ellipse cx="150" cy="199" rx="8" ry="4" fill="#ff7d7d" /></g>
          <g className="hair">{c.front}</g>
          <g stroke={c.id === 'zara' ? '#4a2a14' : c.hair[0]} strokeWidth="5" strokeLinecap="round" fill="none" transform={`translate(0 ${lift})`}>
            <path d="M102 129c7-6 17-7 25-3" /><path d="M173 126c8-4 18-3 25 3" />
          </g>
          {c.extra}
        </g>
      </g>
    </svg>
  )
}
