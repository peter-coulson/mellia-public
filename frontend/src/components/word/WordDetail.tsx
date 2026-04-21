import { type CSSProperties, type ReactNode } from 'react'
import { useWordDetail } from '@/api/queue'
import { useSkippedWordDetail } from '@/api/skipped'
import { SenseRow } from './SenseRow'
import { AudioPlayer } from '@/components/feedback/AudioPlayer'
import { Button } from '@/components/base/Button'
import { Skeleton } from '@/components/feedback/Skeleton'
import { ErrorState } from '@/components/feedback/ErrorState'

export interface WordDetailProps {
  language: string
  word: string
  mode: 'queue' | 'skipped'
  onClose?: () => void
  onSenseAction: (senseId: string, action: 'add' | 'skip' | 'restore') => void
  onWordAction: (action: 'skip_all' | 'restore_all') => void
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  height: '100%',
  backgroundColor: 'var(--color-surface)',
}

const headerStyles: CSSProperties = {
  padding: '24px',
  borderBottom: 'var(--border-subtle)',
}

const wordRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '16px',
  marginBottom: '8px',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.75rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const ipaStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
}

const sensesContainerStyles: CSSProperties = {
  flex: 1,
  overflow: 'auto',
}

const footerStyles: CSSProperties = {
  padding: '16px 24px',
  borderTop: 'var(--border-subtle)',
  backgroundColor: 'var(--color-paper)',
}

const loadingContainerStyles: CSSProperties = {
  padding: '24px',
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
}

const emptyStateStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '48px 24px',
  textAlign: 'center',
}

const emptyTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.125rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  marginBottom: '8px',
}

const emptyDescStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  color: 'var(--color-ink-tertiary)',
  maxWidth: '260px',
}

function LoadingSkeleton(): ReactNode {
  return (
    <div style={loadingContainerStyles}>
      <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
        <Skeleton variant="rectangular" width="200px" height="36px" />
        <Skeleton variant="circular" width="36px" height="36px" />
      </div>
      <Skeleton variant="text" width="120px" height="20px" />
      <div style={{ borderTop: 'var(--border-subtle)', paddingTop: '16px', marginTop: '8px' }}>
        <Skeleton variant="rectangular" width="100%" height="120px" />
        <div style={{ marginTop: '16px' }}>
          <Skeleton variant="rectangular" width="100%" height="120px" />
        </div>
      </div>
    </div>
  )
}

export function WordDetail({
  language,
  word,
  mode,
  onClose: _onClose,
  onSenseAction,
  onWordAction,
}: WordDetailProps): ReactNode {
  // onClose is available for future use (mobile slide-over)
  void _onClose
  // Use appropriate hook based on mode
  const queueDetail = useWordDetail(language, mode === 'queue' ? word : '')
  const skippedDetail = useSkippedWordDetail(language, mode === 'skipped' ? word : '')

  const { data, isLoading, error, refetch } = mode === 'queue' ? queueDetail : skippedDetail

  if (isLoading) {
    return (
      <div style={containerStyles}>
        <LoadingSkeleton />
      </div>
    )
  }

  if (error) {
    return (
      <div style={containerStyles}>
        <ErrorState
          message="Failed to load word details. Please try again."
          onRetry={() => void refetch()}
        />
      </div>
    )
  }

  if (!data) {
    return (
      <div style={containerStyles}>
        <div style={emptyStateStyles}>
          <h3 style={emptyTitleStyles}>Select a word</h3>
          <p style={emptyDescStyles}>
            Choose a word from the list to see its definitions and create cards.
          </p>
        </div>
      </div>
    )
  }

  const availableSenses = data.senses.filter((s) => s.status === 'available')
  const hasAvailableSenses = availableSenses.length > 0
  const allSkipped = data.senses.every((s) => s.status === 'skipped')

  return (
    <div style={containerStyles} data-testid="word-detail">
      <header style={headerStyles}>
        <div style={wordRowStyles}>
          <h2 style={wordStyles}>{data.word}</h2>
          {data.audio_url && <AudioPlayer src={data.audio_url} size="md" />}
        </div>
        {data.ipa && <p style={ipaStyles}>{data.ipa}</p>}
      </header>

      <div style={sensesContainerStyles}>
        {data.senses.map((sense, index) => (
          <SenseRow
            key={sense.id}
            senseNumber={index + 1}
            meaning={sense.meaning}
            example={sense.example}
            status={sense.status}
            onAdd={sense.status === 'available' ? () => onSenseAction(sense.id, 'add') : undefined}
            onSkip={
              sense.status === 'available' && mode === 'queue'
                ? () => onSenseAction(sense.id, 'skip')
                : undefined
            }
            onRestore={
              sense.status === 'skipped' ? () => onSenseAction(sense.id, 'restore') : undefined
            }
          />
        ))}
      </div>

      <footer style={footerStyles}>
        {mode === 'queue' && hasAvailableSenses && (
          <Button variant="ghost" size="md" onClick={() => onWordAction('skip_all')}>
            Skip Entire Word
          </Button>
        )}
        {mode === 'skipped' && allSkipped && (
          <Button variant="secondary" size="md" onClick={() => onWordAction('restore_all')}>
            Restore All Senses
          </Button>
        )}
      </footer>
    </div>
  )
}
