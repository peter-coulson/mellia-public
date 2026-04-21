import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { deckKeys } from './decks'

/**
 * Types for review API
 */
export interface ReviewCard {
  id: string
  word: string
  ipa?: string // IPA pronunciation (based on user's region preference)
  translations?: string // English translations (comma-separated)
  type?: string // Part of speech (noun, verb, etc.)
  gender?: string // Grammatical gender: m, f, mf, n, m-p, f-p (nouns only)
  image_url?: string
  audio_word_url?: string
  audio_sentence_url?: string
  example?: string // Example sentence in target language
  example_english?: string // English translation of example sentence
  monolingual_definition?: string // Definition in target language
  status: string // 'learning' | 'active' | 'mature'
  learning_step?: number // Non-null means card is in learning phase
}

export interface ReviewSession {
  cards: ReviewCard[]
  total: number
  language: string
}

export interface SubmitReviewRequest {
  rating: 1 | 2 | 3 // 1 = Again, 2 = Hard, 3 = Good
}

/**
 * Query keys for React Query
 */
export const reviewKeys = {
  all: ['review'] as const,
  session: (deckId: string) => [...reviewKeys.all, 'session', deckId] as const,
}

/**
 * Fetch review session for a deck (cards due for review)
 */
export function useReviewSession(deckId: string) {
  return useQuery({
    queryKey: reviewKeys.session(deckId),
    queryFn: () => api.get<ReviewSession>(`/api/decks/${deckId}/review/session`),
    enabled: !!deckId,
    staleTime: 0, // Always fetch fresh review session
  })
}

/**
 * Submit a review rating for a card
 */
export function useSubmitReview() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ cardId, rating }: { cardId: string; rating: 1 | 2 | 3 }) =>
      api.post<void, SubmitReviewRequest>(`/api/cards/${cardId}/review`, { rating }),
    onSuccess: () => {
      // Invalidate deck stats since review may change due counts
      void queryClient.invalidateQueries({ queryKey: deckKeys.all })
    },
  })
}
