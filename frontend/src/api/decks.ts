import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { exportDeckToAnki } from './export'

/**
 * Types for deck API responses
 */
export interface Deck {
  id: string
  name: string
  language: string
  created_at: string
  updated_at: string
}

export interface DeckStats {
  deck_id: string
  due_count: number
  total_cards: number
  new_count: number
  learning_count: number
  review_count: number
}

export interface FailedCard {
  id: number
  word: string
  error: string
}

export interface DeckGenerationStatus {
  ready: number
  generating: number
  failed: number
  failed_cards: FailedCard[]
}

export interface CreateDeckRequest {
  language: string
}

/**
 * Query keys for React Query
 */
export const deckKeys = {
  all: ['decks'] as const,
  lists: () => [...deckKeys.all, 'list'] as const,
  stats: (deckId: string) => [...deckKeys.all, 'stats', deckId] as const,
  generationStatus: (deckId: string) => [...deckKeys.all, 'generation-status', deckId] as const,
}

/**
 * Fetch all decks for the current user
 */
export function useDecks() {
  return useQuery({
    queryKey: deckKeys.lists(),
    queryFn: async () => {
      const response = await api.get<{ decks: Deck[] }>('/api/decks')
      return response.decks
    },
  })
}

/**
 * Fetch stats for a specific deck
 */
export function useDeckStats(deckId: string) {
  return useQuery({
    queryKey: deckKeys.stats(deckId),
    queryFn: () => api.get<DeckStats>(`/api/decks/${deckId}/review/stats`),
    enabled: !!deckId,
  })
}

/**
 * Create a new deck
 */
export function useCreateDeck() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CreateDeckRequest) => api.post<Deck, CreateDeckRequest>('/api/decks', data),
    onSuccess: () => {
      // Invalidate decks list to refetch
      void queryClient.invalidateQueries({ queryKey: deckKeys.lists() })
    },
  })
}

/**
 * Fetch generation status for a deck (ready, generating, failed counts)
 */
export function useDeckGenerationStatus(deckId: string) {
  return useQuery({
    queryKey: deckKeys.generationStatus(deckId),
    queryFn: () => api.get<DeckGenerationStatus>(`/api/decks/${deckId}/generation-status`),
    enabled: !!deckId,
    // Poll every 5 seconds if there are generating cards
    refetchInterval: (query) => {
      const data = query.state.data
      if (data && data.generating > 0) {
        return 5000
      }
      return false
    },
  })
}

/**
 * Retry all failed cards in a deck
 *
 * Detects the type of failure and calls the appropriate endpoint:
 * - Missing enrichment: calls /regenerate-enrichment
 * - Image/audio failure: calls /regenerate
 */
export function useRetryFailedCards() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (deckId: string) => {
      // First get the failed cards
      const status = await api.get<DeckGenerationStatus>(`/api/decks/${deckId}/generation-status`)

      if (!status.failed_cards || status.failed_cards.length === 0) {
        return { retried: 0 }
      }

      // Retry each failed card with the appropriate endpoint
      const results = await Promise.allSettled(
        status.failed_cards.map((card) => {
          // Check if it's an enrichment failure
          if (
            card.error?.includes('Missing definition') ||
            card.error?.includes('Missing example')
          ) {
            return api.post<{ success: boolean }>(`/api/cards/${card.id}/regenerate-enrichment`)
          }
          // Otherwise it's a media generation failure
          return api.post<{ job_id: number }>(`/api/cards/${card.id}/regenerate?job_type=all`)
        })
      )

      const succeeded = results.filter((r) => r.status === 'fulfilled').length
      return { retried: succeeded, total: status.failed_cards.length }
    },
    onSuccess: (_data, deckId) => {
      // Invalidate generation status and stats to show updated counts
      void queryClient.invalidateQueries({ queryKey: deckKeys.generationStatus(deckId) })
      void queryClient.invalidateQueries({ queryKey: deckKeys.stats(deckId) })
    },
  })
}

/**
 * Delete a deck (soft delete)
 */
export function useDeleteDeck() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (deckId: string) => api.delete<Deck>(`/api/decks/${deckId}`),
    onSuccess: () => {
      // Invalidate decks list to refetch
      void queryClient.invalidateQueries({ queryKey: deckKeys.lists() })
    },
  })
}

/**
 * Export a deck to Anki APKG format
 */
export function useExportDeck() {
  return useMutation({
    mutationFn: (deckId: string) => exportDeckToAnki(deckId),
  })
}
