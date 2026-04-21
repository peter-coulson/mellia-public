import { useState, useEffect, useCallback } from 'react'

/**
 * Hook to detect if a media query matches.
 * Uses window.matchMedia for efficient breakpoint detection.
 *
 * @param query - CSS media query string (e.g., '(min-width: 768px)')
 * @returns boolean indicating if the query matches
 */
export function useMediaQuery(query: string): boolean {
  const getMatches = useCallback((): boolean => {
    if (typeof window !== 'undefined') {
      return window.matchMedia(query).matches
    }
    return false
  }, [query])

  const [matches, setMatches] = useState<boolean>(getMatches)

  useEffect(() => {
    const mediaQueryList = window.matchMedia(query)

    const handleChange = (event: MediaQueryListEvent): void => {
      setMatches(event.matches)
    }

    // Set initial value
    setMatches(mediaQueryList.matches)

    // Listen for changes
    mediaQueryList.addEventListener('change', handleChange)

    return () => {
      mediaQueryList.removeEventListener('change', handleChange)
    }
  }, [query])

  return matches
}

/**
 * Predefined breakpoint hook for desktop detection.
 * Returns true when viewport width >= 768px.
 */
export function useIsDesktop(): boolean {
  return useMediaQuery('(min-width: 768px)')
}

/**
 * Predefined breakpoint hook for mobile detection.
 * Returns true when viewport width < 768px.
 */
export function useIsMobile(): boolean {
  return useMediaQuery('(max-width: 767px)')
}
