import { useState } from 'react'
import { solveProblem } from '../api/client'
import useStore from '../store/useStore'

export function useAgents() {
  const [error, setError] = useState(null)
  const setLoading = useStore((s) => s.setLoading)
  const setResult = useStore((s) => s.setResult)
  const clearResult = useStore((s) => s.clearResult)
  const clearActiveAgents = useStore((s) => s.clearActiveAgents)

  const solve = async (problem) => {
    if (!problem.trim()) return
    setLoading(true)
    setError(null)
    clearResult()
    clearActiveAgents()

    try {
      const data = await solveProblem(problem)
      setResult(data)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  return { solve, error }
}
