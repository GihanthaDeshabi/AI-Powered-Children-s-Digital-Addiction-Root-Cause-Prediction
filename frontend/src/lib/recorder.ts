import { useCallback, useEffect, useRef, useState } from 'react'

/** Children often tap the button while they are still speaking. This much is recorded after the tap. */
const TAIL_MS = 450

const TYPES = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus']

function explain(error: unknown): string {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError') return 'The microphone is blocked. Allow it in the address bar of the browser, then try again.'
  if (name === 'NotFoundError') return 'No microphone was found. Connect one and try again.'
  if (name === 'NotReadableError') return 'Another program is using the microphone. Close it and try again.'
  return 'The microphone could not be started.'
}

/** Records one answer. `onLevel` gets the loudness (0 to 1) on every frame, without re-rendering. */
export function useRecorder({ onDone, onLevel, maxSeconds = 120 }: {
  onDone: (audio: Blob) => void
  onLevel: (level: number) => void
  maxSeconds?: number
}) {
  const [recording, setRecording] = useState(false)
  const [stopping, setStopping] = useState(false)
  const [error, setError] = useState('')
  const session = useRef<{ stop: (keep: boolean) => void } | null>(null)
  const starting = useRef(false)
  const alive = useRef(true)
  const callbacks = useRef({ onDone, onLevel })
  useEffect(() => {
    callbacks.current = { onDone, onLevel }
  })

  const start = useCallback(async () => {
    if (session.current || starting.current) return
    starting.current = true
    setError('')
    try {
      if (!navigator.mediaDevices) throw new Error('insecure page')
      const stream = await navigator.mediaDevices.getUserMedia({
        // Made for calls, noise suppression and echo cancellation swallow quiet syllables. The speech model
        // was trained on noisy audio and does better with the plain signal.
        audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: true },
      })
      if (!alive.current) return stream.getTracks().forEach((t) => t.stop())
      const mimeType = TYPES.find((t) => MediaRecorder.isTypeSupported(t))
      const recorder = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: 128_000 })
      const chunks: Blob[] = []
      const context = new AudioContext()
      const analyser = context.createAnalyser()
      context.createMediaStreamSource(stream).connect(analyser)
      const samples = new Float32Array(analyser.fftSize)
      let frame = 0
      let keepAudio = false
      let tail: ReturnType<typeof setTimeout> | undefined
      const measure = () => {
        analyser.getFloatTimeDomainData(samples)
        const rms = Math.sqrt(samples.reduce((sum, s) => sum + s * s, 0) / samples.length)
        callbacks.current.onLevel(Math.min(1, rms * 6))
        frame = requestAnimationFrame(measure)
      }
      recorder.ondataavailable = (event) => event.data.size && chunks.push(event.data)
      recorder.onstop = () => {
        cancelAnimationFrame(frame)
        clearTimeout(limit)
        clearTimeout(tail)
        stream.getTracks().forEach((t) => t.stop())
        void context.close()
        session.current = null
        callbacks.current.onLevel(0)
        if (!alive.current) return
        setRecording(false)
        setStopping(false)
        if (keepAudio) callbacks.current.onDone(new Blob(chunks, { type: recorder.mimeType }))
      }
      const stop = (keep: boolean) => {
        const end = () => recorder.state !== 'inactive' && recorder.stop()
        clearTimeout(tail)
        keepAudio = keep
        if (!keep) return end()
        setStopping(true)
        tail = setTimeout(end, TAIL_MS)
      }
      const limit = setTimeout(() => stop(true), maxSeconds * 1000)
      session.current = { stop }
      recorder.start()
      measure()
      setRecording(true)
    } catch (cause) {
      if (alive.current) setError(explain(cause))
    } finally {
      starting.current = false
    }
  }, [maxSeconds])

  const stop = useCallback((keep = true) => session.current?.stop(keep), [])
  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
      session.current?.stop(false)
    }
  }, [])
  return { recording, stopping, error, start, stop }
}
