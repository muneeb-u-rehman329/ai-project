// Small helpers shared by the components.

export const TYPE_LABEL = {
  definition: 'Definition',
  explanation: 'Explanation',
  list: 'List',
  comparison: 'Comparison',
  summary: 'Summary',
}

// PDFs have real pages; text files are cut into parts.
export const pageLabel = (kind, page) => (kind === 'pdf' ? `p. ${page}` : `part ${page}`)

export const sourceTitle = (name) => name.replace(/\.(pdf|txt|md)$/i, '')

export const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1)

export const percent = (value) => `${Math.round(value * 100)}%`

// Split `text` into plain and marked parts, marking every quote found in it.
export function highlight(text, quotes = []) {
  const ranges = quotes
    .map((quote) => [text.indexOf(quote), quote.length])
    .filter(([start]) => start >= 0)
    .map(([start, length]) => [start, start + length])
    .sort((a, b) => a[0] - b[0])
  const parts = []
  let at = 0
  for (const [start, end] of ranges) {
    if (start < at) continue
    if (start > at) parts.push({ text: text.slice(at, start) })
    parts.push({ text: text.slice(start, end), mark: true })
    at = end
  }
  if (at < text.length) parts.push({ text: text.slice(at) })
  return parts
}

export const newId = () => (crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random()))
