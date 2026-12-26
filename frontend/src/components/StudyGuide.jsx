import { ChevronRight, RotateCcw } from 'lucide-react'
import { api } from '../api'
import { capitalize } from '../format'
import { AnswerBody } from './Answer'
import { Ref, Skeleton, useScopedData } from './shared'

// Overview, key terms, key points per source and review questions - all copied from the notes.
export default function StudyGuide({ sources, scope, scopeKey, onOpenReader, visible }) {
  const [guide, reload] = useScopedData(() => api.studyGuide(scope), scopeKey, visible)
  const g = guide.data

  const openCitation = (answer) => (n) => {
    const c = answer.citations.find((x) => x.n === n)
    if (c) onOpenReader({ source_id: c.source_id, page: c.page, quotes: c.quotes })
  }

  return (
    <>
      <div className="section-head">
        <h3>Overview</h3>
        <button className="btn-quiet" onClick={reload} disabled={guide.loading}>
          <RotateCcw aria-hidden="true" /> Rebuild
        </button>
      </div>
      {guide.loading && !g && <Skeleton lines={10} />}
      {guide.error && <p className="answer-error">{guide.error}</p>}
      {g && (
        <>
          <p className="guide-overview">
            {g.overview.map((s, i) => (
              <span key={i}>
                {s.quote} <Ref sources={sources} sourceId={s.source_id} page={s.page} quote={s.quote} onOpen={onOpenReader} />{' '}
              </span>
            ))}
          </p>

          {g.key_terms.length > 0 && (
            <>
              <h3>Key terms</h3>
              <dl className="glossary">
                {g.key_terms.map((t) => (
                  <div key={t.term}>
                    <dt className="typed">{capitalize(t.term)}</dt>
                    <dd>
                      {t.definition} <Ref sources={sources} sourceId={t.source_id} page={t.page} quote={t.quote} onOpen={onOpenReader} />
                    </dd>
                  </div>
                ))}
              </dl>
            </>
          )}

          <h3>Key points by source</h3>
          {g.sources.map((s) => (
            <div key={s.id} className="guide-source">
              <h4>
                <span className="typed">S{s.number}</span> {s.name}
              </h4>
              <ul className="summary-list">
                {s.points.map((p, i) => (
                  <li key={i}>
                    {p.quote} <Ref sources={sources} sourceId={p.source_id} page={p.page} quote={p.quote} onOpen={onOpenReader} />
                  </li>
                ))}
              </ul>
            </div>
          ))}

          {g.review.length > 0 && (
            <>
              <h3>Review questions</h3>
              <p className="muted">Try to answer first, then open the answer.</p>
              <div className="review">
                {g.review.map((r) => (
                  <details key={r.question}>
                    <summary>
                      <ChevronRight aria-hidden="true" />
                      {r.question}
                    </summary>
                    <div className="review-answer">
                      {r.grounded ? <AnswerBody answer={r} active={null} onCite={openCitation(r)} /> : <p className="muted">Not in your notes.</p>}
                    </div>
                  </details>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </>
  )
}
