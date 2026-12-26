import { useEffect, useState } from 'react'
import { Check, RotateCcw, X } from 'lucide-react'
import { api } from '../api'
import { Ref, Skeleton, useScopedData } from './shared'

const LETTERS = ['A', 'B', 'C', 'D']

// Fill-in-the-blank multiple choice built from definition sentences in the notes.
export default function Quiz({ sources, scope, scopeKey, onOpenReader, visible }) {
  const [quiz, reload] = useScopedData(() => api.quiz(scope), scopeKey, visible)
  const [chosen, setChosen] = useState({}) // question index -> option index
  useEffect(() => setChosen({}), [quiz.data])

  const questions = quiz.data || []
  const answered = Object.keys(chosen).length
  const correct = questions.filter((q, i) => chosen[i] === q.answer).length

  return (
    <>
      <div className="section-head">
        <h3>
          Quiz
          {questions.length > 0 && (
            <span className="typed quiz-score" aria-live="polite">
              {answered === 0 ? `${questions.length} questions` : `${correct} of ${answered} correct`}
            </span>
          )}
        </h3>
        <button className="btn-quiet" onClick={reload} disabled={quiz.loading}>
          <RotateCcw aria-hidden="true" /> New quiz
        </button>
      </div>
      {quiz.loading && !quiz.data && <Skeleton lines={8} />}
      {quiz.error && <p className="answer-error">{quiz.error}</p>}
      {quiz.data && questions.length === 0 && (
        <p className="studio-empty">Not enough definitions in these notes to build a quiz. Add notes that define a few terms.</p>
      )}

      <ol className="quiz">
        {questions.map((q, i) => {
          const pick = chosen[i]
          const done = pick !== undefined
          const [before, after] = q.prompt.split('_____')
          return (
            <li key={i} className="quiz-item">
              <p className="quiz-prompt">
                {before}
                <span className="blank" aria-label="blank">
                  {done ? q.options[q.answer] : ''}
                </span>
                {after}
              </p>
              <div className="options" role="group" aria-label={`Options for question ${i + 1}`}>
                {q.options.map((option, j) => {
                  const state = !done ? undefined : j === q.answer ? 'right' : j === pick ? 'wrong' : 'idle'
                  return (
                    <button key={j} className="option" data-state={state} disabled={done} onClick={() => setChosen((c) => ({ ...c, [i]: j }))}>
                      <span className="typed letter" aria-hidden="true">
                        {LETTERS[j]}
                      </span>
                      <span className="option-text">{option}</span>
                      {state === 'right' && <Check aria-label="correct answer" />}
                      {state === 'wrong' && <X aria-label="your answer, wrong" />}
                    </button>
                  )
                })}
              </div>
              {done && (
                <p className="quiz-feedback">
                  {pick === q.answer ? 'Correct.' : `The answer is “${q.options[q.answer]}”.`} See it in your notes:{' '}
                  <Ref sources={sources} sourceId={q.source_id} page={q.page} quote={q.quote} onOpen={onOpenReader} />
                </p>
              )}
            </li>
          )
        })}
      </ol>
    </>
  )
}
