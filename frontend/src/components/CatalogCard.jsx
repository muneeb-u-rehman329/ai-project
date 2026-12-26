import { useEffect, useRef } from 'react'
import { BookOpen, X } from 'lucide-react'
import { highlight, pageLabel } from '../format'

// The signature: a citation is "pulled out of the drawer" as a typed catalog card.
// Numbered guide tabs on top switch between the passages used in the answer.
export default function CatalogCard({ citations, active, onSelect, onOpen, onClose }) {
  const ref = useRef(null)
  const c = citations.find((x) => x.n === active)

  // Make sure the pulled card is visible (it can open below the fold on small screens).
  useEffect(() => {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ref.current?.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' })
  }, [active])

  if (!c) return null

  return (
    <div className="catalog" ref={ref}>
      <div className="guide-tabs" role="tablist" aria-label="Passages used in this answer">
        {citations.map((x) => (
          <button
            key={x.n}
            role="tab"
            aria-selected={x.n === active}
            className="guide-tab"
            onClick={() => onSelect(x.n)}
          >
            {x.n}
          </button>
        ))}
      </div>
      <div className="card" role="tabpanel" key={active}>
        <p className="stamp">From your notes</p>
        <h4 className="card-subject">{c.subject || c.source}</h4>
        <p className="card-call">
          S{c.number} · {c.source} · {pageLabel(c.kind, c.page)}
        </p>
        <p className="card-passage">
          {highlight(c.passage, c.quotes).map((part, i) => (part.mark ? <mark key={i}>{part.text}</mark> : <span key={i}>{part.text}</span>))}
        </p>
        <div className="card-foot">
          <button className="btn-text" onClick={() => onOpen({ source_id: c.source_id, page: c.page, quotes: c.quotes })}>
            <BookOpen aria-hidden="true" /> Open {pageLabel(c.kind, c.page)}
          </button>
          <button className="icon-btn" onClick={onClose} aria-label="Put the card back">
            <X aria-hidden="true" />
          </button>
        </div>
        <span className="rod-hole" aria-hidden="true" />
      </div>
    </div>
  )
}
