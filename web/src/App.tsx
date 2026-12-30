import { useEffect, useRef, useState } from 'react'
import {
  ask, getHealth, getPassage,
  type Done, type Health, type Passage, type PassageDetail, type Retrieval, type StreamError,
} from './api'

const EXAMPLES = [
  'Who is the individual associated with the cryptocurrency industry facing a criminal trial on fraud and conspiracy charges, as reported by both The Verge and TechCrunch?',
  'Did TechCrunch report on Apple before The Verge reported on Google in October 2023?',
  'What is the name of the company that Jay Brown, as reported by The Wall Street Journal, recently joined as a board member and, according to Forbes, is also planning to invest in?',
]

type Phase = 'idle' | 'retrieving' | 'streaming' | 'done' | 'error'

export default function App() {
  const [question, setQuestion] = useState('')
  const [phase, setPhase] = useState<Phase>('idle')
  const [retrieval, setRetrieval] = useState<Retrieval | null>(null)
  const [raw, setRaw] = useState('')
  const [done, setDone] = useState<Done | null>(null)
  const [error, setError] = useState<StreamError | null>(null)
  const [open, setOpen] = useState<Passage | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const abort = useRef<AbortController | null>(null)

  useEffect(() => {
    getHealth().then(setHealth)
  }, [])

  async function submit(q: string) {
    const text = q.trim()
    if (text.length < 3 || phase === 'retrieving' || phase === 'streaming') return
    abort.current?.abort()
    const ctl = new AbortController()
    abort.current = ctl
    setQuestion(text)
    setPhase('retrieving')
    setRetrieval(null)
    setRaw('')
    setDone(null)
    setError(null)
    setOpen(null)
    try {
      await ask(text, {
        onRetrieval: (r) => { setRetrieval(r); setPhase('streaming') },
        onToken: (t) => setRaw((s) => s + t),
        onDone: (d) => { setDone(d); setPhase('done') },
        onError: (e) => { setError(e); setPhase('error') },
      }, ctl.signal)
    } catch (e) {
      if ((e as Error).name !== 'AbortError') {
        setError({ code: 'network', message: 'Could not reach the server.' })
        setPhase('error')
      }
    }
  }

  const passages = retrieval?.passages ?? []
  const byN = new Map(passages.map((p) => [p.n, p]))
  const cited = new Set(done?.cited ?? [])
  const busy = phase === 'retrieving' || phase === 'streaming'

  return (
    <div className="page">
      <header className="top">
        <div className="brand">
          <span className="mark" aria-hidden>¶</span>
          <div>
            <h1>News QA</h1>
            <p className="sub">Answers from 609 news articles (Sep–Dec 2023), every claim cited.</p>
          </div>
        </div>
        <HealthDots h={health} />
      </header>

      <form className="ask" onSubmit={(e) => { e.preventDefault(); submit(question) }}>
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(question) } }}
          placeholder="Ask about the news corpus…"
          rows={2}
          maxLength={1000}
          aria-label="Question"
        />
        <button type="submit" disabled={busy || question.trim().length < 3}>
          {phase === 'retrieving' ? 'Searching…' : phase === 'streaming' ? 'Writing…' : 'Ask'}
        </button>
      </form>

      {phase === 'idle' && (
        <div className="examples">
          <span>Try:</span>
          {EXAMPLES.map((q) => (
            <button key={q} className="example" onClick={() => submit(q)}>{q}</button>
          ))}
        </div>
      )}

      {retrieval?.notes.map((n) => <div key={n} className="notice">{n}</div>)}

      <main className="grid">
        <section className="answer" aria-live="polite">
          {phase === 'retrieving' && <div className="skeleton">Searching the articles…</div>}
          {(phase === 'streaming' || (phase === 'error' && raw)) && (
            <Streaming raw={raw} byN={byN} onOpen={setOpen} />
          )}
          {done && (done.abstained
            ? <NotFound done={done} />
            : <Final done={done} byN={byN} onOpen={setOpen} />)}
          {error && <div className="error" role="alert">{error.message}</div>}
          {done && (
            <p className="meta">
              {done.seconds.toFixed(1)} s · retrieval: {retrieval?.method} ({retrieval?.ms.toFixed(0)} ms)
            </p>
          )}
        </section>

        {passages.length > 0 && (
          <aside className="sources">
            <h2>Passages searched</h2>
            <ol>
              {passages.map((p) => (
                <li key={p.chunk_id} className={cited.has(p.chunk_id) ? 'cited' : done ? 'uncited' : ''}>
                  <button onClick={() => setOpen(p)}>
                    <span className="num">{p.n}</span>
                    <span className="ptitle">{p.title}</span>
                    <span className="psrc">{[p.source, p.published_at].filter(Boolean).join(' · ')}</span>
                  </button>
                </li>
              ))}
            </ol>
          </aside>
        )}
      </main>

      {open && <Drawer key={open.chunk_id} p={open} onClose={() => setOpen(null)} />}
    </div>
  )
}

