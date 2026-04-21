import { supabase } from '@/lib/supabase'
import { ApiError } from './client'

const API_URL = import.meta.env.VITE_API_URL as string

// Auto-detect dev mode based on API URL
const isLocalhost = API_URL.includes('localhost') || API_URL.includes('127.0.0.1')
const userRequestedDevMode = import.meta.env.VITE_DEV_MODE === 'true'
const DEV_MODE = userRequestedDevMode && isLocalhost

/**
 * Export a deck to Anki APKG format and trigger download.
 *
 * @param deckId - The deck ID to export
 * @returns Promise that resolves when download starts
 */
export async function exportDeckToAnki(deckId: string): Promise<void> {
  // Build request headers
  const headers: Record<string, string> = {}

  // Inject auth header if not in dev mode
  if (!DEV_MODE) {
    const {
      data: { session },
    } = await supabase.auth.getSession()

    if (session?.access_token) {
      headers['Authorization'] = `Bearer ${session.access_token}`
    }
  }

  // Fetch the file as a blob
  const url = `${API_URL}/api/decks/${deckId}/export/anki`
  const response = await fetch(url, { headers })

  if (!response.ok) {
    let errorMessage = response.statusText

    try {
      const errorBody = (await response.json()) as { detail?: string; message?: string }
      errorMessage = errorBody.detail ?? errorBody.message ?? response.statusText
    } catch {
      // Use default status text if JSON parsing fails
    }

    throw new ApiError(response.status, response.statusText, errorMessage)
  }

  // Get filename from Content-Disposition header or use default
  const contentDisposition = response.headers.get('Content-Disposition')
  let filename = 'export.apkg'
  if (contentDisposition) {
    const match = contentDisposition.match(/filename="?([^";\n]+)"?/)
    if (match?.[1]) {
      filename = match[1]
    }
  }

  // Create blob and trigger download
  const blob = await response.blob()
  const blobUrl = URL.createObjectURL(blob)

  const link = document.createElement('a')
  link.href = blobUrl
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)

  // Clean up blob URL
  URL.revokeObjectURL(blobUrl)
}
