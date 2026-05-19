import { useRef, useEffect } from 'react'
import useStore from '../store/useStore'

const AGENT_COLORS = {
  orchestrator:         { bg: 'bg-purple-500/10',   border: 'border-purple-500/30', text: 'text-purple-400',  dot: 'bg-purple-400' },
  inventory_agent:      { bg: 'bg-emerald-500/10',  border: 'border-emerald-500/30',text: 'text-emerald-400', dot: 'bg-emerald-400' },
  payment_agent:        { bg: 'bg-blue-500/10',     border: 'border-blue-500/30',   text: 'text-blue-400',    dot: 'bg-blue-400' },
  logistics_agent:      { bg: 'bg-orange-500/10',   border: 'border-orange-500/30', text: 'text-orange-400',  dot: 'bg-orange-400' },
  customer_service_agent:{ bg: 'bg-pink-500/10',   border: 'border-pink-500/30',   text: 'text-pink-400',    dot: 'bg-pink-400' },
  system:               { bg: 'bg-slate-500/10',    border: 'border-slate-500/20',  text: 'text-slate-500',   dot: 'bg-slate-500' },
}

const TYPE_ICONS = { start: '▶', log: '◆', done: '✓', error: '✕' }
const TYPE_OPACITY = { start: 'opacity-90', log: 'opacity-70', done: 'opacity-90', error: 'opacity-90' }

function getAgentStyle(agent) {
  return AGENT_COLORS[agent] || AGENT_COLORS.system
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export default function AgentLog() {
  const logs = useStore((s) => s.logs)
  const clearLogs = useStore((s) => s.clearLogs)
  const bottomRef = useRef(null)

  // Auto-scroll to top since new logs are prepended
  // (logs are newest first)

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between mb-3 flex-shrink-0">
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-2">
          Agent Activity
          {logs.length > 0 && (
            <span className="text-xs bg-purple-500/20 text-purple-400 px-1.5 py-0.5 rounded-full">
              {logs.length}
            </span>
          )}
        </h2>
        {logs.length > 0 && (
          <button
            onClick={clearLogs}
            className="text-xs text-slate-600 hover:text-slate-400 transition-colors"
          >
            Clear
          </button>
        )}
      </div>

      {/* Log feed */}
      <div className="flex-1 overflow-y-auto space-y-1.5 min-h-0">
        {logs.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-32 text-slate-700 text-sm gap-2">
            <span className="text-2xl">🤖</span>
            <span>Agent activity will appear here in real time</span>
          </div>
        ) : (
          logs.map((log) => {
            const style = getAgentStyle(log.agent)
            const icon = TYPE_ICONS[log.type] || '◆'
            const opacity = TYPE_OPACITY[log.type] || 'opacity-70'
            return (
              <div
                key={log.id}
                className={`log-entry flex gap-2.5 p-2.5 rounded-lg ${style.bg} border ${style.border} ${opacity}`}
              >
                {/* Dot */}
                <div className="flex-shrink-0 mt-0.5">
                  <div className={`w-1.5 h-1.5 rounded-full ${style.dot} mt-1`} />
                </div>
                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <span className={`text-xs font-semibold ${style.text}`}>
                      {icon} {log.agent?.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs text-slate-700 font-mono">
                      {formatTime(log.timestamp)}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed break-words">
                    {log.message}
                  </p>
                </div>
              </div>
            )
          })
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
