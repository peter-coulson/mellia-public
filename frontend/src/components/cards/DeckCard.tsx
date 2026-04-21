import type { CSSProperties } from 'react'
import { useMemo } from 'react'
import 'wired-elements'
import { SketchyCard } from '@/components/sketchy'
import { IconButton } from '@/components/base/IconButton'
import { Check } from '@phosphor-icons/react'

export interface GenerationStatus {
  generating: number
  failed: number
}

export interface DeckCardProps {
  id: string
  name: string
  dueCount: number
  totalCards: number
  generationStatus?: GenerationStatus
  onReview: () => void
  onRetryFailed?: () => void
  isRetrying?: boolean
  onExport?: () => void
  isExporting?: boolean
}

// Generate a deterministic "random" rotation based on deck id
// Keep range small (±0.3°) since wired-elements borders amplify perceived tilt
function getRotation(id: string | number | undefined): number {
  if (!id) return 0
  const idStr = String(id)
  const hash = idStr.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0)
  return ((hash % 6) - 3) / 10 // Returns -0.3 to 0.2 degrees
}

// Fixed width for consistent card sizing (full-width on mobile via max-width)
export const DECK_CARD_WIDTH = 480

const containerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
}

const cardInnerStyles: CSSProperties = {
  padding: '16px 20px',
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
  cursor: 'pointer',
  position: 'relative',
}

const headerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'flex-start',
  justifyContent: 'space-between',
  gap: '12px',
}

const nameStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.35rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  flex: 1,
}

const statsStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
}

const dueCountStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 600,
  color: 'var(--color-accent)',
}

const checkmarkStyles: CSSProperties = {
  color: 'var(--color-success)',
}

const caughtUpStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 500,
  color: 'var(--color-success)',
}

const badgeContainerStyles: CSSProperties = {
  display: 'flex',
  gap: '8px',
  flexWrap: 'wrap',
}

const badgeStyles: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  gap: '4px',
  padding: '4px 10px',
  borderRadius: 'var(--radius-sm)',
  fontSize: '0.8rem',
  fontWeight: 500,
  fontFamily: 'var(--font-handwritten)',
}

const generatingBadgeStyles: CSSProperties = {
  ...badgeStyles,
  backgroundColor: 'var(--color-warning-bg, #FEF3C7)',
  color: 'var(--color-warning, #D97706)',
}

// Teacher red pen color - more vivid than error color
const teacherRed = '#C41E3A'

// Failed count in stats line
const failedCountStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 600,
  color: teacherRed,
}

// Regenerate button styles - positioned absolute bottom right
const regenerateButtonStyles: CSSProperties = {
  position: 'absolute',
  bottom: '12px',
  right: '16px',
}

const regenerateButtonInnerStyles: CSSProperties = {
  padding: '8px 14px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1rem',
  fontWeight: 600,
  color: teacherRed,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '6px',
}

export function DeckCard({
  id,
  name,
  dueCount,
  totalCards,
  generationStatus,
  onReview,
  onRetryFailed,
  isRetrying,
  onExport,
  isExporting,
}: DeckCardProps) {
  const isCaughtUp = dueCount === 0
  const hasGenerating = generationStatus && generationStatus.generating > 0
  const hasFailed = generationStatus && generationStatus.failed > 0
  const rotation = useMemo(() => getRotation(id), [id])

  const handleCardClick = () => {
    onReview()
  }

  const handleRetryClick = (e: React.MouseEvent) => {
    e.stopPropagation()
    onRetryFailed?.()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      onReview()
    }
  }

  return (
    <div
      style={{
        ...containerStyles,
        transform: `rotate(${rotation}deg)`,
      }}
    >
      <wired-card elevation="2">
        <div
          style={cardInnerStyles}
          onClick={handleCardClick}
          onKeyDown={handleKeyDown}
          role="button"
          tabIndex={0}
          data-testid={`deck-card-${id}`}
          aria-label={`${name} deck. ${isCaughtUp ? 'All caught up' : `${dueCount} cards due`}. ${totalCards} total cards. Click to review.`}
        >
          <header style={headerStyles}>
            <h2 style={nameStyles}>{name}</h2>
            {onExport && (
              <div onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.stopPropagation()}>
                <IconButton
                  icon="download"
                  size="sm"
                  label={isExporting ? 'Exporting...' : 'Export to Anki'}
                  disabled={isExporting}
                  onClick={() => onExport()}
                />
              </div>
            )}
          </header>

          <p style={statsStyles}>
            {isCaughtUp ? (
              <>
                <Check size={16} weight="bold" style={checkmarkStyles} />
                <span style={caughtUpStyles}>caught up</span>
              </>
            ) : (
              <span style={dueCountStyles}>{dueCount} due</span>
            )}
            <span style={{ color: 'var(--color-ink-subtle)' }}>&bull;</span>
            <span>{totalCards} cards</span>
            {hasFailed && (
              <>
                <span style={{ color: 'var(--color-ink-subtle)' }}>&bull;</span>
                <span style={failedCountStyles}>{generationStatus.failed} failed</span>
              </>
            )}
          </p>

          {hasGenerating && (
            <div style={badgeContainerStyles}>
              <span style={generatingBadgeStyles}>{generationStatus.generating} generating</span>
            </div>
          )}

          {/* Regenerate failed button */}
          {hasFailed && onRetryFailed && (
            <div style={regenerateButtonStyles}>
              <button
                type="button"
                onClick={handleRetryClick}
                disabled={isRetrying}
                aria-label={`Regenerate ${generationStatus.failed} failed cards`}
                style={{
                  background: 'none',
                  border: 'none',
                  padding: 0,
                  cursor: isRetrying ? 'not-allowed' : 'pointer',
                  opacity: isRetrying ? 0.6 : 1,
                }}
              >
                <SketchyCard elevation={1}>
                  <div style={regenerateButtonInnerStyles}>
                    {isRetrying ? 'regenerating...' : 'regenerate failed'}
                  </div>
                </SketchyCard>
              </button>
            </div>
          )}
        </div>
      </wired-card>
    </div>
  )
}
