import { Check, CornerDownRight, RotateCcw } from 'lucide-react'
import { api } from '../api'
import { capitalize } from '../format'
import { Ref, Skeleton, useScopedData } from './shared'
import StudyGuide from './StudyGuide'
import Quiz from './Quiz'
import HowItWorks from './HowItWorks'

const TABS = [
  ['overview', 'Overview'],
  ['guide', 'Study guide'],
  ['quiz', 'Quiz'],
  ['working', 'How it works'],
]

export default function Studio(props) {
  const { tab, onTab, sources, selectedCount, model, workingMessage } = props
  const noNotes = sources.length === 0 || selectedCount === 0

  return (
    <aside className="studio panel" data-panel="studio" aria-label="Studio">
      <div className="studio-head">
        <h2>Studio</h2>
        <div className="tabs" role="tablist" aria-label="Study tools">
          {TABS.map(([key, label]) => (
            <button key={key} role="tab" id={`tab-${key}`} aria-selected={tab === key} aria-controls={`panel-${key}`} onClick={() => onTab(key)}>
              {label}
            </button>
          ))}
        </div>
      </div>

      {TABS.map(([key]) => (
        <section key={key} id={`panel-${key}`} role="tabpanel" aria-labelledby={`tab-${key}`} hidden={tab !== key} className="studio-panel">
          {key === 'working' ? (
            <HowItWorks message={workingMessage} model={model} sources={sources} onOpen={props.onOpenReader} />
          ) : noNotes ? (
            <p className="studio-empty">
              {sources.length === 0
                ? 'Your summary, study guide and quiz appear here once you add notes.'
                : 'Tick at least one source to build study material from it.'}
            </p>
          ) : key === 'overview' ? (
            <Overview {...props} visible={tab === 'overview'} />
          ) : key === 'guide' ? (
            <StudyGuide {...props} visible={tab === 'guide'} />
          ) : (
            <Quiz {...props} visible={tab === 'quiz'} />
          )}
        </section>
      ))}
    </aside>
  )
}

function Overview({ sources, scope, scopeKey, suggestions, asked, onAsk, onOpenReader, visible }) {
  const [summary, reload] = useScopedData(() => api.summary(scope), scopeKey, visible)

  return (
    <>
      <div className="section-head">
        <h3>Summary</h3>
        <button className="btn-quiet" onClick={reload} disabled={summary.loading}>
          <RotateCcw aria-hidden="true" /> Refresh
        </button>
      </div>
      {summary.loading && !summary.data && <Skeleton lines={6} />}
      {summary.error && <p className="answer-error">{summary.error}</p>}
      {summary.data && (
        <>
          <ul className="summary-list">
            {summary.data.sentences.map((s, i) => (
              <li key={i}>
                {s.quote} <Ref sources={sources} sourceId={s.source_id} page={s.page} quote={s.quote} onOpen={onOpenReader} />
              </li>
            ))}
          </ul>
          {summary.data.key_terms.length > 0 && (
            <>
              <h3>Key terms</h3>
              <div className="chips">
                {summary.data.key_terms.map((term) => (
                  <button key={term} className="chip" onClick={() => onAsk(`What is ${term}?`)}>
                    {capitalize(term)}
                  </button>
                ))}
              </div>
            </>
          )}
        </>
      )}

      <h3>Suggested questions</h3>
      {suggestions.length === 0 ? (
        <p className="muted">No suggestions yet.</p>
      ) : (
        <ul className="suggestion-list compact">
          {suggestions.map((q) => (
            <li key={q}>
              <button className="suggestion" data-asked={asked.has(q.toLowerCase()) || undefined} onClick={() => onAsk(q)}>
                {asked.has(q.toLowerCase()) ? <Check aria-hidden="true" /> : <CornerDownRight aria-hidden="true" />}
                {q}
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
