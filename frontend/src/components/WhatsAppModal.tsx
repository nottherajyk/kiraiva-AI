import { useRef, useState } from 'react'
import { Check, Clipboard, MessageCircle, Send } from 'lucide-react'
import { copy } from '../i18n/strings'
import type { Language } from '../types'
import { Modal } from './Modal'

export function WhatsAppModal({ language, title, message, onClose, onConfirmSent, busy, error }: {
  language: Language
  title: string
  message: string
  onClose: () => void
  onConfirmSent?: () => void
  busy?: boolean
  error?: boolean
}) {
  const t = copy[language]
  const messageBox = useRef<HTMLTextAreaElement>(null)
  const [body, setBody] = useState(message)
  const [status, setStatus] = useState<'copied' | 'copyFailed'>()

  const copyMessage = async () => {
    try {
      await navigator.clipboard.writeText(body)
      setStatus('copied')
    } catch {
      messageBox.current?.focus()
      messageBox.current?.select()
      setStatus('copyFailed')
    }
  }

  return <Modal title={title} language={language} onClose={onClose} busy={busy}>
    <label>{t.shareText}<textarea ref={messageBox} rows={6} value={body}
      disabled={busy} onChange={event => { setBody(event.target.value); setStatus(undefined) }} /></label>
    {status && <p className="share-status" role="status">{t[status]}</p>}
    <div className="modal-actions">
      <button className="button secondary" type="button" onClick={() => void copyMessage()} disabled={!body.trim() || busy}>
        {status === 'copied' ? <Check size={17} /> : <Clipboard size={17} />}{status === 'copied' ? t.copied : t.copy}
      </button>
      {body.trim() && <a className="button primary" href={'https://wa.me/?text=' + encodeURIComponent(body)}
        target="_blank" rel="noopener noreferrer"><MessageCircle size={18} />{t.openWhatsApp}</a>}
    </div>
    {onConfirmSent && <div className="explicit-send">
      {error && <p className="alert" role="alert">{t.failed}</p>}
      <button className="button secondary" type="button" onClick={onConfirmSent} disabled={busy}>
        <Send size={17} />{busy ? t.saving : t.confirmSent}
      </button>
    </div>}
  </Modal>
}
