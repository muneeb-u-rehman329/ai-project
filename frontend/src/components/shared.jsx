import { useEffect, useState } from 'react'
import { pageLabel } from '../format'

// Small pieces used by several panels.

// Loads data for the selected sources the first time a tab is shown, and again when the selection changes.
export function useScopedData(load, scopeKey, visible) {
  const [state, setState] = useState({ key: null, data: null, error: null, loading: false })
  const run = () => {
    setState((s) => ({ ...s, loading: true, error: null }))
    load()
      .then((data) => setState({ key: scopeKey, data, error: null, loading: false }))
      .catch((e) => setState({ key: scopeKey, data: null, error: e.message, loading: false }))
  }
  useEffect(() => {
    if (visible && scopeKey && state.key !== scopeKey && !state.loading) run()
  }, [visible, scopeKey]) // eslint-disable-line react-hooks/exhaustive-deps
  return [state, run]
}

// "S2 · p. 6" - opens the source reader on that page.
export function Ref({ sources, sourceId, page, quote, onOpen }) {
  const source = sources.find((s) => s.id === sourceId)
  if (!source) return null
  return (
    <button className="ref" onClick={() => onOpen({ source_id: sourceId, page, quotes: quote ? [quote] : [] })}>
      S{source.number} · {pageLabel(source.kind, page)}
    </button>
  )
}

export function Skeleton({ lines = 4 }) {
  return (
    <div className="skeleton" aria-hidden="true">
      {Array.from({ length: lines }, (_, i) => (
        <span key={i} style={{ width: `${[92, 100, 84, 96, 70][i % 5]}%` }} />
      ))}
    </div>
  )
}
