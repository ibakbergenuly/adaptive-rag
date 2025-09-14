'use client'
method: 'POST', headers: { 'Content-Type': 'application/json' },
body: JSON.stringify({ query, persona })
})
const j = await r.json(); setResp(j); setLoading(false)
}


return (
<main className="p-6 max-w-6xl mx-auto space-y-6">
<h1 className="text-2xl font-bold">Adaptive RAG – Retrieval Budget Optimizer</h1>
<div className="flex gap-2 items-center">
<label>Persona</label>
<select className="border p-2 rounded" value={persona} onChange={e=>setPersona(e.target.value)}>
<option>Exec</option>
<option>Support</option>
<option>Legal</option>
</select>
<input className="flex-1 border p-2 rounded" placeholder="Ask a question…" value={query} onChange={e=>setQuery(e.target.value)} />
<button onClick={ask} disabled={loading} className="px-4 py-2 rounded bg-black text-white">{loading?'Thinking…':'Ask'}</button>
</div>


{resp && (
<div className="grid grid-cols-1 md:grid-cols-3 gap-4">
<div className="md:col-span-2 space-y-4">
<section className="border rounded p-4">
<h2 className="font-semibold mb-2">Answer</h2>
<p className="whitespace-pre-wrap">{resp.answer}</p>
</section>


<section className="border rounded p-4">
<h3 className="font-semibold mb-2">Included Chunks</h3>
<ul className="space-y-2">
{resp.included.map((c: any, i: number) => (
<li key={i} className="border rounded p-2">
<div className="text-sm opacity-70">Score: {c.score.toFixed(3)}</div>
<pre className="text-xs whitespace-pre-wrap">{c.text.slice(0, 500)}…</pre>
</li>
))}
</ul>
</section>
</div>


<aside className="space-y-4">
<section className="border rounded p-4">
<h3 className="font-semibold">Retrieval Budget</h3>
<div className="text-sm">k: {resp.budget.k}</div>
<div className="text-sm">threshold: {resp.budget.threshold}</div>
<div className="text-sm">ctx tokens: {resp.budget.ctx}</div>
<div className="text-sm">diversify: {String(resp.budget.diversify)}</div>
<div className="text-sm">redundancy: {String(resp.budget.redundancy)}</div>
</section>


<section className="border rounded p-4">
<h3 className="font-semibold">Metrics</h3>
<div className="text-sm">latency: {resp.metrics.latency_ms} ms</div>
<div className="text-sm">retrieved: {resp.metrics.retrieved}</div>
<div className="text-sm">included: {resp.metrics.included}</div>
<div className="text-sm">context tokens: {resp.metrics.context_tokens}</div>
</section>


<section className="border rounded p-4">
<h3 className="font-semibold">Excluded (top 10)</h3>
<ul className="space-y-2 max-h-72 overflow-auto">
{resp.excluded.map((c: any, i: number) => (
<li key={i} className="border rounded p-2">
<div className="text-sm">{c.reason}</div>
<div className="text-xs opacity-70">Score: {c.score?.toFixed(3)}</div>
<pre className="text-xs whitespace-pre-wrap">{c.text.slice(0, 240)}…</pre>
</li>
))}
</ul>
</section>
</aside>
</div>
)}
</main>
)
}