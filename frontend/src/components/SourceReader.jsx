import { useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, X } from 'lucide-react'
import { api } from '../api'
import { pageLabel } from '../format'
import { Skeleton } from './shared'

// Slides in from the right to show the full page a citation came from, with the quoted sentences marked.
export default function SourceReader({ target, sources, onClose, onNavigate }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const headingRef = useRef(null)
  const bodyRef = useRef(null)
  const returnFocus = useRef(null)
  const open = Boolean(target)
  const source = target && sources.find((s) => s.id === target.source_id)

  useEffect(() => {
    if (!target) return
    setData(null)
    setError(null)
    api.page(target.source_id, target.page).then(setData).catch((e) => setError(e.message))
  }, [target?.source_id, target?.page]) // eslint-disable-line react-hooks/exhaustive-deps

  // Move focus into the reader when it opens, and back to where it was when it closes.
  useEffect(() => {
    if (open) {
      returnFocus.current = returnFocus.current || document.activeElement
      headingRef.current?.focus({ preventScroll: true })
    } else if (returnFocus.current) {
      returnFocus.current.focus?.({ preventScroll: true })
      returnFocus.current = null
    }
  }, [open])

  // Bring the first marked sentence into view.
  useEffect(() => {
    bodyRef.current?.querySelector('mark')?.scrollIntoView({ block: 'center' })
  }, [data])

  const quotes = new Set(target?.quotes || [])
  const go = (page) => onNavigate({ source_id: target.source_id, page, quotes: target.quotes })

  return (
    <aside
      className="reader"
      aria-label="Source reader"
      data-open={open || undefined}
      {...(!open && { inert: '' })}
      onKeyDown={(e) => e.key === 'Escape' && onClose()}
    >
      {source && (
        <>
          <header className="reader-head">
            <div>
              <p className="typed reader-call">
                S{source.number} · {pageLabel(source.kind, target.page)} of {source.pages}
              </p>
              <h2 tabIndex={-1} ref={headingRef}>
                {source.name}
              </h2>
            </div>
            <div className="reader-nav">
              <button className="icon-btn" onClick={() => go(target.page - 1)} disabled={target.page <= 1} aria-label="Previous page">
                <ChevronLeft aria-hidden="true" />
              </button>
              <button className="icon-btn" onClick={() => go(target.page + 1)} disabled={target.page >= source.pages} aria-label="Next page">
                <ChevronRight aria-hidden="true" />
              </button>
              <button className="icon-btn" onClick={onClose} aria-label="Close the reader">
                <X aria-hidden="true" />
              </button>
            </div>
          </header>
          <div className="reader-body" ref={bodyRef}>
            {error && <p className="answer-error">{error}</p>}
            {!data && !error && <Skeleton lines={9} />}
            {data &&
              data.sentences.map((s, i) =>
                s.heading ? (
                  <h3 key={i}>{s.text}</h3>
                ) : quotes.has(s.text) ? (
                  <p key={i} className="reader-line">
                    <mark>{s.text}</mark>
                  </p>
                ) : (
                  <p key={i} className="reader-line">
                    {s.text}
                  </p>
                ),
              )}
          </div>
        </>
      )}
    </aside>
  )
}
