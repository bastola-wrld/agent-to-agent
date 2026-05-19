import { create } from 'zustand'

const useStore = create((set, get) => ({
  // Agent logs from WebSocket
  logs: [],
  addLog: (log) =>
    set((state) => ({
      logs: [{ ...log, id: Date.now() + Math.random() }, ...state.logs].slice(0, 200),
    })),
  clearLogs: () => set({ logs: [] }),

  // Solve result
  result: null,
  setResult: (result) => set({ result }),
  clearResult: () => set({ result: null }),

  // Loading state
  isLoading: false,
  setLoading: (v) => set({ isLoading: v }),

  // Active agents (highlighted in the map)
  activeAgents: new Set(),
  setAgentActive: (agent) =>
    set((state) => ({ activeAgents: new Set([...state.activeAgents, agent]) })),
  clearActiveAgents: () => set({ activeAgents: new Set() }),

  // Orders & Products
  orders: [],
  setOrders: (orders) => set({ orders }),

  products: [],
  setProducts: (products) => set({ products }),

  // Active tab
  activeTab: 'orders',
  setActiveTab: (tab) => set({ activeTab: tab }),

  // WebSocket connection status
  wsConnected: false,
  setWsConnected: (v) => set({ wsConnected: v }),
}))

export default useStore
