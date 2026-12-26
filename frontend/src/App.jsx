import { useCallback, useEffect, useState } from 'react'
import { FolderOpen, MessagesSquare, PanelsTopLeft } from 'lucide-react'
import { api } from './api'
import { newId } from './format'
import SourcesRail from './components/SourcesRail'
import Chat from './components/Chat'
import Studio from './components/Studio'
import SourceReader from './components/SourceReader'

// The whole app: Sources (left) · Chat (middle) · Studio (right), plus the source reader.
export default function App() {
  const [sources, setSources] = useState([])
  const [unticked, setUnticked] = useState(() => new Set()) // sources the student switched off
  const [messages, setMessages] = useState([])
  const [asked, setAsked] = useState(() => new Set())
  const [suggestions, setSuggestions] = useState([])
  const [uploading, setUploading] = useState([])
  const [uploadErrors, setUploadErrors] = useState([])
  const [serverError, setServerError] = useState(null)
  const [model, setModel] = useState(null)
  const [reader, setReader] = useState(null) // { source_id, page, quotes }
  const [studioTab, setStudioTab] = useState('overview')
  const [workingId, setWorkingId] = useState(null) // which answer "How it works" explains
  const [view, setView] = useState('chat') // which panel shows on small screens

  const selected = sources.filter((s) => !unticked.has(s.id))
  const scope = selected.length === sources.length ? null : selected.map((s) => s.id) // null = all
  const scopeKey = selected.map((s) => s.id).join(',')

  useEffect(() => {
    api.sources().then(setSources).catch((e) => setServerError(e.message))
  }, [])

  // Model numbers and suggested questions follow the sources.
  useEffect(() => {
    api.model().then(setModel).catch(() => {})
    if (!selected.length) {
      setSuggestions([])
      return
    }
    api.questions(scope).then(setSuggestions).catch(() => setSuggestions([]))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeKey])

  const addSources = useCallback(async (promise, names) => {
    setUploading(names)
    setUploadErrors([])
    try {
      const result = await promise
      setSources(result.sources)
      setUploadErrors(result.errors)
      setServerError(null)
    } catch (e) {
      setUploadErrors(names.map((file) => ({ file, error: e.message })))
    } finally {
      setUploading([])
    }
  }, [])

  const upload = (files) => addSources(api.upload(files), files.map((f) => f.name))
  const loadSample = () => addSources(api.sample(), ['Sample notes'])

  const remove = async (id) => {
    try {
      setSources(await api.remove(id))
      if (reader?.source_id === id) setReader(null)
    } catch (e) {
      setUploadErrors([{ file: 'Remove', error: e.message }])
    }
  }

  const toggle = (id) =>
    setUnticked((prev) => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })

  const ask = async (question) => {
    const id = newId()
    setMessages((m) => [...m, { id: `${id}-q`, role: 'user', text: question }, { id, role: 'assistant', pending: true }])
    setAsked((a) => new Set(a).add(question.trim().toLowerCase()))
    setView('chat')
    try {
      const answer = await api.ask(question, scope)
      setMessages((m) => m.map((msg) => (msg.id === id ? { ...msg, pending: false, answer } : msg)))
      setWorkingId(id)
    } catch (e) {
      setMessages((m) => m.map((msg) => (msg.id === id ? { ...msg, pending: false, error: e.message, question } : msg)))
    }
  }

  const showWorking = (id) => {
    setWorkingId(id)
    setStudioTab('working')
    setView('studio')
  }

  const workingMessage = messages.find((m) => m.id === workingId && m.answer)

  return (
    <div className="app" data-view={view}>
      <SourcesRail
        sources={sources}
        unticked={unticked}
        onToggle={toggle}
        onUpload={upload}
        onSample={loadSample}
        onRemove={remove}
        uploading={uploading}
        errors={uploadErrors}
        onDismissErrors={() => setUploadErrors([])}
      />
      <Chat
        messages={messages}
        sources={sources}
        selectedCount={selected.length}
        suggestions={suggestions}
        asked={asked}
        serverError={serverError}
        onAsk={ask}
        onSample={loadSample}
        onUpload={upload}
        onOpenReader={setReader}
        onShowWorking={showWorking}
      />
      <Studio
        tab={studioTab}
        onTab={setStudioTab}
        sources={sources}
        selectedCount={selected.length}
        scope={scope}
        scopeKey={scopeKey}
        suggestions={suggestions}
        asked={asked}
        model={model}
        workingMessage={workingMessage}
        onAsk={ask}
        onOpenReader={setReader}
      />
      <SourceReader target={reader} sources={sources} onClose={() => setReader(null)} onNavigate={setReader} />

      <nav className="tabbar" aria-label="Panels">
        {[
          ['sources', 'Sources', FolderOpen],
          ['chat', 'Chat', MessagesSquare],
          ['studio', 'Studio', PanelsTopLeft],
        ].map(([key, label, Icon]) => (
          <button key={key} aria-current={view === key ? 'page' : undefined} onClick={() => setView(key)}>
            <Icon aria-hidden="true" />
            {label}
          </button>
        ))}
      </nav>
    </div>
  )
}
