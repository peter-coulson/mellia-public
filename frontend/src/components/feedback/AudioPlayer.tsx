import { useState, useRef, useCallback, type CSSProperties } from 'react'
import * as Tooltip from '@radix-ui/react-tooltip'
import { Spinner } from './Spinner'
import { SpeakerHigh, SpeakerX } from '@phosphor-icons/react'

export interface AudioPlayerProps {
  src: string
  size: 'sm' | 'md'
  onError?: () => void
  onRegenerate?: () => void
  isRegenerating?: boolean
}

type AudioState = 'idle' | 'loading' | 'playing' | 'error' | 'regenerating'

const iconSizeMap: Record<AudioPlayerProps['size'], number> = {
  sm: 18,
  md: 22,
}

export function AudioPlayer({
  src,
  size,
  onError,
  onRegenerate,
  isRegenerating,
}: AudioPlayerProps) {
  const [state, setState] = useState<AudioState>('idle')
  const audioRef = useRef<HTMLAudioElement | null>(null)

  // Sync external regenerating state
  const effectiveState = isRegenerating ? 'regenerating' : state

  const iconSize = iconSizeMap[size]

  const isErrorState = effectiveState === 'error'
  const isPlaying = state === 'playing'

  const buttonStyles: CSSProperties = {
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 0,
    backgroundColor: 'transparent',
    color: isErrorState
      ? 'var(--color-error)'
      : isPlaying
        ? 'var(--color-accent)'
        : 'var(--color-ink-tertiary)',
    border: 'none',
    cursor: isErrorState && !onRegenerate ? 'not-allowed' : 'pointer',
    transition: 'color 0.15s ease, opacity 0.15s ease',
    opacity: isErrorState ? 0.6 : 1,
  }

  const tooltipContentStyles: CSSProperties = {
    padding: '6px 10px',
    backgroundColor: 'var(--color-ink)',
    color: 'var(--color-surface)',
    borderRadius: 'var(--radius-sm)',
    fontSize: '0.75rem',
    fontFamily: 'var(--font-body)',
    boxShadow: 'var(--shadow-md)',
  }

  const handlePlay = useCallback(() => {
    // If in error state and we have a regenerate callback, trigger it
    if (state === 'error') {
      if (onRegenerate) {
        onRegenerate()
      }
      return
    }

    if (effectiveState === 'regenerating') return

    if (state === 'playing' && audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      setState('idle')
      return
    }

    if (!audioRef.current) {
      audioRef.current = new Audio(src)

      audioRef.current.addEventListener('loadstart', () => {
        setState('loading')
      })

      audioRef.current.addEventListener('canplaythrough', () => {
        if (audioRef.current) {
          setState('playing')
          audioRef.current.play().catch(() => {
            setState('error')
            onError?.()
          })
        }
      })

      audioRef.current.addEventListener('ended', () => {
        setState('idle')
      })

      audioRef.current.addEventListener('error', () => {
        setState('error')
        onError?.()
      })

      audioRef.current.load()
    } else {
      audioRef.current.currentTime = 0
      setState('playing')
      audioRef.current.play().catch(() => {
        setState('error')
        onError?.()
      })
    }
  }, [src, state, effectiveState, onError, onRegenerate])

  const renderIcon = () => {
    switch (state) {
      case 'loading':
        return <Spinner size="sm" />
      case 'error':
        return <SpeakerX size={iconSize} />
      default:
        return <SpeakerHigh size={iconSize} />
    }
  }

  const getAriaLabel = () => {
    switch (state) {
      case 'loading':
        return 'Loading audio'
      case 'playing':
        return 'Playing audio'
      case 'error':
        return 'Audio unavailable'
      default:
        return 'Play audio'
    }
  }

  const button = (
    <button
      type="button"
      style={buttonStyles}
      onClick={handlePlay}
      disabled={state === 'loading'}
      aria-label={getAriaLabel()}
      onMouseEnter={(e) => {
        if (state !== 'error' && state !== 'loading') {
          e.currentTarget.style.opacity = '0.7'
        }
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.opacity = isErrorState ? '0.6' : '1'
      }}
    >
      {renderIcon()}
    </button>
  )

  if (state === 'error') {
    return (
      <Tooltip.Provider delayDuration={200}>
        <Tooltip.Root>
          <Tooltip.Trigger asChild>{button}</Tooltip.Trigger>
          <Tooltip.Portal>
            <Tooltip.Content style={tooltipContentStyles} sideOffset={5}>
              Audio unavailable
              <Tooltip.Arrow style={{ fill: 'var(--color-ink)' }} />
            </Tooltip.Content>
          </Tooltip.Portal>
        </Tooltip.Root>
      </Tooltip.Provider>
    )
  }

  return button
}