function HealthDots({ h }: { h: Health | null }) {
  if (!h) return <div className="health"><Dot ok={false} label="API" /></div>
  return (
    <div className="health" title={`retrieval: ${h.method}${h.rerank !== 'none' ? ' + ' + h.rerank : ''}`}>
      <span className="mode">{h.method === 'bm25' ? 'keyword + outlet filter' : h.rerank !== 'none' ? 'hybrid + reranker' : h.method}</span>
      <Dot ok={h.db} label="Index" />
      {h.embedder !== null && <Dot ok={h.embedder} label="Embedder" />}
      <Dot ok={h.generator} label="Model" />
    </div>
  )
}

function Dot({ ok, label }: { ok: boolean; label: string }) {
  return <span className={`dot ${ok ? 'ok' : 'down'}`}><i />{label}</span>
}

function Chip({ p, onOpen }: { p?: Passage; onOpen: (p: Passage) => void }) {
  if (!p) return null
  return (
    <button className="chip" onClick={() => onOpen(p)} title={`${p.title} — ${p.source ?? ''}`}>
      {p.n}
    </button>
  )
}

// Render text with [n] markers turned into chips.
function WithChips({ text, byN, onOpen }: { text: string; byN: Map<number, Passage>; onOpen: (p: Passage) => void }) {
  const parts = text.split(/(\[\d+\])/g)
  return (
    <>
      {parts.map((part, i) => {
        const m = part.match(/^\[(\d+)\]$/)
        return m ? <Chip key={i} p={byN.get(Number(m[1]))} onOpen={onOpen} /> : <span key={i}>{part}</span>
      })}
    </>
  )
}

function Streaming({ raw, byN, onOpen }: { raw: string; byN: Map<number, Passage>; onOpen: (p: Passage) => void }) {
  const ans = raw.match(/answer\**\s*:\s*(.*)/i)?.[1] ?? ''
  const expl = raw.match(/explanation\**\s*:\s*([\s\S]*)/i)?.[1] ?? ''
  return (
    <div className="streaming">
      <div className="label">Answer</div>
      <div className="big">{ans || '…'}<span className="caret" /></div>
      {expl && <p className="expl"><WithChips text={expl} byN={byN} onOpen={onOpen} /></p>}
    </div>
  )
}

function Final({ done, byN, onOpen }: { done: Done; byN: Map<number, Passage>; onOpen: (p: Passage) => void }) {
  const uncited = done.claims.filter((c) => c.text && !c.citations.length).length
  return (
    <div>
      <div className="label">Answer</div>
      <div className="big">{done.answer}</div>
      <p className="expl"><WithChips text={done.explanation} byN={byN} onOpen={onOpen} /></p>
      {uncited > 0 && (
        <p className="warnline">{uncited} sentence{uncited > 1 ? 's' : ''} without a citation.</p>
      )}
    </div>
  )
}

function NotFound({ done }: { done: Done }) {
  return (
    <div className="notfound">
      <div className="label">Not in the documents</div>
      <p>The articles don't contain enough to answer this, so no answer is given.</p>
      {done.explanation && <p className="why">{done.explanation.replace(/\[\d+\]/g, '').trim()}</p>}
    </div>
  )
}

function Drawer({ p, onClose }: { p: Passage; onClose: () => void }) {
  const [d, setD] = useState<PassageDetail | null>(null)
  const [err, setErr] = useState(false)
  const mark = useRef<HTMLElement | null>(null)
  // Keyed by chunk_id in the parent, so state starts fresh per passage.
  useEffect(() => {
    getPassage(p.chunk_id).then(setD).catch(() => setErr(true))
  }, [p.chunk_id])
  useEffect(() => { mark.current?.scrollIntoView({ block: 'center' }) }, [d])
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return (
    <div className="scrim" onClick={onClose}>
      <div className="drawer" role="dialog" aria-label={`Passage ${p.n}`} onClick={(e) => e.stopPropagation()}>
        <div className="dhead">
          <span className="num">{p.n}</span>
          <div>
            <h3>{p.title}</h3>
            <p className="psrc">{[p.source, p.published_at].filter(Boolean).join(' · ')}</p>
          </div>
          <button className="close" onClick={onClose} aria-label="Close">×</button>
        </div>
        {err && <div className="error">Could not load this passage.</div>}
        {!d && !err && <div className="skeleton">Loading…</div>}
        {d && (
          <div className="dbody">
            {d.truncated_before && <span className="ell">…</span>}
            <span className="ctx">{d.before}</span>
            <mark ref={mark}>{d.passage}</mark>
            <span className="ctx">{d.after}</span>
            {d.truncated_after && <span className="ell">…</span>}
            {d.url && <p><a href={d.url} target="_blank" rel="noreferrer noopener">Original article ↗</a></p>}
          </div>
        )}
      </div>
    </div>
  )
}
