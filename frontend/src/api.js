// All calls to the Flask backend. Vite forwards /api to http://127.0.0.1:5050 (see vite.config.js).

const OFFLINE = "Can't reach the AskMyNotes server. Start it with `python app.py` in the backend folder."

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new Error(OFFLINE)
  }
  let data = null
  try {
    data = await response.json()
  } catch {
    // no JSON body
  }
  if (!response.ok) {
    if (!data && response.status >= 500) throw new Error(OFFLINE)
    throw new Error(data?.error || `Something went wrong (${response.status}).`)
  }
  return data
}

const post = (path, body) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) })

export const api = {
  sources: () => request('/sources'),
  upload: (files) => {
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    return request('/sources', { method: 'POST', body: form })
  },
  sample: () => request('/sources/sample', { method: 'POST' }),
  remove: (id) => request(`/sources/${id}`, { method: 'DELETE' }),
  page: (id, number) => request(`/sources/${id}/pages/${number}`),
  ask: (question, sourceIds) => post('/ask', { question, source_ids: sourceIds }),
  summary: (sourceIds) => post('/summary', { source_ids: sourceIds }),
  questions: (sourceIds) => post('/questions', { source_ids: sourceIds }),
  studyGuide: (sourceIds) => post('/study-guide', { source_ids: sourceIds }),
  quiz: (sourceIds) => post('/quiz', { source_ids: sourceIds }),
  model: () => request('/model'),
}
