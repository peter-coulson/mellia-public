import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { deckKeys } from './decks'
import { queueKeys } from './queue'

// ============================================
// Types
// ============================================

// ImageStyle is now dynamic from backend config - use string type
export type ImageStyle = string

export interface Sense {
  id: string // sense_group_id (hash, stable across rebuilds)
  sense_id: number // Database ID (for FK references)
  meaning: string
  example?: string
  exampleEnglish?: string
}

export interface NextSenseResponse {
  word: string
  ipa: string
  audio_url?: string
  sense: Sense
  remaining_senses: number
}

export interface CreateCardRequest {
  deck_id: string
  word: string
  sense_id: number // Database ID (for FK references)
  sense_group_id: string
  prompt: string
  image_style: ImageStyle
}

export interface CreateCardResponse {
  id: string // Backend returns "id", not "card_id"
  job_id: string
}

export type JobStatus = 'pending' | 'processing' | 'completed' | 'failed'

export interface JobResult {
  image_url: string | null
  audio_word_url: string | null
  audio_sentence_url: string | null
}

export interface JobStatusResponse {
  status: JobStatus
  result?: JobResult
  error?: string
}

export interface SkipSenseRequest {
  language: string
  word: string
  sense_id: number // Database ID (for FK references)
  sense_group_id: string
}

// ============================================
// Query Keys
// ============================================

export const addWordsKeys = {
  all: ['addWords'] as const,
  nextSense: (deckId: string) => [...addWordsKeys.all, 'nextSense', deckId] as const,
  job: (jobId: string) => [...addWordsKeys.all, 'job', jobId] as const,
}

// ============================================
// Hooks
// ============================================

/**
 * Hook to fetch the next sense to create a card for
 */
export function useNextSense(deckId: string) {
  return useQuery({
    queryKey: addWordsKeys.nextSense(deckId),
    queryFn: () => api.get<NextSenseResponse>(`/api/add/${deckId}/next`),
    enabled: Boolean(deckId),
    staleTime: 0, // Always refetch to get latest sense
    retry: false, // Don't retry on 404 (no more senses)
  })
}

/**
 * Hook to create a new card
 */
export function useCreateCard() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CreateCardRequest) =>
      api.post<CreateCardResponse, CreateCardRequest>('/api/cards', data),
    onSuccess: (_data, variables) => {
      // Invalidate deck stats since we're adding a card
      void queryClient.invalidateQueries({
        queryKey: deckKeys.stats(variables.deck_id),
      })
    },
  })
}

/**
 * Hook to poll for job status
 * Polls every 1 second when job is pending or processing
 */
export function useJobStatus(jobId: string | null) {
  return useQuery({
    queryKey: addWordsKeys.job(jobId ?? ''),
    queryFn: () => api.get<JobStatusResponse>(`/api/jobs/${jobId}`),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data) return 1000
      if (data.status === 'pending' || data.status === 'processing') {
        return 1000 // Poll every second
      }
      return false // Stop polling when completed or failed
    },
  })
}

/**
 * Hook to skip a sense
 */
export function useSkipSense() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: SkipSenseRequest) =>
      api.post<void, SkipSenseRequest>('/api/queue/skip-sense', data),
    onSuccess: (_data, variables) => {
      // Invalidate queue data
      void queryClient.invalidateQueries({
        queryKey: queueKeys.browser(variables.language),
      })
      void queryClient.invalidateQueries({
        queryKey: queueKeys.detail(variables.language, variables.word),
      })
      // Invalidate next sense - force refetch
      void queryClient.invalidateQueries({
        queryKey: addWordsKeys.all,
      })
    },
  })
}

/**
 * Hook to skip an entire word (all senses)
 */
export function useSkipWord() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: Omit<SkipSenseRequest, 'sense_id' | 'sense_group_id'>) =>
      api.post<void, Omit<SkipSenseRequest, 'sense_id' | 'sense_group_id'>>(
        '/api/queue/skip-word',
        data
      ),
    onSuccess: (_data, variables) => {
      // Invalidate queue data
      void queryClient.invalidateQueries({
        queryKey: queueKeys.browser(variables.language),
      })
      // Invalidate next sense - force refetch
      void queryClient.invalidateQueries({
        queryKey: addWordsKeys.all,
      })
    },
  })
}
