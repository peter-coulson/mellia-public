/**
 * QueueScrollArea - Scrollable area with custom bookmark-ribbon scrollbar
 *
 * Matches the UI prototype's hand-drawn scrollbar aesthetic.
 * Features:
 * - Hand-drawn wavy track line
 * - Bookmark ribbon thumb (draggable)
 * - Hidden native scrollbar
 */

import {
  useRef,
  useEffect,
  useCallback,
  useState,
  type CSSProperties,
  type ReactNode,
} from 'react'

export interface QueueScrollAreaProps {
  children: ReactNode
  maxHeight?: string
  style?: CSSProperties
}

// Configuration
const THUMB_HEIGHT = 36
const TRACK_PADDING_PERCENT = 0.02

// Styles
const containerStyles: CSSProperties = {
  position: 'relative',
  overflow: 'hidden',
}

const scrollerStyles: CSSProperties = {
  height: '100%',
  overflowY: 'auto',
  overflowX: 'hidden',
  paddingRight: '24px', // Make room for custom scrollbar
  // Hide native scrollbar
  scrollbarWidth: 'none', // Firefox
  msOverflowStyle: 'none', // IE/Edge
}

const scrollbarStyles: CSSProperties = {
  position: 'absolute',
  top: 0,
  right: 0,
  bottom: 0,
  width: '20px',
  pointerEvents: 'none',
}

const scrollbarVisibleStyles: CSSProperties = {
  ...scrollbarStyles,
  display: 'block',
}

const scrollbarHiddenStyles: CSSProperties = {
  ...scrollbarStyles,
  display: 'none',
}

const trackStyles: CSSProperties = {
  position: 'absolute',
  inset: 0,
  width: '100%',
  height: '100%',
  pointerEvents: 'none',
}

const thumbStyles: CSSProperties = {
  position: 'absolute',
  left: '50%',
  transform: 'translateX(-50%)',
  width: '18px',
  height: `${THUMB_HEIGHT}px`,
  cursor: 'grab',
  pointerEvents: 'auto',
  transition: 'top 0.05s ease-out, filter 0.15s ease',
}

const thumbDraggingStyles: CSSProperties = {
  ...thumbStyles,
  cursor: 'grabbing',
}

// SVG Components
function ScrollbarTrack(): ReactNode {
  return (
    <svg viewBox="0 0 20 100" preserveAspectRatio="none" style={trackStyles}>
      {/* Top cap */}
      <path
        d="M 7.5 2 Q 10 1.8, 12.5 2"
        fill="none"
        stroke="#b5aa9e"
        strokeWidth="1"
        strokeLinecap="round"
      />
      {/* Main wavy line */}
      <path
        d="M 10 2 Q 9.8 8, 10.15 14 Q 10.3 20, 9.9 26 Q 9.7 32, 10.2 38 Q 10.35 44, 9.85 50 Q 9.7 56, 10.25 62 Q 10.4 68, 9.9 74 Q 9.75 80, 10.2 86 Q 10.3 92, 10 98"
        fill="none"
        stroke="#9a8f83"
        strokeWidth="1.2"
        strokeLinecap="round"
      />
      {/* Bottom cap */}
      <path
        d="M 7.5 98 Q 10 98.2, 12.5 98"
        fill="none"
        stroke="#b5aa9e"
        strokeWidth="1"
        strokeLinecap="round"
      />
    </svg>
  )
}

function ScrollbarThumb(): ReactNode {
  return (
    <svg viewBox="0 0 18 36" style={{ width: '100%', height: '100%' }}>
      {/* Ribbon body */}
      <path
        fill="#c9463d"
        stroke="#8a2f28"
        strokeWidth="1.2"
        strokeLinejoin="round"
        d="M 2 1 L 16 1 Q 16.5 1.5, 16 2 L 16 28 L 9 34 L 2 28 L 2 2 Q 1.5 1.5, 2 1 Z"
      />
      {/* Left highlight */}
      <path
        d="M 3 3 L 3 26"
        fill="none"
        stroke="#d4605a"
        strokeWidth="1"
        strokeLinecap="round"
        opacity="0.5"
      />
      {/* Top stitch line */}
      <path
        d="M 4 6 Q 9 5.5, 14 6"
        fill="none"
        stroke="#8a2f28"
        strokeWidth="0.8"
        strokeLinecap="round"
        opacity="0.4"
      />
    </svg>
  )
}

