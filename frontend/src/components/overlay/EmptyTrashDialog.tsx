import type { CSSProperties, ReactNode } from 'react'
import { Modal } from './Modal'
import { Button } from '@/components/base'

export interface EmptyTrashDialogProps {
  isOpen: boolean
  onClose: () => void
  onConfirm: () => void
  deckCount: number
  cardCount: number
}

const contentStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
}

const warningIconContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '48px',
  height: '48px',
  borderRadius: '50%',
  backgroundColor: 'rgba(197, 88, 62, 0.1)',
  margin: '0 auto',
}

const warningIconStyles: CSSProperties = {
  color: 'var(--color-error)',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.25rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'center',
}

const descriptionStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.9375rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  textAlign: 'center',
  lineHeight: 1.5,
}

const itemListStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  padding: '12px 16px',
  backgroundColor: 'var(--color-background)',
  borderRadius: 'var(--radius-md)',
}

const itemRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  fontFamily: 'var(--font-body)',
  fontSize: '0.9375rem',
}

const itemLabelStyles: CSSProperties = {
  color: 'var(--color-ink-tertiary)',
}

const itemCountStyles: CSSProperties = {
  color: 'var(--color-ink)',
  fontWeight: 600,
}

const warningTextStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  color: 'var(--color-error)',
  margin: 0,
  textAlign: 'center',
  fontWeight: 500,
}

const footerStyles: CSSProperties = {
  display: 'flex',
  gap: '12px',
  justifyContent: 'flex-end',
}

function WarningIcon() {
  return (
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      style={warningIconStyles}
    >
      <path
        d="M12 9V13M12 17H12.01M10.29 3.86L1.82 18C1.64 18.3 1.55 18.64 1.55 19C1.55 19.36 1.64 19.7 1.82 20C2 20.3 2.26 20.56 2.56 20.74C2.86 20.92 3.21 21.01 3.56 21H20.44C20.79 21.01 21.14 20.92 21.44 20.74C21.74 20.56 22 20.3 22.18 20C22.36 19.7 22.45 19.36 22.45 19C22.45 18.64 22.36 18.3 22.18 18L13.71 3.86C13.53 3.56 13.27 3.32 12.97 3.15C12.67 2.98 12.33 2.89 12 2.89C11.67 2.89 11.33 2.98 11.03 3.15C10.73 3.32 10.47 3.56 10.29 3.86Z"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function EmptyTrashDialog({
  isOpen,
  onClose,
  onConfirm,
  deckCount,
  cardCount,
}: EmptyTrashDialogProps): ReactNode {
  const totalItems = deckCount + cardCount

  if (totalItems === 0) {
    return null
  }

  const footer = (
    <div style={footerStyles}>
      <Button variant="ghost" size="md" onClick={onClose}>
        Cancel
      </Button>
      <Button variant="danger" size="md" onClick={onConfirm}>
        Empty Trash
      </Button>
    </div>
  )

  return (
    <Modal isOpen={isOpen} onClose={onClose} footer={footer}>
      <div style={contentStyles}>
        <div style={warningIconContainerStyles}>
          <WarningIcon />
        </div>
        <h2 style={titleStyles}>Empty Trash?</h2>
        <p style={descriptionStyles}>You are about to permanently delete all items in the trash.</p>
        <div style={itemListStyles}>
          {deckCount > 0 && (
            <div style={itemRowStyles}>
              <span style={itemLabelStyles}>Decks</span>
              <span style={itemCountStyles} data-testid="deck-count">
                {deckCount}
              </span>
            </div>
          )}
          {cardCount > 0 && (
            <div style={itemRowStyles}>
              <span style={itemLabelStyles}>Cards</span>
              <span style={itemCountStyles} data-testid="card-count">
                {cardCount}
              </span>
            </div>
          )}
        </div>
        <p style={warningTextStyles}>This action cannot be undone.</p>
      </div>
    </Modal>
  )
}
