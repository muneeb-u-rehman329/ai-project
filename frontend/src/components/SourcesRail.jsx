import { useRef, useState } from 'react'
import { Check, FilePlus2, Trash2, X } from 'lucide-react'

// Left panel: the "drawer" of uploaded notes. Tick a source to use it in answers.
export default function SourcesRail({ sources, unticked, onToggle, onUpload, onSample, onRemove, uploading, errors, onDismissErrors }) {
  const fileInput = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [confirming, setConfirming] = useState(null)
  const busy = uploading.length > 0
  const totals = sources.reduce(
    (t, s) => ({ pages: t.pages + s.pages, chunks: t.chunks + s.chunks, words: t.words + s.words }),
    { pages: 0, chunks: 0, words: 0 },
  )
  const hasSample = sources.some((s) => s.name.includes('(sample)'))

  const onDrop = (event) => {
    event.preventDefault()
    setDragging(false)
    const files = [...event.dataTransfer.files]
    if (files.length && !busy) onUpload(files)
  }

  return (
    <aside
      className="rail panel"
      data-panel="sources"
      aria-label="Sources"
      data-dragging={dragging || undefined}
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={(e) => !e.currentTarget.contains(e.relatedTarget) && setDragging(false)}
      onDrop={onDrop}
    >
      <header className="rail-head">
        <h1 className="wordmark">AskMyNotes</h1>
        <p className="typed rail-count">
          {sources.length
            ? `${sources.length} ${sources.length === 1 ? 'source' : 'sources'} · ${totals.pages} pages · ${totals.words.toLocaleString()} words`
            : 'Your study notebook'}
        </p>
      </header>

      <button className="btn-add" onClick={() => fileInput.current.click()} disabled={busy}>
        <FilePlus2 aria-hidden="true" />
        Add notes
      </button>
      <input
        ref={fileInput}
        type="file"
        accept=".pdf,.txt,.md"
        multiple
        hidden
        onChange={(e) => {
          if (e.target.files.length) onUpload([...e.target.files])
          e.target.value = ''
        }}
      />
      <p className="rail-hint">PDF, TXT or Markdown. You can also drop files here.</p>

      {errors.length > 0 && (
        <div className="rail-errors" role="alert">
          <ul>
            {errors.map((e, i) => (
              <li key={i}>
                <strong>{e.file}</strong> {e.error}
              </li>
            ))}
          </ul>
          <button className="icon-btn" onClick={onDismissErrors} aria-label="Dismiss messages">
            <X aria-hidden="true" />
          </button>
        </div>
      )}

      {(sources.length > 0 || busy) && (
        <ul className="source-list" aria-label="Uploaded sources">
          {sources.map((s) => {
            const on = !unticked.has(s.id)
            return (
              <li key={s.id} className="source" data-on={on || undefined}>
                <label className="source-main">
                  <input type="checkbox" className="visually-hidden" checked={on} onChange={() => onToggle(s.id)} />
                  <span className="tick" aria-hidden="true">
                    <Check />
                  </span>
                  <span className="source-name">{s.name}</span>
                  <span className="typed source-meta">
                    <span>S{s.number}</span>
                    <span>
                      {s.pages} {s.kind === 'pdf' ? (s.pages === 1 ? 'page' : 'pages') : s.pages === 1 ? 'part' : 'parts'}
                    </span>
                    <span>{s.chunks} chunks</span>
                  </span>
                </label>
                {confirming === s.id ? (
                  <button
                    className="remove remove-confirm"
                    autoFocus
                    onBlur={() => setConfirming(null)}
                    onClick={() => {
                      setConfirming(null)
                      onRemove(s.id)
                    }}
                  >
                    Remove
                  </button>
                ) : (
                  <button className="remove" aria-label={`Remove ${s.name}`} onClick={() => setConfirming(s.id)}>
                    <Trash2 aria-hidden="true" />
                  </button>
                )}
              </li>
            )
          })}
          {uploading.map((name) => (
            <li key={name} className="source source-filing" aria-live="polite">
              <span className="source-name">{name}</span>
              <span className="typed source-meta">Filing and indexing…</span>
            </li>
          ))}
        </ul>
      )}

      {!sources.length && !busy && (
        <div className="rail-empty">
          <p>Nothing filed yet. Add your lecture notes, or start with a sample set.</p>
          <button className="btn-cream-outline" onClick={onSample}>
            Try the sample notes
          </button>
        </div>
      )}
      {sources.length > 0 && !hasSample && !busy && (
        <button className="btn-cream-link" onClick={onSample}>
          Add the sample notes
        </button>
      )}
      {dragging && <div className="drop-hint" aria-hidden="true">Drop to add these notes</div>}
    </aside>
  )
}
