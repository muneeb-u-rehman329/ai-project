import { Fragment, useState } from 'react'
import { CircleAlert, RotateCcw, Route } from 'lucide-react'
import CatalogCard from './CatalogCard'
import { TYPE_LABEL, percent } from '../format'

function Cite({ n, active, onCite }) {
  return (
    <button className="cite" aria-pressed={active === n} aria-label={`Show source ${n}`} onClick={() => onCite(n)}>
      {n}
    </button>
  )
}

// Sentences in a row; a citation tab follows the last sentence of each run from the same passage.
function Sentences({ sentences, active, onCite }) {
  return sentences.map((s, i) => (
    <Fragment key={i}>
      {s.text}
      {s.cite && sentences[i + 1]?.cite !== s.cite && <Cite n={s.cite} active={active} onCite={onCite} />}{' '}
    </Fragment>
  ))
}

export function AnswerBody({ answer, active, onCite }) {
  const blocks = answer.blocks
  if (answer.format === 'comparison') {
    return (
      <div className="compare">
        {blocks.map((b) => (
          <section key={b.heading}>
            <h4 className="typed compare-head">{b.heading}</h4>
            {b.sentences.length ? (
              <p>
                <Sentences sentences={b.sentences} active={active} onCite={onCite} />
              </p>
            ) : (
              <p className="muted">Not in your notes.</p>
            )}
          </section>
        ))}
      </div>
    )
  }
  if (answer.format === 'bullets') {
    return (
      <ul className="answer-list">
        {blocks[0].sentences.map((s, i) => (
          <li key={i}>
            {s.text} {s.cite && <Cite n={s.cite} active={active} onCite={onCite} />}
          </li>
        ))}
      </ul>
    )
  }
  return (
    <p className="answer-text">
      <Sentences sentences={blocks[0].sentences} active={active} onCite={onCite} />
    </p>
  )
}

export default function AnswerMessage({ message, onOpenReader, onShowWorking, onRetry }) {
  const [active, setActive] = useState(null)

  if (message.pending) {
    return (
      <div className="answer" aria-live="polite">
        <p className="typed searching">
          Searching your notes<span className="caret" aria-hidden="true" />
        </p>
      </div>
    )
  }

  if (message.error) {
    return (
      <div className="answer">
        <p className="answer-error" role="alert">
          <CircleAlert aria-hidden="true" /> {message.error}
        </p>
        <button className="btn-quiet" onClick={() => onRetry(message.question)}>
          <RotateCcw aria-hidden="true" /> Try again
        </button>
      </div>
    )
  }

  const answer = message.answer
  const { question_type: type, confidence } = answer.working
  const passages = answer.citations.length

  return (
    <article className="answer">
      {answer.grounded ? (
        <AnswerBody answer={answer} active={active} onCite={(n) => setActive(active === n ? null : n)} />
      ) : (
        <div className="not-found">
          <p className="typed not-found-stamp">Not in your notes</p>
          <p>{answer.blocks[0].sentences[0].text}</p>
        </div>
      )}

      {active && (
        <CatalogCard
          citations={answer.citations}
          active={active}
          onSelect={setActive}
          onOpen={onOpenReader}
          onClose={() => setActive(null)}
        />
      )}

      <div className="answer-meta">
        <span className="typed">
          {TYPE_LABEL[type]} · {percent(confidence)} sure
          {answer.grounded && ` · ${passages} ${passages === 1 ? 'passage' : 'passages'}`}
        </span>
        <button className="btn-quiet" onClick={() => onShowWorking(message.id)}>
          <Route aria-hidden="true" /> How this answer was found
        </button>
      </div>
    </article>
  )
}
