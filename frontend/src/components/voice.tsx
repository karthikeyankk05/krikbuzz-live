import { useEffect, useRef, useState } from 'react'
import { Mic, MicOff } from 'lucide-react'

type Recognition = {
  lang: string
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onend: (() => void) | null
  onerror: (() => void) | null
  start: () => void
  abort: () => void
}

function recognitionClass(): (new () => Recognition) | undefined {
  const w = window as unknown as Record<string, new () => Recognition>
  return w.SpeechRecognition ?? w.webkitSpeechRecognition
}

export function speak(text: string) {
  if (!('speechSynthesis' in window)) return
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
}

/** Hidden in browsers without speech recognition; typing always works. */
export function MicButton({ onText }: { onText: (text: string) => void }) {
  const [listening, setListening] = useState(false)
  const active = useRef<Recognition | null>(null)
  useEffect(() => () => active.current?.abort(), [])
  const Speech = recognitionClass()
  if (!Speech) return null

  const toggle = () => {
    if (listening) return active.current?.abort()
    const recognition = new Speech()
    recognition.lang = 'en-IN'
    recognition.onresult = (e) => onText(e.results[0][0].transcript)
    recognition.onend = recognition.onerror = () => setListening(false)
    active.current = recognition
    setListening(true)
    recognition.start()
  }

  return (
    <button type="button" onClick={toggle} aria-pressed={listening} aria-label={listening ? 'Stop listening' : 'Ask by voice'}
      className={`rounded-xl border px-3 ${listening ? 'border-rose-400 text-rose-300' : 'border-white/10 hover:border-emerald-400'}`}>
      {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
    </button>
  )
}
