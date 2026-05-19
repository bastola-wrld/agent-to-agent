import axios from 'axios'

const BASE_URL = 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 180000, // 3 min — LLM can be slow
  headers: { 'Content-Type': 'application/json' },
})

export const solveProblem = (problem) =>
  api.post('/solve', { problem }).then((r) => r.data)

export const getOrders = () =>
  api.get('/orders').then((r) => r.data)

export const getOrder = (id) =>
  api.get(`/orders/${id}`).then((r) => r.data)

export const getProducts = () =>
  api.get('/products').then((r) => r.data)

export const getAgentLogs = (filters = {}) => {
  const params = new URLSearchParams()
  if (filters.order_id) params.append('order_id', filters.order_id)
  if (filters.agent) params.append('agent', filters.agent)
  if (filters.limit) params.append('limit', filters.limit)
  return api.get(`/agent-logs?${params.toString()}`).then((r) => r.data)
}

export const reindexRAG = () =>
  api.post('/reindex-rag').then((r) => r.data)

export default api
