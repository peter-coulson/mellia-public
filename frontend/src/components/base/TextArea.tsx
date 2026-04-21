import { useId, type CSSProperties } from 'react'

interface TextAreaProps {
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  error?: string
  disabled?: boolean
  rows?: number
  id?: string
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '6px',
  width: '100%',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const getTextAreaStyles = (hasError: boolean, disabled: boolean): CSSProperties => ({
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  lineHeight: '1.5',
  color: 'var(--color-ink)',
  backgroundColor: disabled ? 'var(--color-paper)' : 'var(--color-surface)',
  border: hasError ? '1.5px solid var(--color-error)' : 'var(--border-light)',
  borderRadius: 'var(--radius-md)',
  padding: '10px 12px',
  width: '100%',
  resize: 'vertical',
  outline: 'none',
  transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
  opacity: disabled ? 0.6 : 1,
  cursor: disabled ? 'not-allowed' : 'text',
})

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
  color: 'var(--color-error)',
  margin: 0,
}

export function TextArea({
  label,
  value,
  onChange,
  placeholder,
  error,
  disabled = false,
  rows = 3,
  id,
}: TextAreaProps) {
  const generatedId = useId()
  const textAreaId = id ?? generatedId
  const errorId = `${textAreaId}-error`
  const hasError = Boolean(error)

  const handleFocus = (e: React.FocusEvent<HTMLTextAreaElement>) => {
    if (!hasError) {
      e.currentTarget.style.borderColor = 'var(--color-accent)'
      e.currentTarget.style.boxShadow = '0 0 0 3px var(--color-accent-light)'
    }
  }

  const handleBlur = (e: React.FocusEvent<HTMLTextAreaElement>) => {
    if (!hasError) {
      e.currentTarget.style.borderColor = ''
      e.currentTarget.style.boxShadow = ''
    }
  }

  return (
    <div style={containerStyles}>
      <label htmlFor={textAreaId} style={labelStyles}>
        {label}
      </label>
      <textarea
        id={textAreaId}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        rows={rows}
        aria-invalid={hasError}
        aria-describedby={hasError ? errorId : undefined}
        style={getTextAreaStyles(hasError, disabled)}
        onFocus={handleFocus}
        onBlur={handleBlur}
      />
      {hasError && (
        <p id={errorId} style={errorStyles} role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
