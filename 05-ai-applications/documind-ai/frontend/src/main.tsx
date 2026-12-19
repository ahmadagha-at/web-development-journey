import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUp, BookOpen, Check, ChevronRight, CircleAlert, CloudUpload, Copy, ExternalLink,
  FileText, FolderOpen, Info, LoaderCircle, Menu, MessageSquareText, Moon, Plus,
  Search, Sparkles, Sun, Trash2, X,
} from 'lucide-react'
import '@fontsource-variable/manrope/index.css'
import { api, fileUrl, type DocumentInfo, type Turn } from './api'
import './style.css'

function Answer({ turn }: { turn: Turn }) {
  const [copied, setCopied] = useState(false)
  const [failed, setFailed] = useState(false)
  async function copy() {
    try {
      await navigator.clipboard.writeText(turn.answer)
      setCopied(true)
      setFailed(false)
      setTimeout(() => setCopied(false), 1800)
    } catch { setFailed(true) }
  }
  return <article>
    <div className="question">{turn.question}</div>
    <div className="author">
      <img alt="" src="/mark.svg" width="27" /> DocuMind AI
      <time dateTime={turn.created_at}>{new Date(turn.created_at).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })}</time>
      <button className="icon" title="Antwort kopieren" onClick={copy}>{copied ? <Check /> : <Copy />}</button>
      {failed && <small>Kopieren fehlgeschlagen</small>}
    </div>
    <p className="answer">{turn.answer}</p>
    {!!turn.sources.length && <div className="sources">
      <strong>Quellen</strong>
      {turn.sources.map((source, i) =>
        <a key={i} href={fileUrl(source.document_id, source.page)} target="_blank" rel="noreferrer">
          <span><FileText /> {source.filename} · Seite {source.page} <ExternalLink /></span>
          <q>{source.excerpt}</q>
        </a>)}
    </div>}
  </article>
}

const MOBILE_QUERY = '(max-width: 760px)'
const FOCUSABLE = 'a[href], button:not(:disabled), input:not(:disabled), textarea:not(:disabled), select:not(:disabled), [tabindex]:not([tabindex="-1"])'

function hasFiles(dataTransfer: DataTransfer | null | undefined) {
  return Array.from(dataTransfer?.types ?? []).includes('Files')
}

function getFocusable(container: HTMLElement | null) {
  if (!container) return []
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE))
    .filter(el => el.getClientRects().length > 0)
}

