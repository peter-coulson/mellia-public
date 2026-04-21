import type { CSSProperties } from 'react'

export interface SkeletonProps {
  variant: 'text' | 'circular' | 'rectangular'
  width?: string | number
  height?: string | number
  className?: string
}

const shimmerKeyframes = `
@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}
`

export function Skeleton({ variant, width, height, className }: SkeletonProps) {
  const getVariantStyles = (): CSSProperties => {
    switch (variant) {
      case 'text':
        return {
          width: width ?? '100%',
          height: height ?? '1em',
          borderRadius: 'var(--radius-sm)',
        }
      case 'circular':
        return {
          width: width ?? '40px',
          height: height ?? '40px',
          borderRadius: '50%',
        }
      case 'rectangular':
        return {
          width: width ?? '100%',
          height: height ?? '100px',
          borderRadius: 'var(--radius-md)',
        }
    }
  }

  const baseStyles: CSSProperties = {
    display: 'block',
    backgroundColor: 'var(--color-paper)',
    backgroundImage:
      'linear-gradient(90deg, var(--color-paper) 0%, var(--color-surface) 50%, var(--color-paper) 100%)',
    backgroundSize: '200% 100%',
    animation: 'shimmer 1.5s ease-in-out infinite',
  }

  return (
    <>
      <style>{shimmerKeyframes}</style>
      <span
        className={className}
        style={{ ...baseStyles, ...getVariantStyles() }}
        role="status"
        aria-label="Loading"
        aria-busy="true"
      />
    </>
  )
}
