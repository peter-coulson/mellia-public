import type { CSSProperties } from 'react'
import { EmptyState } from './EmptyState'
import { DECK_CARD_WIDTH } from '@/components/cards'

function LanguagesIcon() {
  return (
    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M2 12H22"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M12 2C14.5013 4.73835 15.9228 8.29203 16 12C15.9228 15.708 14.5013 19.2616 12 22C9.49872 19.2616 8.07725 15.708 8 12C8.07725 8.29203 9.49872 4.73835 12 2Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export interface NoLanguagesEmptyStateProps {
  /** Description text - varies by context */
  description: string
}

const containerStyles: CSSProperties = {
  width: '100%',
  maxWidth: DECK_CARD_WIDTH,
}

export function NoLanguagesEmptyState({ description }: NoLanguagesEmptyStateProps) {
  return (
    <div style={containerStyles}>
      <EmptyState
        icon={<LanguagesIcon />}
        title="No languages yet"
        description={description}
        fullWidth
      />
    </div>
  )
}
