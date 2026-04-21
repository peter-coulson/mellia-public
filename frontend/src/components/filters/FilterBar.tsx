import { type CSSProperties, type ReactNode } from 'react'
import { SketchyDropdown, SketchyInput, type SketchyDropdownOption } from '@/components/sketchy'
import { useDecks, type Deck } from '@/api/decks'
import { useAppConfig, getLanguageName } from '@/api/config'
import type { CardStatus, SortOption } from '@/api/cards'

export interface FilterBarProps {
  deckId?: string
  status?: CardStatus
  sort: SortOption
  onDeckChange: (id?: string) => void
  onStatusChange: (status?: CardStatus) => void
  onSortChange: (sort: SortOption) => void
  searchQuery?: string
  onSearchChange?: (query: string) => void
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexWrap: 'wrap',
  alignItems: 'center',
  gap: '12px',
  padding: '12px 16px',
}

const statusOptions: SketchyDropdownOption[] = [
  { value: 'all', label: 'All Status' },
  { value: 'pending', label: 'New' },
  { value: 'learning', label: 'Learning' },
  { value: 'active', label: 'Active' },
  { value: 'mature', label: 'Mature' },
  { value: 'failed', label: 'Failed' },
]

const sortOptions: SketchyDropdownOption[] = [
  { value: 'created_desc', label: 'Newest First' },
  { value: 'created_asc', label: 'Oldest First' },
  { value: 'alpha_asc', label: 'A to Z' },
  { value: 'alpha_desc', label: 'Z to A' },
  { value: 'next_review', label: 'Due Soonest' },
  { value: 'interval_asc', label: 'Shortest Interval' },
  { value: 'interval_desc', label: 'Longest Interval' },
]

export function FilterBar({
  deckId,
  status,
  sort,
  onDeckChange,
  onStatusChange,
  onSortChange,
  searchQuery,
  onSearchChange,
}: FilterBarProps): ReactNode {
  const { data: decks } = useDecks()
  const { data: appConfig } = useAppConfig()

  const deckOptions: SketchyDropdownOption[] = [
    { value: 'all', label: 'All Decks' },
    ...(decks?.map((deck: Deck) => ({
      value: deck.id,
      label: getLanguageName(appConfig, deck.language),
    })) ?? []),
  ]

  const handleDeckChange = (value: string) => {
    onDeckChange(value === 'all' ? undefined : value)
  }

  const handleStatusChange = (value: string) => {
    onStatusChange(value === 'all' ? undefined : (value as CardStatus))
  }

  const handleSortChange = (value: string) => {
    onSortChange(value as SortOption)
  }

  return (
    <div style={containerStyles} role="group" aria-label="Card filters">
      <SketchyDropdown value={deckId ?? 'all'} options={deckOptions} onChange={handleDeckChange} />
      <SketchyDropdown
        value={status ?? 'all'}
        options={statusOptions}
        onChange={handleStatusChange}
      />
      <SketchyDropdown value={sort} options={sortOptions} onChange={handleSortChange} />
      {onSearchChange && (
        <div style={{ flex: '1 1 200px', minWidth: '150px' }}>
          <SketchyInput
            value={searchQuery ?? ''}
            onChange={onSearchChange}
            placeholder="Search cards..."
          />
        </div>
      )}
    </div>
  )
}
