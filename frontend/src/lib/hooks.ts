import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { api, type Assessment, type AssessmentRow, type Child, type Clinician, type Overview } from './api'

export const useMe = () =>
  useQuery({ queryKey: ['me'], queryFn: () => api.get<Clinician>('/auth/me'), retry: false, staleTime: 300_000 })
export const useOverview = () => useQuery({ queryKey: ['overview'], queryFn: () => api.get<Overview>('/overview') })
export const useChildren = (search = '') =>
  useQuery({
    queryKey: ['children', search],
    queryFn: () => api.get<Child[]>(`/children?search=${encodeURIComponent(search)}`),
    placeholderData: (previous) => previous,
  })
export const useChild = (id: string) =>
  useQuery({ queryKey: ['children', 'one', id], queryFn: () => api.get<Child>(`/children/${id}`) })
export const useAssessment = (id: string, enabled = true) =>
  useQuery({ queryKey: ['assessments', 'one', id], queryFn: () => api.get<Assessment>(`/assessments/${id}`), enabled })
export const useAssessments = (params: Record<string, string | number>) => {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== '').map(([k, v]) => [k, String(v)]),
  ).toString()
  return useQuery({
    queryKey: ['assessments', 'list', query],
    queryFn: () => api.get<{ items: AssessmentRow[]; total: number }>(`/assessments?${query}`),
    placeholderData: (previous) => previous,
  })
}

export function useDebounced<T>(value: T, delay = 250): T {
  const [current, setCurrent] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setCurrent(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return current
}

export function useTitle(title: string) {
  useEffect(() => {
    document.title = `${title} · Digital Behaviour Assessment`
  }, [title])
}
