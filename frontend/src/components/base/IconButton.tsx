import type { CSSProperties } from 'react'
import {
  X,
  Play,
  SkipForward,
  ArrowCounterClockwise,
  DotsThreeVertical,
  ArrowsClockwise,
  DownloadSimple,
} from '@phosphor-icons/react'

type IconName = 'close' | 'play' | 'skip' | 'restore' | 'more' | 'refresh' | 'download'

interface IconButtonProps {
  icon: IconName
  size: 'sm' | 'md'
  label: string
  disabled?: boolean
  onClick?: () => void
  className?: string
}

const sizeMap: Record<IconButtonProps['size'], { button: number; icon: number }> = {
  sm: { button: 32, icon: 16 },
  md: { button: 44, icon: 20 },
}

const iconComponents: Record<IconName, typeof X> = {
  close: X,
  play: Play,
  skip: SkipForward,
  restore: ArrowCounterClockwise,
  more: DotsThreeVertical,
  refresh: ArrowsClockwise,
  download: DownloadSimple,
}

export function IconButton({
  icon,
  size,
  label,
  disabled = false,
  onClick,
  className,
}: IconButtonProps) {
  const { button: buttonSize, icon: iconSize } = sizeMap[size]

  const styles: CSSProperties = {
    width: buttonSize,
    height: buttonSize,
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    border: 'none',
    borderRadius: 'var(--radius-md)',
    backgroundColor: 'transparent',
    color: 'var(--color-ink-tertiary)',
    cursor: disabled ? 'not-allowed' : 'pointer',
    opacity: disabled ? 0.5 : 1,
    transition: 'background-color 0.15s ease, color 0.15s ease',
  }

  const handleMouseEnter = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (!disabled) {
      e.currentTarget.style.backgroundColor = 'rgba(44, 36, 22, 0.08)'
      e.currentTarget.style.color = 'var(--color-ink)'
    }
  }

  const handleMouseLeave = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.currentTarget.style.backgroundColor = 'transparent'
    e.currentTarget.style.color = 'var(--color-ink-tertiary)'
  }

  const IconComponent = iconComponents[icon]

  return (
    <button
      type="button"
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className={className}
      style={styles}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      <IconComponent size={iconSize} />
    </button>
  )
}
