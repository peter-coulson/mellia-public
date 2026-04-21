import { useQuery } from '@tanstack/react-query'
import { api } from './client'

// ============================================
// Types
// ============================================

export interface SkippedSense {
  id: string
  meaning: string
  definition?: string
  example?: string
  status: 'skipped'
}

export interface SkippedWordDetail {
  word: string
  ipa: string
  audio_url?: string
  senses: SkippedSense[]
}

// ============================================
// Query Keys
// ============================================

export const skippedKeys = {
  all: ['skipped'] as const,
  list: (language: string) => [...skippedKeys.all, 'list', language] as const,
  detail: (language: string, word: string) =>
    [...skippedKeys.all, 'detail', language, word] as const,
}

// ============================================
// Hooks
// ============================================

/**
 * Hook to fetch details of a skipped word with all its skipped senses.
 */
export function useSkippedWordDetail(language: string, word: string) {
  return useQuery({
    queryKey: skippedKeys.detail(language, word),
    queryFn: () =>
      api.get<SkippedWordDetail>(`/api/skipped/${language}/${encodeURIComponent(word)}`),
    enabled: Boolean(language) && Boolean(word),
    staleTime: 60_000,
  })
}
