import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'

/**
 * Types for preferences API
 */
export interface Voice {
  id: string
  name: string
  location?: string
}

export interface Preferences {
  language: string
  pronunciation_region: string | null
  voice_gender: 'male' | 'female' | null
  elevenlabs_voice_id: string | null
  default_image_style: string  // Dynamic from backend config
  review_back_style: 'translation' | 'monolingual'  // What to show on review card back
}

export interface VoicesResponse {
  language: string
  default_voice_id: string
  voices: Voice[]
}

export interface UpdatePreferencesRequest {
  pronunciation_region?: string
  voice_gender?: 'male' | 'female'
  default_image_style?: string
  review_back_style?: 'translation' | 'monolingual'
}

/**
 * Query keys for React Query
 */
export const preferencesKeys = {
  all: ['preferences'] as const,
  detail: () => [...preferencesKeys.all, 'detail'] as const,
}

/**
 * Fetch user preferences for a language
 * Defaults to Spanish ('es') as the primary language
 */
export function usePreferences(language: string = 'es') {
  return useQuery({
    queryKey: [...preferencesKeys.detail(), language],
    queryFn: () => api.get<Preferences>(`/api/preferences/${language}`),
  })
}

/**
 * Update user preferences for a language
 * Defaults to Spanish ('es') as the primary language
 */
export function useUpdatePreferences(language: string = 'es') {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: UpdatePreferencesRequest) =>
      api.put<Preferences, UpdatePreferencesRequest>(`/api/preferences/${language}`, data),
    onSuccess: () => {
      // Invalidate to refetch updated preferences
      void queryClient.invalidateQueries({ queryKey: [...preferencesKeys.detail(), language] })
    },
  })
}

/**
 * Fetch available voices for a language
 */
export function useVoices(language: string = 'es') {
  return useQuery({
    queryKey: ['voices', language],
    queryFn: () => api.get<VoicesResponse>(`/api/preferences/${language}/voices`),
  })
}
