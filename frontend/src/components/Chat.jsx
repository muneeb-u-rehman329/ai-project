import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Check, CornerDownRight, FilePlus2 } from 'lucide-react'
import AnswerMessage from './Answer'

// Middle panel: the conversation and the question box.
export default function Chat({ messages, sources, selectedCount, suggestions, asked, serverError, onAsk, onSample, onUpload, onOpenReader, onShowWorking }) {
  const [text, setText] = useState('')
  const threadRef = useRef(null)
  const boxRef = useRef(null)
  const fileInput = useRef(null)
  const pending = messages.some((m) => m.pending)
  const canAsk = text.trim().length > 0 && selectedCount > 0 && !pending

  // Keep the newest message in view.
  useEffect(() => {
    const thread = threadRef.current
    if (thread) thread.scrollTo({ top: thread.scrollHeight, behavior: 'smooth' })
  }, [messages])

  // Grow the question box with its text (up to ~5 lines).
  useEffect(() => {
    const box = boxRef.current
    if (!box) return
    box.style.height = 'auto'
    box.style.height = `${Math.min(box.scrollHeight, 150)}px`
  }, [text])

  const submit = (event) => {
    event.preventDefault()
    if (!canAsk) return
    onAsk(text.trim())
    setText('')
  }

  const placeholder = !sources.length
    ? 'Add notes first, then ask anything about them'
    : selectedCount === 0
      ? 'Tick at least one source to ask a question'
      : 'Ask a question about your notes…'

  return (
    <main className="chat panel" data-panel="chat">
      <header className="chat-head">
        <h2>Chat</h2>
        <p>{sources.length ? `Answers use ${selectedCount} of ${sources.length} ${sources.length === 1 ? 'source' : 'sources'}` : 'No notes yet'}</p>
      </header>

      {serverError && (
        <div className="banner" role="alert">
          {serverError}
        </div>
      )}

      <div className="thread" ref={threadRef}>
        {messages.length === 0 ? (
          <div className="chat-empty">
            {sources.length === 0 ? (
              <>
                <h3>Ask your notes anything</h3>
                <p>
                  Add lecture notes or PDFs. Every answer is built from sentences in your own notes and shows the source and page it
                  came from. If your notes don’t cover something, AskMyNotes says so instead of guessing.
                </p>
                <div className="chat-empty-actions">
                  <button className="btn-primary" onClick={() => fileInput.current.click()}>
                    <FilePlus2 aria-hidden="true" /> Add notes
                  </button>
                  <button className="btn-secondary" onClick={onSample}>
                    Try the sample notes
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
                </div>
              </>
            ) : (
              <>
                <h3>What would you like to know?</h3>
                <p>Ask in your own words, or start with a question your notes can answer:</p>
                <ul className="suggestion-list">
                  {suggestions.map((q) => (
                    <li key={q}>
                      <button className="suggestion" data-asked={asked.has(q.toLowerCase()) || undefined} onClick={() => onAsk(q)} disabled={selectedCount === 0}>
                        {asked.has(q.toLowerCase()) ? <Check aria-hidden="true" /> : <CornerDownRight aria-hidden="true" />}
                        {q}
                      </button>
                    </li>
                  ))}
                  {suggestions.length === 0 && <li className="muted">Suggestions appear once your notes are indexed.</li>}
                </ul>
              </>
            )}
          </div>
        ) : (
          messages.map((m) =>
            m.role === 'user' ? (
              <p key={m.id} className="question-bubble">
                {m.text}
              </p>
            ) : (
              <AnswerMessage key={m.id} message={m} onOpenReader={onOpenReader} onShowWorking={onShowWorking} onRetry={onAsk} />
            ),
          )
        )}
      </div>

      <form className="ask" onSubmit={submit}>
        <label htmlFor="question" className="visually-hidden">
          Your question
        </label>
        <textarea
          id="question"
          ref={boxRef}
          rows={1}
          value={text}
          placeholder={placeholder}
          disabled={!sources.length}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) submit(e)
          }}
        />
        <button className="btn-ask" type="submit" disabled={!canAsk}>
          <ArrowUp aria-hidden="true" />
          Ask
        </button>
      </form>
      <p className="ask-hint">Answers only use your notes. Press Enter to ask, Shift + Enter for a new line.</p>
    </main>
  )
}
