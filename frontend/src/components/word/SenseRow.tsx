import { type CSSProperties, type ReactNode } from 'react'
import { motion } from 'framer-motion'
import { Button } from '@/components/base/Button'

export interface SenseRowProps {
  senseNumber: number
  meaning: string
  example?: string
  status: 'available' | 'skipped' | 'has_card'
  onAdd?: () => void
  onSkip?: () => void
  onRestore?: () => void
}

const containerStyles: CSSProperties = {
  padding: '16px',
  borderBottom: 'var(--border-subtle)',
}

const headerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'flex-start',
  gap: '12px',
  marginBottom: '8px',
}

const numberStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '14px',
  fontWeight: 600,
  color: 'var(--color-accent)',
  minWidth: '24px',
  height: '24px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  backgroundColor: 'var(--color-accent-light)',
  borderRadius: 'var(--radius-sm)',
  flexShrink: 0,
}

const meaningStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  flex: 1,
}

const exampleStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  fontStyle: 'italic',
  color: 'var(--color-ink-subtle)',
  margin: '8px 0 0 36px',
  paddingLeft: '12px',
  borderLeft: '2px solid var(--color-ink-subtle)',
  lineHeight: 1.5,
}

const actionsStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  marginTop: '12px',
  marginLeft: '36px',
}

const statusLabelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
  fontWeight: 500,
  color: 'var(--color-ink-subtle)',
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
}

const skippedOverlayStyles: CSSProperties = {
  opacity: 0.6,
}

function CheckIcon(): ReactNode {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5 13l4 4L19 7"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function ArrowRightIcon(): ReactNode {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5 12h14M12 5l7 7-7 7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function SenseRow({
  senseNumber,
  meaning,
  example,
  status,
  onAdd,
  onSkip,
  onRestore,
}: SenseRowProps): ReactNode {
  const isSkipped = status === 'skipped'

  return (
    <motion.div
      style={{
        ...containerStyles,
        ...(isSkipped ? skippedOverlayStyles : {}),
      }}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: isSkipped ? 0.6 : 1, y: 0 }}
      transition={{ duration: 0.2 }}
      data-testid={`sense-row-${senseNumber}`}
    >
      <div style={headerStyles}>
        <span style={numberStyles}>{senseNumber}</span>
        <p style={meaningStyles}>{meaning}</p>
      </div>

      {example && <p style={exampleStyles}>{example}</p>}

      <div style={actionsStyles}>
        {status === 'available' && (
          <>
            {onAdd && (
              <Button variant="primary" size="sm" onClick={onAdd}>
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  Add Card
                  <ArrowRightIcon />
                </span>
              </Button>
            )}
            {onSkip && (
              <Button variant="ghost" size="sm" onClick={onSkip}>
                Skip
              </Button>
            )}
          </>
        )}

        {status === 'skipped' && onRestore && (
          <Button variant="secondary" size="sm" onClick={onRestore}>
            Restore
          </Button>
        )}

        {status === 'has_card' && (
          <span style={statusLabelStyles}>
            <CheckIcon />
            Card exists
          </span>
        )}
      </div>
    </motion.div>
  )
}
