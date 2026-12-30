export type Passage = {
  n: number
  chunk_id: number
  doc: string
  title: string
  source: string | null
  published_at: string | null
  text: string
  score: number
}

export type Retrieval = {
  method: string
  notes: string[]
  ms: number
  passages: Passage[]
}

export type Done = {
  answer: string
  explanation: string
  abstained: boolean
  claims: { text: string; citations: number[] }[]
  cited: number[]
  seconds: number
}

export type StreamError = { code: string; message: string }

export type PassageDetail = {
  chunk_id: number
  title: string
  source: string | null
  url: string | null
  published_at: string | null
  before: string
  passage: string
  after: string
  truncated_before: boolean
  truncated_after: boolean
}

export type Health = {
  db: boolean
  embedder: boolean | null  // null: not used by the server's config
  generator: boolean
  reranker: boolean
  method: string
  rerank: string
}

type Handlers = {
  onRetrieval: (r: Retrieval) => void
  onToken: (t: string) => void
  onDone: (d: Done) => void
  onError: (e: StreamError) => void
}

// EventSource is GET-only, so the POST stream is parsed by hand.
export async function ask(question: string, h: Handlers, signal: AbortSignal) {
  const res = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
    signal,
  })
  if (res.status === 429) {
    const body = await res.json()
    h.onError({
      code: 'rate_limited',
      message: `Too many questions. Try again in ${Math.ceil(body.retry_after_s)} s.`,
    })
    return
  }
  if (!res.ok || !res.body) {
    const msg = res.status === 422 ? 'Ask a question between 3 and 1,000 characters.' : `Server error (${res.status}).`
    h.onError({ code: 'http', message: msg })
    return
  }
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  let buf = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buf += value.replace(/\r\n/g, '\n')
    let i
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const block = buf.slice(0, i)
      buf = buf.slice(i + 2)
      let event = 'message'
      const data: string[] = []
      for (const line of block.split('\n')) {
        if (line.startsWith('event:')) event = line.slice(6).trim()
        else if (line.startsWith('data:')) data.push(line.slice(5).trimStart())
      }
      if (!data.length) continue
      const payload = JSON.parse(data.join('\n'))
      if (event === 'retrieval') h.onRetrieval(payload)
      else if (event === 'token') h.onToken(payload.text)
      else if (event === 'done') h.onDone(payload)
      else if (event === 'error') h.onError(payload)
    }
  }
}

export async function getPassage(id: number): Promise<PassageDetail> {
  const r = await fetch(`/api/passages/${id}`)
  if (!r.ok) throw new Error(`passage ${id}: ${r.status}`)
  return r.json()
}

export async function getHealth(): Promise<Health | null> {
  try {
    const r = await fetch('/api/health')
    return await r.json()
  } catch {
    return null
  }
}
