/**
 * SketchyAudioButton - Hand-drawn style audio play button
 *
 * Fits the notebook aesthetic with a subtle sketchy circle border.
 * Can be functional (with src) or decorative (without).
 */

import { useState, useRef, useCallback, useEffect, type CSSProperties } from 'react'
import { motion } from 'framer-motion'
import { SpeakerHigh, SpeakerX } from '@phosphor-icons/react'

export interface SketchyAudioButtonProps {
  /** Audio source URL. If omitted, button is decorative only. */
  src?: string
  /** Size variant */
  size?: 'sm' | 'md'
  /** Accessible label */
  label?: string
  /** Preload audio on mount for instant playback */
  preload?: boolean
  /** Called when audio fails to load */
  onError?: () => void
}

type AudioState = 'idle' | 'loading' | 'playing' | 'error'

const sizeConfig = {
  sm: { button: 32, icon: 24 },
  md: { button: 40, icon: 28 },
}

export function SketchyAudioButton({
  src,
  size = 'sm',
  label = 'Play audio',
  preload = false,
  onError,
}: SketchyAudioButtonProps) {
  const [state, setState] = useState<AudioState>('idle')
  const [isHovered, setIsHovered] = useState(false)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  // Preload audio on mount if requested
  useEffect(() => {
    if (!preload || !src) return

    // Skip if already loaded
    if (audioRef.current) return

    let isCancelled = false
    const audio = new Audio(src)
    audio.preload = 'auto'

    const handleEnded = () => {
      if (!isCancelled) setState('idle')
    }
    const handleError = () => {
      if (!isCancelled) {
        setState('error')
        onError?.()
      }
    }

    audio.addEventListener('ended', handleEnded)
    audio.addEventListener('error', handleError)

    audioRef.current = audio
    audio.load()

    return () => {
      isCancelled = true
      audio.removeEventListener('ended', handleEnded)
      audio.removeEventListener('error', handleError)
      audio.pause()
    }
  }, [preload, src, onError])

  const config = sizeConfig[size]
  const isPlaying = state === 'playing'
  const isError = state === 'error'
  const isLoading = state === 'loading'

  const buttonStyles: CSSProperties = {
    position: 'relative',
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    width: config.button,
    height: config.button,
    padding: 0,
    border: 'none',
    borderRadius: '50%',
    background: 'transparent',
    cursor: isError ? 'not-allowed' : 'pointer',
    color: isError
      ? 'var(--color-error)'
      : isPlaying
        ? 'var(--color-accent)'
        : isHovered
          ? 'var(--color-ink)'
          : 'var(--color-ink-tertiary)',
    transition: 'color 0.15s ease',
  }

  const handleClick = useCallback(() => {
    // Decorative mode - no audio
    if (!src) return

    // Error state - can't retry
    if (state === 'error') return

    // Already loading
    if (state === 'loading') return

    // Playing - stop it
    if (state === 'playing' && audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      setState('idle')
      return
    }

    // Audio already preloaded - play immediately
    if (audioRef.current) {
      audioRef.current.currentTime = 0
      setState('playing')
      audioRef.current.play().catch(() => {
        setState('error')
        onError?.()
      })
      return
    }

    // Lazy load audio on first click (non-preload mode)
    const audio = new Audio(src)
    audioRef.current = audio

    audio.addEventListener('loadstart', () => setState('loading'))
    audio.addEventListener('canplaythrough', () => {
      setState('playing')
      audio.play().catch(() => {
        setState('error')
        onError?.()
      })
    })
    audio.addEventListener('ended', () => setState('idle'))
    audio.addEventListener('error', () => {
      setState('error')
      onError?.()
    })

    audio.load()
  }, [src, state, onError])

  const getAriaLabel = () => {
    if (isLoading) return 'Loading audio'
    if (isPlaying) return 'Playing audio'
    if (isError) return 'Audio unavailable'
    return label
  }

  return (
    <motion.button
      type="button"
      style={buttonStyles}
      onClick={handleClick}
      disabled={isLoading}
      aria-label={getAriaLabel()}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      whileHover={!isError ? { scale: 1.1 } : undefined}
      whileTap={!isError ? { scale: 0.95 } : undefined}
    >
      {isLoading ? (
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
          style={{
            width: config.icon,
            height: config.icon,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <SpeakerHigh size={config.icon} />
        </motion.div>
      ) : isError ? (
        <SpeakerX size={config.icon} />
      ) : (
        <SpeakerHigh size={config.icon} />
      )}
    </motion.button>
  )
}
