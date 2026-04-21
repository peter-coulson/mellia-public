import { useQuery } from '@tanstack/react-query'
import { api } from './client'
import { useDebounce } from '@/hooks/useDebounce'

// ============================================
// Types
// ============================================

export interface SearchResult {
  word: string
  meaning: string
  sense_count: number
}

export interface SearchResponse {
  words: SearchResult[]
  count: number
}

export interface WordSense {
  id: string
  meaning: string
  definition?: string
  example?: string
  status: 'available' | 'skipped' | 'has_card'
}

export interface WordDetail {
  word: string
  ipa: string
  audio_url?: string
  senses: WordSense[]
}

// ============================================
// Query Keys
// ============================================

export const dictionaryKeys = {
  all: ['dictionary'] as const,
  search: (language: string, query: string) =>
    [...dictionaryKeys.all, 'search', language, query] as const,
  word: (language: string, word: string) =>
    [...dictionaryKeys.all, 'word', language, word] as const,
}

// ============================================
// Hooks
// ============================================

interface UseDictionarySearchOptions {
  debounceMs?: number
  minLength?: number
  enabled?: boolean
}

/**
 * Hook to search dictionary words with built-in debouncing.
 *
 * @param language - Language code (e.g., 'es', 'de')
 * @param query - Search query string
 * @param options - Configuration options
 * @returns Query result with search results and loading state
 */
export function useDictionarySearch(
  language: string,
  query: string,
  options: UseDictionarySearchOptions = {}
) {
  const { debounceMs = 300, minLength = 2, enabled = true } = options

  // Debounce the query to avoid excessive API calls
  const debouncedQuery = useDebounce(query, debounceMs)

  // Track if we're in a "typing" state (query changed but debounce hasn't fired)
  const isTyping = query !== debouncedQuery && query.length >= minLength

  const result = useQuery({
    queryKey: dictionaryKeys.search(language, debouncedQuery),
    queryFn: () =>
      api.get<SearchResponse>(
        `/api/queue/search?language=${language}&q=${encodeURIComponent(debouncedQuery)}`
      ),
    enabled: enabled && Boolean(language) && debouncedQuery.length >= minLength,
    staleTime: 30_000, // 30 seconds
  })

  return {
    ...result,
    // isLoading includes both the debounce waiting and actual fetching
    isLoading: isTyping || result.isLoading,
    // Expose whether we're specifically waiting for debounce
    isDebouncing: isTyping,
  }
}

/**
 * Hook to fetch word details with all senses.
 * Used when expanding a word in the search dropdown.
 *
 * @param language - Language code
 * @param word - The word to fetch details for
 * @param options - Configuration options
 */
export function useWordDetails(
  language: string,
  word: string,
  options: { enabled?: boolean } = {}
) {
  const { enabled = true } = options

  return useQuery({
    queryKey: dictionaryKeys.word(language, word),
    queryFn: () =>
      api.get<WordDetail>(`/api/queue/${language}/${encodeURIComponent(word)}`),
    enabled: enabled && Boolean(language) && Boolean(word),
    staleTime: 60_000, // 1 minute
  })
}
