import useStore from '../store/useStore'

const AGENTS = [
  { id: 'orchestrator',          label: 'Orchestrator',    color: '#a855f7', x: 200, y: 80  },
  { id: 'inventory_agent',       label: 'Inventory',       color: '#22c55e', x: 60,  y: 220 },
  { id: 'payment_agent',         label: 'Payment',         color: '#3b82f6', x: 150, y: 240 },
  { id: 'logistics_agent',       label: 'Logistics',       color: '#f97316', x: 250, y: 240 },
  { id: 'customer_service_agent',label: 'Customer Svc',   color: '#ec4899', x: 340, y: 220 },
]

const EDGES = [
  ['orchestrator', 'inventory_agent'],
  ['orchestrator', 'payment_agent'],
  ['orchestrator', 'logistics_agent'],
  ['orchestrator', 'customer_service_agent'],
]

const RAG_NODE = { id: 'rag', label: 'RAG / ChromaDB', color: '#64748b', x: 200, y: 310 }

export default function AgentMap() {
  const activeAgents = useStore((s) => s.activeAgents)
  const isLoading = useStore((s) => s.isLoading)

  const allNodes = [...AGENTS, RAG_NODE]
  const ragEdges = AGENTS.filter((a) => a.id !== 'orchestrator').map((a) => [a.id, 'rag'])

  const getNode = (id) => allNodes.find((n) => n.id === id)

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between mb-3 flex-shrink-0">
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider">
          Agent Network
        </h2>
        {isLoading && (
          <span className="text-xs text-purple-400 animate-pulse">Agents running...</span>
        )}
      </div>

      <div className="flex-1 flex items-center justify-center min-h-0">
        <svg viewBox="0 0 400 380" className="w-full max-h-[340px]">
          <defs>
            {AGENTS.map((a) => (
              <filter key={a.id} id={`glow-${a.id}`} x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation={activeAgents.has(a.id) ? "8" : "3"} result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            ))}
            <filter id="glow-rag" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
          </defs>

          {/* Orchestrator → Specialist edges */}
          {EDGES.map(([from, to]) => {
            const f = getNode(from)
            const t = getNode(to)
            const isActive = activeAgents.has(to) || (isLoading && activeAgents.has(from))
            return (
              <line
                key={`${from}-${to}`}
                x1={f.x} y1={f.y}
                x2={t.x} y2={t.y}
                stroke={isActive ? '#a855f7' : '#1e293b'}
                strokeWidth={isActive ? "1.5" : "1"}
                strokeDasharray="4 4"
                className={isActive ? 'node-line' : ''}
                opacity={isActive ? 0.8 : 0.4}
              />
            )
          })}

          {/* Specialist → RAG edges */}
          {ragEdges.map(([from]) => {
            const f = getNode(from)
            const t = RAG_NODE
            const isActive = activeAgents.has(from)
            return (
              <line
                key={`${from}-rag`}
                x1={f.x} y1={f.y}
                x2={t.x} y2={t.y}
                stroke={isActive ? f.color : '#0f172a'}
                strokeWidth={isActive ? "1.5" : "1"}
                strokeDasharray="3 5"
                opacity={isActive ? 0.6 : 0.3}
              />
            )
          })}

          {/* RAG node */}
          <g>
            <rect
              x={RAG_NODE.x - 60} y={RAG_NODE.y - 14}
              width="120" height="28"
              rx="8"
              fill="#0a0f1e"
              stroke="#1e293b"
              strokeWidth="1"
            />
            <text
              x={RAG_NODE.x} y={RAG_NODE.y + 4}
              textAnchor="middle"
              fill="#64748b"
              fontSize="9"
              fontFamily="Inter, sans-serif"
              fontWeight="600"
            >
              {RAG_NODE.label}
            </text>
          </g>

          {/* Agent nodes */}
          {AGENTS.map((agent) => {
            const isActive = activeAgents.has(agent.id)
            const r = agent.id === 'orchestrator' ? 28 : 22
            return (
              <g key={agent.id} filter={`url(#glow-${agent.id})`}>
                {/* Outer ring when active */}
                {isActive && (
                  <circle
                    cx={agent.x} cy={agent.y} r={r + 8}
                    fill="none"
                    stroke={agent.color}
                    strokeWidth="1"
                    opacity="0.3"
                  />
                )}
                {/* Main circle */}
                <circle
                  cx={agent.x} cy={agent.y} r={r}
                  fill={isActive ? agent.color + '33' : '#0d1425'}
                  stroke={agent.color}
                  strokeWidth={isActive ? "2" : "1.5"}
                  opacity={isActive ? 1 : 0.6}
                />
                {/* Agent icon/initial */}
                <text
                  x={agent.x} y={agent.y - 2}
                  textAnchor="middle"
                  fill={agent.color}
                  fontSize={agent.id === 'orchestrator' ? '14' : '11'}
                  fontFamily="Inter, sans-serif"
                  fontWeight="700"
                  opacity={isActive ? 1 : 0.7}
                >
                  {agent.id === 'orchestrator' ? '⬡' : agent.label.charAt(0)}
                </text>
                {/* Label */}
                <text
                  x={agent.x} y={agent.y + (agent.id === 'orchestrator' ? 42 : 36)}
                  textAnchor="middle"
                  fill={isActive ? agent.color : '#475569'}
                  fontSize="8"
                  fontFamily="Inter, sans-serif"
                  fontWeight="600"
                >
                  {agent.label}
                </text>
              </g>
            )
          })}
        </svg>
      </div>
    </div>
  )
}
