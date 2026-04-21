import { useState, useRef, useCallback, type CSSProperties } from 'react'
import { motion } from 'framer-motion'
import { Spinner } from '@/components/feedback/Spinner'
import { SpeakerX, Play, Pause } from '@phosphor-icons/react'

export interface Voice {
  id: string
  name: string
  gender: string
}

export interface VoiceSelectorProps {
  value: string
  voices: Voice[]
  onChange: (voiceId: string) => void
}

type PreviewState = 'idle' | 'loading' | 'playing' | 'error'

const listStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  margin: 0,
  padding: 0,
  listStyle: 'none',
}

const itemStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
}

const labelStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  flex: 1,
  cursor: 'pointer',
  padding: '8px 0',
}

const radioStyles: CSSProperties = {
  width: '18px',
  height: '18px',
  accentColor: 'var(--color-accent)',
  cursor: 'pointer',
  margin: 0,
}

const textContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '2px',
}

const nameStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 500,
  color: 'var(--color-ink)',
  margin: 0,
}

const genderStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  textTransform: 'capitalize',
}

const previewButtonStyles: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '32px',
  height: '32px',
  padding: 0,
  backgroundColor: 'var(--color-accent)',
  color: 'var(--color-surface)',
  border: 'none',
  borderRadius: '50%',
  cursor: 'pointer',
  flexShrink: 0,
}

const previewButtonErrorStyles: CSSProperties = {
  ...previewButtonStyles,
  backgroundColor: 'var(--color-error)',
  cursor: 'not-allowed',
  opacity: 0.8,
}

interface PreviewButtonProps {
  voiceId: string
}

const API_URL = import.meta.env.VITE_API_URL as string

function PreviewButton({ voiceId }: PreviewButtonProps) {
  const [state, setState] = useState<PreviewState>('idle')
  const audioRef = useRef<HTMLAudioElement | null>(null)

  const handlePreview = useCallback(() => {
    if (state === 'error') return

    if (state === 'playing' && audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      setState('idle')
      return
    }

    const src = `${API_URL}/api/preferences/voice-preview/${voiceId}`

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
          })
        }
      })

      audioRef.current.addEventListener('ended', () => {
        setState('idle')
      })

      audioRef.current.addEventListener('error', () => {
        setState('error')
      })

      audioRef.current.load()
    } else {
      audioRef.current.currentTime = 0
      setState('playing')
      audioRef.current.play().catch(() => {
        setState('error')
      })
    }
  }, [voiceId, state])

  const renderIcon = () => {
    switch (state) {
      case 'loading':
        return <Spinner size="sm" />
      case 'playing':
        return <Pause size={14} weight="fill" />
      case 'error':
        return <SpeakerX size={14} />
      default:
        return <Play size={14} weight="fill" />
    }
  }

  const getAriaLabel = () => {
    switch (state) {
      case 'loading':
        return 'Loading preview'
      case 'playing':
        return 'Pause preview'
      case 'error':
        return 'Preview unavailable'
      default:
        return 'Play preview'
    }
  }

  return (
    <motion.button
      type="button"
      style={state === 'error' ? previewButtonErrorStyles : previewButtonStyles}
      onClick={handlePreview}
      disabled={state === 'loading'}
      aria-label={getAriaLabel()}
      whileHover={state !== 'error' && state !== 'loading' ? { scale: 1.05 } : undefined}
      whileTap={state !== 'error' && state !== 'loading' ? { scale: 0.95 } : undefined}
    >
      {renderIcon()}
    </motion.button>
  )
}

export function VoiceSelector({ value, voices, onChange }: VoiceSelectorProps) {
  return (
    <ul style={listStyles} role="radiogroup" aria-label="Voice selection">
      {voices.map((voice) => (
        <li key={voice.id} style={itemStyles}>
          <label style={labelStyles}>
            <input
              type="radio"
              name="voice"
              value={voice.id}
              checked={value === voice.id}
              onChange={() => onChange(voice.id)}
              style={radioStyles}
            />
            <div style={textContainerStyles}>
              <span style={nameStyles}>{voice.name}</span>
              <span style={genderStyles}>{voice.gender}</span>
            </div>
          </label>
          <PreviewButton voiceId={voice.id} />
        </li>
      ))}
    </ul>
  )
}
