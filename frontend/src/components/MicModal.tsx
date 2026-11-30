import { useEffect, useRef, useState } from 'react'
import { Mic, Square } from 'lucide-react'
import { copy, languages } from '../i18n/strings'
import type { Demo } from '../i18n/strings'
import type { Language, NoteInput } from '../types'
import { DemoButtons } from './DemoDrawer'
import { Modal } from './Modal'

interface SpeechResult {
  results: ArrayLike<ArrayLike<{ transcript: string }>>
}

interface Recognition {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((event: SpeechResult) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
  abort: () => void
}

interface SpeechWindow extends Window {
  SpeechRecognition?: new () => Recognition
  webkitSpeechRecognition?: new () => Recognition
}

interface Props {
  language: Language
  input: NoteInput
  autoFocus?: boolean
  busy: boolean
  error: boolean
  onAnalyze: (input: NoteInput, demo?: Demo) => void
  onClose: () => void
}

export function MicModal({ language, input, autoFocus, busy, error, onAnalyze, onClose }: Props) {
  const t = copy[language]
  const [transcript, setTranscript] = useState(input.transcript)
  const [noteLanguage, setNoteLanguage] = useState(input.language)
  const [listening, setListening] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const [micFailure, setMicFailure] = useState(false)
  const recognition = useRef<Recognition | null>(null)
  const speechWindow = window as SpeechWindow
  const SpeechRecognition = speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition

  useEffect(() => {
    if (!listening) return
    const started = Date.now()
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 250)
    return () => window.clearInterval(timer)
  }, [listening])

  useEffect(() => () => {
    const active = recognition.current
    if (!active) return
    active.onend = active.onerror = null
    active.onresult = null
    active.abort()
  }, [])

  const start = () => {
    if (!SpeechRecognition || recognition.current || busy) return
    const active = new SpeechRecognition()
    const prior = transcript.trim()
    active.lang = languages.find(option => option.value === noteLanguage)?.speech ?? 'en-IN'
    active.continuous = true
    active.interimResults = true
    active.onresult = event => {
      const heard = Array.from(event.results, result => result[0].transcript.trim()).join(' ')
      setTranscript([prior, heard].filter(Boolean).join(' ').slice(0, 6000))
    }
    active.onerror = () => {
      setMicFailure(true)
      setListening(false)
      recognition.current = null
    }
    active.onend = () => {
      setListening(false)
      recognition.current = null
    }
    recognition.current = active
    setMicFailure(false)
    setElapsed(0)
    try {
      active.start()
      setListening(true)
    } catch {
      recognition.current = null
      setMicFailure(true)
    }
  }

  const choose = (demo: Demo) => {
    setTranscript(demo.text)
    setNoteLanguage(demo.language)
    onAnalyze({ ...input, transcript: demo.text, language: demo.language }, demo)
  }
  const time = String(Math.floor(elapsed / 60)).padStart(2, '0') + ':' + String(elapsed % 60).padStart(2, '0')

  return (
    <Modal title={t.captureTitle} language={language} busy={busy} onClose={onClose}>
      <form onSubmit={event => {
        event.preventDefault()
        if (!listening && transcript.trim() && !busy) onAnalyze({ ...input, transcript: transcript.trim(), language: noteLanguage })
      }}>
        <div className={'recording-panel' + (listening ? ' is-listening' : '')}>
          <div className="waveform" aria-hidden="true">
            {[12, 19, 26, 16, 33, 24, 37, 26, 18, 23, 12].map((height, index) =>
              <span key={index} style={{ height, animationDelay: index * -0.075 + 's' }} />)}
          </div>
          <div className="recording-time" aria-label={listening ? t.listening : undefined}>{time}</div>
          {listening ? (
            <button type="button" className="button primary" onClick={() => recognition.current?.stop()}>
              <Square size={16} fill="currentColor" />{t.stop}
            </button>
          ) : (
            <button type="button" className="button primary" disabled={!SpeechRecognition || busy} onClick={start}>
              <Mic size={19} />{t.useMic}
            </button>
          )}
          {(!SpeechRecognition || micFailure) && <p className="muted" role="status">{micFailure ? t.micFailed : t.micUnavailable}</p>}
        </div>
        <div className="form-stack">
          <label>{t.speechLanguage}
            <select value={noteLanguage} disabled={listening || busy} onChange={event => setNoteLanguage(event.target.value as Language)}>
              {languages.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
          </label>
          <label>{t.transcript}
            <textarea data-dialog-autofocus={autoFocus ? '' : undefined} value={transcript} maxLength={6000} rows={4} required
              placeholder={t.transcriptPlaceholder} readOnly={listening || busy}
              onChange={event => setTranscript(event.target.value)} />
          </label>
        </div>
        {error && <p className="alert" role="alert">{t.failed}</p>}
        <div className="modal-actions">
          <button className="button secondary" type="button" disabled={busy} onClick={onClose}>{t.cancel}</button>
          <button className="button primary" type="submit" disabled={busy || listening || !transcript.trim()}>{busy ? t.analyzing : t.analyze}</button>
        </div>
      </form>
      <h3 className="demo-section-heading">{t.demoSimulation}</h3>
      <DemoButtons language={language} onChoose={choose} disabled={listening || busy} />
    </Modal>
  )
}
