import { useEffect } from 'react'
import AgentLog from './components/AgentLog'
import AgentMap from './components/AgentMap'
import ChatInput from './components/ChatInput'
import OrderTable from './components/OrderTable'
import ProductTable from './components/ProductTable'
import { useWebSocket } from './hooks/useWebSocket'
import { getOrders, getProducts, reindexRAG } from './api/client'
import useStore from './store/useStore'

export default function App() {
  useWebSocket()

  const orders = useStore((s) => s.orders)
  const setOrders = useStore((s) => s.setOrders)
  const products = useStore((s) => s.products)
  const setProducts = useStore((s) => s.setProducts)
  const activeTab = useStore((s) => s.activeTab)
  const setActiveTab = useStore((s) => s.setActiveTab)
  const isLoading = useStore((s) => s.isLoading)

  useEffect(() => {
    getOrders().then(setOrders).catch(console.error)
    getProducts().then(setProducts).catch(console.error)
  }, [])

  // Refresh data after a solve completes
  const result = useStore((s) => s.result)
  useEffect(() => {
    if (result) {
      getOrders().then(setOrders).catch(console.error)
      getProducts().then(setProducts).catch(console.error)
    }
  }, [result])

  const handleReindex = async () => {
    try {
      const res = await reindexRAG()
      alert(`✅ RAG reindexed: ${res.indexed} docs in ${res.duration_ms}ms`)
    } catch (e) {
      alert('❌ Reindex failed: ' + e.message)
    }
  }

  return (
    <div className="h-screen bg-dark-950 flex flex-col overflow-hidden">

      {/* ── Top Bar ───────────────────────────────────────── */}
      <header className="flex-shrink-0 flex items-center justify-between px-6 py-3 border-b border-slate-800/60 glass">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-purple-600/20 border border-purple-500/30 flex items-center justify-center text-purple-400 font-bold text-sm">
            A2
          </div>
          <div>
            <h1 className="text-sm font-bold gradient-text tracking-tight">A2A Command Centre</h1>
            <p className="text-xs text-slate-600">Multi-Agent E-Commerce Platform</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs text-slate-600">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span>Llama3 · ChromaDB · LlamaIndex</span>
          </div>
          <button
            onClick={handleReindex}
            className="text-xs px-3 py-1.5 rounded-lg border border-slate-700 text-slate-400
                       hover:text-slate-200 hover:border-slate-600 transition-all"
          >
            ↺ Reindex RAG
          </button>
        </div>
      </header>

      {/* ── Main Grid ─────────────────────────────────────── */}
      <main className="flex-1 flex gap-0 overflow-hidden min-h-0">

        {/* LEFT — Chat + Results */}
        <aside className="w-[360px] flex-shrink-0 flex flex-col border-r border-slate-800/60 p-4 gap-4 overflow-hidden">
          <div className="glass rounded-xl p-4">
            <ChatInput />
          </div>
        </aside>

        {/* CENTER — Agent Map + Log */}
        <div className="flex-1 flex flex-col min-w-0 overflow-hidden border-r border-slate-800/60">

          {/* Agent Map */}
          <div className="flex-shrink-0 glass border-b border-slate-800/60 p-4 h-[320px]">
            <AgentMap />
          </div>

          {/* Agent Log */}
          <div className="flex-1 p-4 overflow-hidden min-h-0">
            <AgentLog />
          </div>
        </div>

        {/* RIGHT — Data Tables */}
        <aside className="w-[420px] flex-shrink-0 flex flex-col overflow-hidden">

          {/* Tab Bar */}
          <div className="flex-shrink-0 flex border-b border-slate-800/60 px-4 pt-4 gap-1">
            {['orders', 'products'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-2 text-xs font-semibold rounded-t-lg border-b-2 transition-all capitalize ${
                  activeTab === tab
                    ? 'border-purple-500 text-purple-400'
                    : 'border-transparent text-slate-500 hover:text-slate-300'
                }`}
              >
                {tab}
                <span className="ml-1.5 text-slate-600">
                  ({tab === 'orders' ? orders.length : products.length})
                </span>
              </button>
            ))}
          </div>

          {/* Table content */}
          <div className="flex-1 p-4 overflow-auto min-h-0">
            {activeTab === 'orders' ? (
              <OrderTable orders={orders} />
            ) : (
              <ProductTable products={products} />
            )}
          </div>
        </aside>
      </main>

      {/* ── Loading overlay ────────────────────────────────── */}
      {isLoading && (
        <div className="fixed bottom-4 right-4 glass rounded-xl px-4 py-3 border border-purple-500/30 glow-orchestrator flex items-center gap-3 z-50">
          <div className="w-4 h-4 border-2 border-purple-400/30 border-t-purple-400 rounded-full animate-spin" />
          <div>
            <p className="text-xs font-semibold text-purple-400">Agents working...</p>
            <p className="text-xs text-slate-500">This may take 30-90 seconds</p>
          </div>
        </div>
      )}
    </div>
  )
}
