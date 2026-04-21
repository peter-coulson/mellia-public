import { useQuery } from '@tanstack/react-query'
import { api } from './client'

/**
 * Types for app configuration
 */
export interface Region {
  code: string
  name: string
  description: string
}

export interface Voice {
  id: string
  display_name: string
  region: string
  gender: string
}

export interface Language {
  code: string
  name: string
  native_name: string
  default_region: string
  default_voice_id: string
  regions: Region[]
  voices: Voice[]
}

export interface ImageStyle {
  code: string
  name: string
  description: string
}

export interface AppConfig {
  languages: Language[]
  image_styles: ImageStyle[]
  defaults: {
    image_style: string
  }
  media_base_url: string
}

/**
 * Query keys for React Query
 */
export const configKeys = {
  all: ['config'] as const,
}

/**
 * Fetch app configuration
 *
 * This is the single source of truth for frontend configuration.
 * Cached for 1 hour since config rarely changes.
 */
export function useAppConfig() {
  return useQuery({
    queryKey: configKeys.all,
    queryFn: () => api.get<AppConfig>('/api/config', { skipAuth: true }),
    staleTime: 60 * 60 * 1000, // 1 hour
    gcTime: 60 * 60 * 1000, // 1 hour (formerly cacheTime)
  })
}

/**
 * Helper to get language options for select dropdowns
 */
export function getLanguageOptions(config: AppConfig | undefined) {
  if (!config) return []
  return config.languages.map((lang) => ({
    value: lang.code,
    label: lang.name,
  }))
}

/**
 * Helper to get language name by code
 */
export function getLanguageName(config: AppConfig | undefined, code: string): string {
  if (!config) return code
  const language = config.languages.find((l) => l.code === code)
  return language?.name ?? code
}

/**
 * Helper to get regions for a specific language
 */
export function getRegionsForLanguage(config: AppConfig | undefined, languageCode: string) {
  if (!config) return []
  const language = config.languages.find((l) => l.code === languageCode)
  return language?.regions ?? []
}

/**
 * Helper to get voices for a specific language
 */
export function getVoicesForLanguage(config: AppConfig | undefined, languageCode: string) {
  if (!config) return []
  const language = config.languages.find((l) => l.code === languageCode)
  return language?.voices ?? []
}

/**
 * Helper to get default region for a language
 */
export function getDefaultRegion(config: AppConfig | undefined, languageCode: string) {
  if (!config) return undefined
  const language = config.languages.find((l) => l.code === languageCode)
  return language?.default_region
}

/**
 * Helper to get default voice ID for a language
 */
export function getDefaultVoiceId(config: AppConfig | undefined, languageCode: string) {
  if (!config) return undefined
  const language = config.languages.find((l) => l.code === languageCode)
  return language?.default_voice_id
}

/**
 * Normalize word for audio URL (lowercase, trimmed)
 */
function normalizeWord(word: string): string {
  return word.toLowerCase().trim()
}

/**
 * Hash a sentence for audio URL using a simple hash
 * Returns first 12 chars of hex hash
 */
async function hashSentence(sentence: string): Promise<string> {
  const normalized = sentence.trim()
  const encoder = new TextEncoder()
  const data = encoder.encode(normalized)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  const hashHex = hashArray.map((b) => b.toString(16).padStart(2, '0')).join('')
  return hashHex.slice(0, 12)
}

/**
 * Get audio URL for a word
 */
export function getWordAudioUrl(
  config: AppConfig | undefined,
  languageCode: string,
  voiceId: string,
  word: string
): string | null {
  if (!config?.media_base_url || !voiceId || !word) return null
  const base = config.media_base_url.replace(/\/$/, '')
  const normalizedWord = normalizeWord(word)
  return `${base}/audio/${languageCode}/${voiceId}/words/${normalizedWord}.mp3`
}

/**
 * Get audio URL for a sentence (async due to hashing)
 */
export async function getSentenceAudioUrl(
  config: AppConfig | undefined,
  languageCode: string,
  voiceId: string,
  sentence: string
): Promise<string | null> {
  if (!config?.media_base_url || !voiceId || !sentence) return null
  const base = config.media_base_url.replace(/\/$/, '')
  const hash = await hashSentence(sentence)
  return `${base}/audio/${languageCode}/${voiceId}/sentences/${hash}.mp3`
}