// Hide webkit scrollbar via injected CSS
const hideScrollbarCSS = `
  .queue-scroll-content::-webkit-scrollbar {
    display: none;
  }
`

let stylesInjected = false
function injectStyles(): void {
  if (stylesInjected || typeof document === 'undefined') return
  const style = document.createElement('style')
  style.textContent = hideScrollbarCSS
  document.head.appendChild(style)
  stylesInjected = true
}

export function QueueScrollArea({
  children,
  maxHeight,
  style,
}: QueueScrollAreaProps): ReactNode {
  const contentRef = useRef<HTMLDivElement>(null)
  const thumbRef = useRef<HTMLDivElement>(null)
  const [isVisible, setIsVisible] = useState(false)
  const [thumbTop, setThumbTop] = useState(0)
  const [isDragging, setIsDragging] = useState(false)
  const dragStartRef = useRef({ y: 0, scrollTop: 0 })

  // Inject styles on first render
  useEffect(() => {
    injectStyles()
  }, [])

  // Update thumb position based on scroll
  const updateThumbPosition = useCallback(() => {
    const content = contentRef.current
    if (!content) return

    const scrollable = content.scrollHeight - content.clientHeight
    const trackHeight = content.clientHeight

    // Show/hide based on whether content is scrollable
    setIsVisible(scrollable > 0)
    if (scrollable <= 0) return

    // Calculate track padding in pixels
    const trackPadding = trackHeight * TRACK_PADDING_PERCENT
    const minThumbTop = trackPadding
    const maxThumbTop = trackHeight - trackPadding - THUMB_HEIGHT
    const thumbRange = maxThumbTop - minThumbTop

    const scrollRatio = content.scrollTop / scrollable
    setThumbTop(minThumbTop + scrollRatio * thumbRange)
  }, [])

  // Listen to scroll events
  useEffect(() => {
    const content = contentRef.current
    if (!content) return

    content.addEventListener('scroll', updateThumbPosition, { passive: true })

    // Initial update
    updateThumbPosition()

    // Update on resize
    const resizeObserver = new ResizeObserver(updateThumbPosition)
    resizeObserver.observe(content)

    return () => {
      content.removeEventListener('scroll', updateThumbPosition)
      resizeObserver.disconnect()
    }
  }, [updateThumbPosition])

  // Drag handling
  const handleMouseDown = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault()
      const content = contentRef.current
      if (!content) return

      setIsDragging(true)
      dragStartRef.current = {
        y: e.clientY,
        scrollTop: content.scrollTop,
      }
    },
    []
  )

  useEffect(() => {
    if (!isDragging) return

    const handleMouseMove = (e: MouseEvent) => {
      const content = contentRef.current
      if (!content) return

      const trackHeight = content.clientHeight
      const scrollable = content.scrollHeight - content.clientHeight

      const trackPadding = trackHeight * TRACK_PADDING_PERCENT
      const minThumbTop = trackPadding
      const maxThumbTop = trackHeight - trackPadding - THUMB_HEIGHT
      const thumbRange = maxThumbTop - minThumbTop

      const deltaY = e.clientY - dragStartRef.current.y
      content.scrollTop =
        dragStartRef.current.scrollTop + (deltaY / thumbRange) * scrollable
    }

    const handleMouseUp = () => {
      setIsDragging(false)
    }

    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('mouseup', handleMouseUp)

    return () => {
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('mouseup', handleMouseUp)
    }
  }, [isDragging])

  return (
    <div
      style={{
        ...containerStyles,
        maxHeight,
        height: maxHeight ? undefined : '100%',
        ...style,
      }}
    >
      <div
        ref={contentRef}
        className="queue-scroll-content"
        style={scrollerStyles}
      >
        {children}
      </div>

      {/* Custom scrollbar */}
      <div style={isVisible ? scrollbarVisibleStyles : scrollbarHiddenStyles}>
        <ScrollbarTrack />
        <div
          ref={thumbRef}
          style={{
            ...(isDragging ? thumbDraggingStyles : thumbStyles),
            top: `${thumbTop}px`,
          }}
          onMouseDown={handleMouseDown}
        >
          <ScrollbarThumb />
        </div>
      </div>
    </div>
  )
}
