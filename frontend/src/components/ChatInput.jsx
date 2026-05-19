import { useState, useRef } from 'react'
import { useAgents } from '../hooks/useAgents'
import useStore from '../store/useStore'

const SCENARIOS = [
  "Customer Alice's order has not arrived and tracking shows in transit for 5 days",
  "Payment failed twice for order 4, customer is frustrated",
  "Wireless Headphones stock is running out, what should we do",
  "Customer wants to return a Laptop Pro X they bought 10 days ago",
  "Smartphone Ultra is out of stock but 3 orders just came in",
]

export default function ChatInput() {
  const [value, setValue] = useState('')
  const { solve, error } = useAgents()
  const isLoading = useStore((s) => s.isLoading)
  const result = useStore((s) => s.result)
  const wsConnected = useStore((s) => s.wsConnected)
  const textareaRef = useRef(null)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!value.trim() || isLoading) return
    solve(value)
    setValue('')
  }

  const handleScenario = (s) => {
    setValue(s)
    textareaRef.current?.focus()
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider">
          Problem Input
        </h2>
        <div className="flex items-center gap-2">
          <div className={`pulse-dot ${wsConnected ? 'bg-emerald-400' : 'bg-red-500'}`} />
          <span className="text-xs text-slate-500">
            {wsConnected ? 'Live' : 'Connecting...'}
          </span>
        </div>
      </div>

      {/* Textarea */}
      <form onSubmit={handleSubmit} className="relative">
        <textarea
          ref={textareaRef}
          id="problem-input"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Describe a business problem... (Enter to send)"
          rows={3}
          disabled={isLoading}
          className="w-full glass rounded-xl px-4 py-3 text-sm text-slate-200 placeholder-slate-600
                     resize-none focus:outline-none focus:ring-1 focus:ring-purple-500/50
                     disabled:opacity-50 disabled:cursor-not-allowed transition-all"
        />
        <button
          type="submit"
          disabled={isLoading || !value.trim()}
          className="absolute bottom-3 right-3 px-3 py-1.5 rounded-lg text-xs font-semibold
                     bg-purple-600 hover:bg-purple-500 disabled:opacity-40 disabled:cursor-not-allowed
                     text-white transition-all flex items-center gap-1.5"
        >
          {isLoading ? (
            <>
              <span className="inline-block w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Running...
            </>
          ) : (
            <>
              <span>⚡</span> Solve
            </>
          )}
        </button>
      </form>

      {/* Quick scenario buttons */}
      <div className="flex flex-col gap-1.5">
        <span className="text-xs text-slate-600 font-medium">Quick scenarios:</span>
        <div className="flex flex-wrap gap-1.5">
          {SCENARIOS.map((s, i) => (
            <button
              key={i}
              onClick={() => handleScenario(s)}
              disabled={isLoading}
              className="text-xs px-2.5 py-1 rounded-lg bg-dark-800 border border-slate-700/50
                         text-slate-400 hover:text-slate-200 hover:border-purple-500/50 hover:bg-dark-700
                         transition-all disabled:opacity-40 disabled:cursor-not-allowed truncate max-w-[220px]"
              title={s}
            >
              {i + 1}. {s.slice(0, 40)}...
            </button>
          ))}
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
          ⚠️ {error}
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="glass rounded-xl p-4 border border-purple-500/20 glow-orchestrator">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs font-semibold text-purple-400 uppercase tracking-wider">Final Answer</span>
            <span className="text-xs text-slate-600">
              {result.agents_used?.length} agent{result.agents_used?.length !== 1 ? 's' : ''} used
            </span>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">{result.result}</p>
          {result.agents_used?.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mt-3">
              {result.agents_used.map((agent) => (
                <span key={agent} className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700/50">
                  {agent.replace('_', ' ')}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
