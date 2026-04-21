import { useId, type CSSProperties } from 'react'

interface InputProps {
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  error?: string
  disabled?: boolean
  type?: 'text' | 'email' | 'password'
  id?: string
  autoComplete?: string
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

const getInputStyles = (hasError: boolean, disabled: boolean): CSSProperties => ({
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  color: 'var(--color-ink)',
  backgroundColor: disabled ? 'var(--color-paper)' : 'var(--color-surface)',
  border: hasError ? '1.5px solid var(--color-error)' : 'var(--border-light)',
  borderRadius: 'var(--radius-md)',
  padding: '10px 12px',
  width: '100%',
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

// Infer autocomplete value based on input type and label
function getAutoComplete(type: string, label: string, autoComplete?: string): string | undefined {
  if (autoComplete) return autoComplete

  const labelLower = label.toLowerCase()
  if (type === 'email' || labelLower.includes('email')) return 'email'
  if (type === 'password') {
    if (labelLower.includes('new') || labelLower.includes('confirm')) return 'new-password'
    return 'current-password'
  }
  if (labelLower.includes('name')) {
    if (labelLower.includes('first')) return 'given-name'
    if (labelLower.includes('last')) return 'family-name'
    return 'name'
  }
  return undefined
}

export function Input({
  label,
  value,
  onChange,
  placeholder,
  error,
  disabled = false,
  type = 'text',
  id,
  autoComplete,
}: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const errorId = `${inputId}-error`
  const hasError = Boolean(error)
  const computedAutoComplete = getAutoComplete(type, label, autoComplete)

  const handleFocus = (e: React.FocusEvent<HTMLInputElement>) => {
    // Show focus ring for keyboard navigation
    if (e.target.matches(':focus-visible')) {
      e.currentTarget.style.borderColor = 'var(--color-accent)'
      e.currentTarget.style.boxShadow = 'var(--focus-ring)'
    } else if (!hasError) {
      // For mouse focus, show subtle highlight
      e.currentTarget.style.borderColor = 'var(--color-accent)'
      e.currentTarget.style.boxShadow = '0 0 0 3px var(--color-accent-light)'
    }
  }

  const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
    if (!hasError) {
      e.currentTarget.style.borderColor = ''
      e.currentTarget.style.boxShadow = ''
    }
  }

  return (
    <div style={containerStyles}>
      <label htmlFor={inputId} style={labelStyles}>
        {label}
      </label>
      <input
        id={inputId}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        autoComplete={computedAutoComplete}
        aria-invalid={hasError}
        aria-describedby={hasError ? errorId : undefined}
        style={getInputStyles(hasError, disabled)}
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
