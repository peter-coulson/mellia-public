import { useRef, type CSSProperties, type ReactNode } from 'react'
import { useVirtualizer } from '@tanstack/react-virtual'
import { motion, AnimatePresence } from 'framer-motion'
import { WordRow } from './WordRow'
import { Skeleton } from '@/components/feedback/Skeleton'

export interface WordItem {
  word: string
  sense_count: number
}

export interface WordListProps {
  words: WordItem[]
  mode: 'queue' | 'skipped'
  selectedWord?: string
  onWordSelect: (word: string) => void
  onSkip?: (word: string) => void
  onRestore?: (word: string) => void
  isLoading?: boolean
}

const containerStyles: CSSProperties = {
  height: '100%',
  overflow: 'auto',
}

const virtualItemStyles: CSSProperties = {
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
}

const loadingContainerStyles: CSSProperties = {
  padding: '16px',
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
}

const ROW_HEIGHT = 48

function LoadingSkeleton(): ReactNode {
  return (
    <div style={loadingContainerStyles}>
      {Array.from({ length: 8 }).map((_, i) => (
        <Skeleton key={i} variant="rectangular" width="100%" height="40px" />
      ))}
    </div>
  )
}

export function WordList({
  words,
  mode,
  selectedWord,
  onWordSelect,
  onSkip,
  onRestore,
  isLoading = false,
}: WordListProps): ReactNode {
  const parentRef = useRef<HTMLDivElement>(null)

  const virtualizer = useVirtualizer({
    count: words.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 10,
  })

  const virtualItems = virtualizer.getVirtualItems()

  if (isLoading) {
    return <LoadingSkeleton />
  }

  if (words.length === 0) {
    return null
  }

  return (
    <div ref={parentRef} style={containerStyles} data-testid="word-list">
      <div
        style={{
          height: `${virtualizer.getTotalSize()}px`,
          width: '100%',
          position: 'relative',
        }}
      >
        <AnimatePresence initial={false}>
          {virtualItems.map((virtualRow) => {
            const word = words[virtualRow.index]
            if (!word) return null

            const isSelected = selectedWord === word.word

            return (
              <motion.div
                key={word.word}
                layout
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0, height: 0 }}
                style={{
                  ...virtualItemStyles,
                  transform: `translateY(${virtualRow.start}px)`,
                  height: `${virtualRow.size}px`,
                }}
              >
                <WordRow
                  word={word.word}
                  senseCount={word.sense_count}
                  isSelected={isSelected}
                  onSelect={() => onWordSelect(word.word)}
                  onSkip={mode === 'queue' && onSkip ? () => onSkip(word.word) : undefined}
                  onRestore={mode === 'skipped' && onRestore ? () => onRestore(word.word) : undefined}
                  showSkipButton={mode === 'queue'}
                  showRestoreButton={mode === 'skipped'}
                />
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </div>
  )
}
