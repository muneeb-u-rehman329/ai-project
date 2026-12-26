import { TYPE_LABEL, pageLabel, percent } from '../format'

const SHAPE = {
  definition: 'The best-matching sentence (sentences that define something get a bonus), then the sentence after it.',
  explanation: 'The best-matching sentence, then the two sentences after it, so it reads like a paragraph.',
  list: 'The list from the notes ("The main steps are:" and its items), or the four best sentences.',
  comparison: 'The two things are found in the question; each gets its own best sentences.',
  summary: 'The sentences closest to the average meaning of the notes (centroid summary).',
}

function Bar({ value, max = 1, strong, marker }) {
  return (
    <span className="bar" aria-hidden="true">
      <span className="bar-fill" data-strong={strong || undefined} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} />
      {marker !== undefined && <span className="bar-marker" style={{ left: `${(marker / max) * 100}%` }} />}
    </span>
  )
}

// Opens the pipeline behind one answer: preprocessing -> Naive Bayes -> KNN -> extractive answer.
export default function HowItWorks({ message, model }) {
  const w = message?.answer?.working
  const answer = message?.answer

  return (
    <div className="working">
      {!w ? (
        <p className="studio-empty">
          Ask a question, then choose <strong>How this answer was found</strong> under the answer to see each step of the pipeline here.
        </p>
      ) : (
        <>
          <p className="working-question">“{answer.question}”</p>
          <ol className="steps">
            <li>
              <h3>
                <span className="step-n typed">1</span> Preprocessing
              </h3>
              <p className="muted">Lowercase, remove stopwords, stem each word. These keywords are what retrieval searches for:</p>
              <p className="tokens">
                {w.keywords.length ? w.keywords.map((t) => <code key={t}>{t}</code>) : <span className="muted">none, every word was a stopword</span>}
              </p>
            </li>
            <li>
              <h3>
                <span className="step-n typed">2</span> Question type · Naive Bayes
              </h3>
              <ul className="bars">
                {w.probabilities.map((p) => (
                  <li key={p.type}>
                    <span>{TYPE_LABEL[p.type]}</span>
                    <Bar value={p.probability} strong={p.type === w.question_type} />
                    <span className="typed num">{percent(p.probability)}</span>
                  </li>
                ))}
              </ul>
            </li>
            <li>
              <h3>
                <span className="step-n typed">3</span> Retrieval · TF-IDF + KNN
              </h3>
              <p className="muted">
                The {w.retrieved.length} nearest chunks by cosine similarity. Below {w.threshold} (the line) the notes don’t cover the question.
              </p>
              {w.retrieved.length === 0 ? (
                <p className="muted">No chunk shares a single keyword with the question.</p>
              ) : (
                <ul className="bars hits">
                  {w.retrieved.map((h, i) => (
                      <li key={i}>
                        <span className="typed">
                          S{h.number} · {pageLabel(h.kind, h.page)}
                        </span>
                        <Bar value={h.score} max={0.6} strong={h.score >= w.threshold} marker={w.threshold} />
                        <span className="typed num">{h.score.toFixed(2)}</span>
                        <span className="hit-preview">{h.passage}…</span>
                      </li>
                  ))}
                </ul>
              )}
            </li>
            <li>
              <h3>
                <span className="step-n typed">4</span> Answer · extractive
              </h3>
              <p>{answer.grounded ? SHAPE[answer.format === 'comparison' ? 'comparison' : w.question_type] : 'Nothing passed the similarity check, so the app refused instead of guessing.'}</p>
              {answer.grounded && (
                <p className="muted">
                  {answer.blocks.reduce((n, b) => n + b.sentences.length, 0)} sentences copied from {answer.citations.length}{' '}
                  {answer.citations.length === 1 ? 'passage' : 'passages'}. No word is written by the model.
                </p>
              )}
            </li>
          </ol>
        </>
      )}

      {model && (
        <div className="model-card">
          <h3>The models</h3>
          <dl>
            <div>
              <dt>Question type</dt>
              <dd>Multinomial Naive Bayes</dd>
            </div>
            <div>
              <dt>Test accuracy</dt>
              <dd className="typed">
                {percent(model.test_accuracy)} on {model.test_size} unseen questions
              </dd>
            </div>
            <div>
              <dt>5-fold CV accuracy</dt>
              <dd className="typed">{percent(model.cv_accuracy)}</dd>
            </div>
            <div>
              <dt>Training data</dt>
              <dd className="typed">{model.dataset_size} labelled questions</dd>
            </div>
            <div>
              <dt>Retriever</dt>
              <dd>TF-IDF + k-Nearest Neighbours (cosine), k = 4</dd>
            </div>
            <div>
              <dt>Index</dt>
              <dd className="typed">
                {model.chunks} chunks from {model.sources} {model.sources === 1 ? 'source' : 'sources'}
              </dd>
            </div>
          </dl>
          <details className="eda">
            <summary>EDA and evaluation charts</summary>
            <div className="eda-grid">
              {['class_distribution', 'question_length', 'first_words', 'confusion_matrix'].map((name) => (
                <a key={name} href={`/api/reports/${name}.png`} target="_blank" rel="noreferrer">
                  <img src={`/api/reports/${name}.png`} alt={name.replace('_', ' ')} loading="lazy" />
                </a>
              ))}
            </div>
          </details>
        </div>
      )}
    </div>
  )
}
