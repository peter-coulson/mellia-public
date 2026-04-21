/**
 * QueuePanel - Two-panel layout for queue browser
 *
 * Left panel: word list with skip buttons
 * Right panel: senses for selected word (just meanings + skip)
 * Separated by hand-drawn vertical divider
 */

import { type CSSProperties, type ReactNode } from 'react'
import { SketchyCard } from '@/components/sketchy'
import { QueueWordRow } from './QueueWordRow'
import { QueueSenseRow } from './QueueSenseRow'
import { QueueScrollArea } from './QueueScrollArea'
import type { QueueWord, WordDetail, WordSense } from '@/api/queue'

export interface QueuePanelProps {
  priorityWords?: QueueWord[]
  baselineWords: QueueWord[]
  selectedWord?: string
  wordDetail?: WordDetail
  isLoadingDetail?: boolean
  onWordSelect: (word: string) => void
  onSkipWord: (word: string) => void
  onSkipSense: (senseId: string) => void
  onRemovePriority?: (word: string) => void
}

const sectionHeaderStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '0.9rem',
  fontWeight: 600,
  color: 'var(--color-ink-subtle)',
  padding: '8px 14px 4px',
  textTransform: 'uppercase',
  letterSpacing: '0.05em',
}

const containerStyles: CSSProperties = {
  width: '100%',
  maxWidth: '900px',
}

const panelInnerStyles: CSSProperties = {
  display: 'flex',
  position: 'relative',
  height: '480px',
  margin: '8px',
}

const wordsPanelStyles: CSSProperties = {
  position: 'relative',
  flex: 1,
  minWidth: 0,
  height: '100%',
}

const scrollContentStyles: CSSProperties = {
  padding: '4px',
}

// Center divider matching prototype
const dividerStyles: CSSProperties = {
  position: 'relative',
  width: '20px',
  flexShrink: 0,
}

const dividerSvgStyles: CSSProperties = {
  position: 'absolute',
  top: '8px',
  bottom: '8px',
  left: '50%',
  transform: 'translateX(-50%)',
  width: '4px',
  height: 'calc(100% - 16px)',
}

const sensesPanelStyles: CSSProperties = {
  position: 'relative',
  flex: 1,
  minWidth: 0,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}

const sensesHasContentStyles: CSSProperties = {
  ...sensesPanelStyles,
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'stretch',
  justifyContent: 'flex-start',
  height: '100%',
}

const emptyStateStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-subtle)',
  textAlign: 'center',
}

export function QueuePanel({
  priorityWords = [],
  baselineWords,
  selectedWord,
  wordDetail,
  isLoadingDetail = false,
  onWordSelect,
  onSkipWord,
  onSkipSense,
  onRemovePriority,
}: QueuePanelProps): ReactNode {
  const hasSenses = selectedWord && wordDetail && wordDetail.senses.length > 0
  const allWords = [...priorityWords, ...baselineWords]

  const renderSenses = () => {
    if (!selectedWord) {
      return <span style={emptyStateStyles}>Select a word</span>
    }

    if (isLoadingDetail) {
      return <span style={emptyStateStyles}>Loading...</span>
    }

    if (!wordDetail || wordDetail.senses.length === 0) {
      return <span style={emptyStateStyles}>No senses found</span>
    }

    return (
      <QueueScrollArea style={{ flex: 1, minHeight: 0 }}>
        <div style={scrollContentStyles}>
          {wordDetail.senses.map((sense: WordSense, index: number) => (
            <QueueSenseRow
              key={sense.id}
              translations={sense.translations}
              isLast={index === wordDetail.senses.length - 1}
              onSkip={() => onSkipSense(sense.id)}
            />
          ))}
        </div>
      </QueueScrollArea>
    )
  }

  return (
    <div style={containerStyles}>
      <SketchyCard elevation={2}>
        <div style={panelInnerStyles}>
          {/* Left panel - word list */}
          <div style={wordsPanelStyles}>
            <QueueScrollArea style={{ height: '100%' }}>
              <div style={scrollContentStyles}>
                {/* Priority section */}
                {priorityWords.length > 0 && (
                  <>
                    <div style={sectionHeaderStyles}>Priority</div>
                    {priorityWords.map((word, index) => (
                      <QueueWordRow
                        key={`priority-${word.word}`}
                        word={word.word}
                        senseCount={word.sense_count}
                        isSelected={word.word === selectedWord}
                        isLast={index === priorityWords.length - 1 && baselineWords.length === 0}
                        isPriority
                        onSelect={() => onWordSelect(word.word)}
                        onRemovePriority={
                          onRemovePriority ? () => onRemovePriority(word.word) : undefined
                        }
                      />
                    ))}
                  </>
                )}

                {/* Baseline section */}
                {baselineWords.length > 0 && (
                  <>
                    {priorityWords.length > 0 && <div style={sectionHeaderStyles}>Queue</div>}
                    {baselineWords.map((word, index) => (
                      <QueueWordRow
                        key={word.word}
                        word={word.word}
                        senseCount={word.sense_count}
                        isSelected={word.word === selectedWord}
                        isLast={index === baselineWords.length - 1}
                        onSelect={() => onWordSelect(word.word)}
                        onSkip={() => onSkipWord(word.word)}
                      />
                    ))}
                  </>
                )}

                {/* Empty state */}
                {allWords.length === 0 && (
                  <div style={{ ...emptyStateStyles, padding: '24px' }}>No words in queue</div>
                )}
              </div>
            </QueueScrollArea>
          </div>

          {/* Center divider - hand-drawn vertical line matching prototype */}
          <div style={dividerStyles}>
            <svg viewBox="0 0 4 100" preserveAspectRatio="none" style={dividerSvgStyles}>
              <path
                d="M 2 0 Q 1.8 10, 2.1 20 Q 2.3 30, 1.9 40 Q 1.7 50, 2.2 60 Q 2.4 70, 1.9 80 Q 1.8 90, 2 100"
                fill="none"
                stroke="#d4cdc0"
                strokeWidth="1.2"
                strokeLinecap="round"
              />
            </svg>
          </div>

          {/* Right panel - senses */}
          <div style={hasSenses ? sensesHasContentStyles : sensesPanelStyles}>{renderSenses()}</div>
        </div>
      </SketchyCard>
    </div>
  )
}