function App() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const [docs, setDocs] = useState<DocumentInfo[]>([])
  const [history, setHistory] = useState<Turn[]>([])
  const [configured, setConfigured] = useState<boolean>()
  const [question, setQuestion] = useState('')
  const [query, setQuery] = useState('')
  const [pending, setPending] = useState('')
  const [busy, setBusy] = useState('Lade Bibliothek …')
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)
  const [open, setOpen] = useState(false)
  const [isMobile, setIsMobile] = useState(() =>
    typeof window !== 'undefined' && window.matchMedia(MOBILE_QUERY).matches)
  const [confirm, setConfirm] = useState<DocumentInfo | 'chat'>()
  const file = useRef<HTMLInputElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const filterInput = useRef<HTMLInputElement>(null)
  const end = useRef<HTMLDivElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const drawerRef = useRef<HTMLElement>(null)
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)
  const wasDrawerOpen = useRef(false)
  const skipFocusReturn = useRef(false)
  const dragDepth = useRef(0)
  const busyRef = useRef(busy)

  const drawerOpen = open && isMobile
  const showFilter = docs.length > 1
  const normalizedQuery = query.trim().toLowerCase()
  const filteredDocs = showFilter && normalizedQuery
    ? docs.filter(doc => doc.filename.toLowerCase().includes(normalizedQuery))
    : docs

  function clearDrag() {
    dragDepth.current = 0
    setDrag(false)
  }

  async function refresh() {
    const [library, chat, health] = await Promise.all([api.documents(), api.history(), api.status()])
    setDocs(library)
    setHistory(chat)
    setConfigured(health.configured)
  }

  async function run(label: string, operation: () => Promise<void>) {
    setBusy(label)
    setError('')
    try { await operation() }
    catch (e) { setError(e instanceof Error ? e.message : 'Bitte erneut versuchen.') }
    finally { setBusy(''); setPending('') }
  }

  useEffect(() => { busyRef.current = busy; if (busy) clearDrag() }, [busy])
  useEffect(() => { if (docs.length <= 1 && query) setQuery('') }, [docs.length, query])
  useEffect(() => { void run('Lade Bibliothek …', refresh) }, [])
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [history, pending])
  useEffect(() => { if (confirm) dialog.current?.showModal() }, [confirm])
  useEffect(() => {
    const mq = window.matchMedia(MOBILE_QUERY)
    const sync = () => {
      setIsMobile(mq.matches)
      if (!mq.matches) setOpen(false)
    }
    sync()
    mq.addEventListener('change', sync)
    return () => mq.removeEventListener('change', sync)
  }, [])
  useEffect(() => {
    if (drawerOpen) {
      wasDrawerOpen.current = true
      closeButtonRef.current?.focus()
    } else if (wasDrawerOpen.current) {
      wasDrawerOpen.current = false
      if (skipFocusReturn.current) skipFocusReturn.current = false
      else if (isMobile && !dialog.current?.open) menuButtonRef.current?.focus()
    }
  }, [drawerOpen, isMobile])
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      clearDrag()
      if (drawerOpen && !dialog.current?.open) {
        event.preventDefault()
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [drawerOpen])
  useEffect(() => {
    const onDragEnter = (event: DragEvent) => {
      if (!hasFiles(event.dataTransfer)) return
      dragDepth.current += 1
      if (!busyRef.current && !dialog.current?.open) setDrag(true)
    }
    const onDragOver = (event: DragEvent) => {
      if (!hasFiles(event.dataTransfer)) return
      event.preventDefault()
      if (event.dataTransfer) {
        event.dataTransfer.dropEffect = busyRef.current || dialog.current?.open ? 'none' : 'copy'
      }
      if (!busyRef.current && !dialog.current?.open) setDrag(true)
    }
    const onDragLeave = (event: DragEvent) => {
      if (!hasFiles(event.dataTransfer)) return
      dragDepth.current = Math.max(0, dragDepth.current - 1)
      if (dragDepth.current === 0 || !event.relatedTarget || (event.clientX === 0 && event.clientY === 0)) {
        clearDrag()
      }
    }
    const onDrop = (event: DragEvent) => {
      if (hasFiles(event.dataTransfer)) event.preventDefault()
      clearDrag()
    }
    const onVisibility = () => { if (document.hidden) clearDrag() }
    window.addEventListener('dragenter', onDragEnter)
    window.addEventListener('dragover', onDragOver)
    window.addEventListener('dragleave', onDragLeave)
    window.addEventListener('drop', onDrop)
    window.addEventListener('dragend', clearDrag)
    window.addEventListener('blur', clearDrag)
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      window.removeEventListener('dragenter', onDragEnter)
      window.removeEventListener('dragover', onDragOver)
      window.removeEventListener('dragleave', onDragLeave)
      window.removeEventListener('drop', onDrop)
      window.removeEventListener('dragend', clearDrag)
      window.removeEventListener('blur', clearDrag)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [])

  function trapDrawerFocus(event: React.KeyboardEvent<HTMLElement>) {
    if (!drawerOpen || dialog.current?.open || event.key !== 'Tab') return
    const items = getFocusable(drawerRef.current)
    if (!items.length) {
      event.preventDefault()
      return
    }
    const first = items[0]
    const last = items[items.length - 1]
    const active = document.activeElement
    if (event.shiftKey) {
      if (active === first || !drawerRef.current?.contains(active)) {
        event.preventDefault()
        last.focus()
      }
    } else if (active === last || !drawerRef.current?.contains(active)) {
      event.preventDefault()
      first.focus()
    }
  }

  function upload(files: FileList | null) {
    if (!files?.length || busy) return
    const list = Array.from(files)
    if (drawerOpen) skipFocusReturn.current = true
    setOpen(false)
    void run('PDFs werden indexiert …', async () => {
      await api.upload(list)
      setQuery('')
      await refresh()
      input.current?.focus()
    })
  }

  function send() {
    const text = question.trim()
    if (busy || !text || !docs.length) return
    setPending(text)
    void run('Suche in den Dokumenten …', async () => {
      const turn = await api.ask(text)
      setHistory(prev => [...prev, turn])
      setQuestion('')
      input.current?.focus()
    })
  }

  function remove() {
    dialog.current?.close()
    if (!confirm) return
    void run('Wird gelöscht …', async () => {
      if (confirm === 'chat') await api.clear()
      else await api.remove(confirm.id)
      await refresh()
    })
  }

  function pick() { if (!busy) file.current?.click() }
  function clearFilter() { setQuery(''); filterInput.current?.focus() }
  function toggle() {
    localStorage.setItem('theme', dark ? 'light' : 'dark')
    setDark(!dark)
  }
  return <div className={'workspace' + (dark ? ' dark' : '')}
    onDrop={e => {
      if (!hasFiles(e.dataTransfer)) return
      e.preventDefault()
      clearDrag()
      if (!dialog.current?.open) upload(e.dataTransfer.files)
    }}>
    <input ref={file} hidden type="file" multiple accept=".pdf,application/pdf"
      onChange={e => { upload(e.target.files); e.target.value = '' }} />
    {drag && <div className="drop" aria-hidden="true"><CloudUpload /> PDFs hier ablegen</div>}
    {drawerOpen && <div className="overlay" aria-hidden="true" onClick={() => setOpen(false)} />}
    <aside id="library-drawer" ref={drawerRef} className={drawerOpen ? 'open' : ''}
      role={drawerOpen ? 'dialog' : undefined}
      aria-modal={drawerOpen || undefined}
      aria-label="Dokumentbibliothek"
      onKeyDown={trapDrawerFocus}>
      <div className="brand"><img alt="" src="/mark.svg" width="38" />DocuMind <span>AI</span>
        <button ref={closeButtonRef} className="icon mobile" aria-label="Schließen" onClick={() => setOpen(false)}><X /></button>
      </div>
      <button className="add" onClick={pick} disabled={!!busy}><Plus /> PDFs hinzufügen</button>
      <div className="label"><FolderOpen /> Bibliothek <span>{showFilter && normalizedQuery ? `${filteredDocs.length} / ${docs.length}` : docs.length}</span></div>
      {showFilter && <div className="filter">
        <Search aria-hidden="true" />
        <input ref={filterInput} type="search" value={query} placeholder="PDF filtern …" aria-label="Dokumente filtern"
          onChange={e => setQuery(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Escape' && query) {
              e.stopPropagation()
              setQuery('')
            }
          }} />
        {query && <button type="button" className="icon" aria-label="Filter zurücksetzen" title="Filter zurücksetzen" onClick={clearFilter}><X /></button>}
      </div>}
      <div className="files">
        {!docs.length && <button className="empty" onClick={pick} disabled={!!busy}>
          <CloudUpload size={30} />PDFs hier ablegen<small>Bis zu 20 MB pro Datei</small></button>}
        {!!docs.length && !filteredDocs.length && <div className="no-match" role="status">
          <span>Keine Treffer für „{query.trim()}“</span>
          <button type="button" onClick={clearFilter}>Filter zurücksetzen</button>
        </div>}
        {filteredDocs.map(doc => <div className="file" key={doc.id}>
          <a href={fileUrl(doc.id)} target="_blank" rel="noreferrer" title={doc.filename}>
            <FileText /><span>{doc.filename}<small>{doc.pages} {doc.pages === 1 ? 'Seite' : 'Seiten'}</small></span>
          </a>
          <button className="icon" disabled={!!busy} title={doc.filename + ' löschen'} onClick={() => setConfirm(doc)}><Trash2 /></button>
        </div>)}
      </div>
      <div className="privacy"><Info /><div>Über deine Daten<small>PDFs und Verlauf bleiben lokal. Für Antworten erhält Groq die Frage und passende Textstellen.</small></div></div>
    </aside>
    <main inert={drawerOpen}>
      <header>
        <button ref={menuButtonRef} className="icon mobile" aria-label="Bibliothek öffnen"
          aria-expanded={drawerOpen} aria-controls="library-drawer" onClick={() => setOpen(true)}><Menu /></button>
        <MessageSquareText className="desktop" /><h1>Dokumentenchat</h1>
        {!!history.length && <button className="icon clear" title="Chat löschen" disabled={!!busy}
          onClick={() => setConfirm('chat')}><Trash2 /><span>Chat löschen</span></button>}
        <button className="icon theme" onClick={toggle} title={dark ? 'Heller Modus' : 'Dunkler Modus'}>{dark ? <Sun /> : <Moon />}</button>
      </header>
      <section className="scroll" aria-label="Gespräch">
        {!history.length && !pending ? <div className="welcome">
          <img alt="" src="/book.svg" />
          <h2>{docs.length ? 'Was möchtest du wissen?' : 'Frag deine Dokumente'}</h2>
          <p>{docs.length ? 'Stelle eine Frage zu deiner Bibliothek. Mit einem Klick auf eine Quelle öffnest du die passende Seite.' :
            'Lade deine PDFs hoch und finde Antworten mit direkten Belegen aus deinen Dokumenten.'}</p>
          {!docs.length ? <button className="primary" disabled={!!busy} onClick={pick}><CloudUpload /> PDFs hochladen</button> :
            <div className="suggestions">{['Welche Fristen werden genannt?', 'Welche Kosten fallen an?', 'Welche Ziele werden beschrieben?'].map(text =>
              <button key={text} onClick={() => { setQuestion(text); input.current?.focus() }}><Sparkles />{text}<ChevronRight /></button>)}</div>}
        </div> : <div className="conversation">
          {history.map(turn => <Answer key={turn.id} turn={turn} />)}
          {pending && <div className="question">{pending}</div>}
          <div ref={end} />
        </div>}
      </section>
      <footer>
        {busy && <div role="status"><LoaderCircle className="spin" /> {busy}</div>}
        {error && <div role="alert"><CircleAlert /> {error}
          <button className="retry" onClick={() => run('Lade …', refresh)}>Aktualisieren</button>
          <button className="icon" title="Hinweis schließen" onClick={() => setError('')}><X /></button></div>}
        {!busy && !error && configured === false && docs.length > 0 &&
          <div className="notice"><Info /> Für KI-Antworten fehlt GROQ_API_KEY in der .env-Datei.</div>}
        <form onSubmit={e => { e.preventDefault(); send() }}>
          <button className="icon" type="button" title="PDFs anhängen" onClick={pick} disabled={!!busy}><Plus /></button>
          <textarea ref={input} value={question} aria-label="Frage" maxLength={1000} rows={1}
            placeholder={docs.length ? 'Frage zu deinen PDFs stellen …' : 'Lade zuerst eine PDF hoch …'}
            readOnly={!!pending} disabled={!docs.length}
            onChange={e => setQuestion(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send() } }} />
          <button className="send" disabled={!!busy || !question.trim() || !docs.length} title="Senden"><ArrowUp /></button>
        </form>
        <small><BookOpen /> Antworten basieren ausschließlich auf deinen PDFs.</small>
      </footer>
    </main>
    <dialog ref={dialog} onClose={() => setConfirm(undefined)}>
      <h3>{confirm === 'chat' ? 'Chat löschen?' : 'PDF löschen?'}</h3>
      <p>{confirm === 'chat' ? 'Der gesamte Verlauf wird entfernt. Deine PDFs bleiben erhalten.' :
        '„' + confirm?.filename + '“ und alle Antworten mit dieser Quelle werden entfernt.'}</p>
      <div><button onClick={() => dialog.current?.close()}>Abbrechen</button><button className="danger" onClick={remove}>Löschen</button></div>
    </dialog>
  </div>
}

createRoot(document.getElementById('root')!).render(<App />)
