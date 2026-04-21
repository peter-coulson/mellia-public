import { useId, useState, type CSSProperties } from 'react'

interface PasswordInputProps {
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  error?: string
  disabled?: boolean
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

const inputWrapperStyles: CSSProperties = {
  position: 'relative',
  display: 'flex',
  alignItems: 'center',
}

const getInputStyles = (hasError: boolean, disabled: boolean): CSSProperties => ({
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  color: 'var(--color-ink)',
  backgroundColor: disabled ? 'var(--color-paper)' : 'var(--color-surface)',
  border: hasError ? '1.5px solid var(--color-error)' : 'var(--border-light)',
  borderRadius: 'var(--radius-md)',
  padding: '10px 44px 10px 12px',
  width: '100%',
  outline: 'none',
  transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
  opacity: disabled ? 0.6 : 1,
  cursor: disabled ? 'not-allowed' : 'text',
})

const toggleButtonStyles: CSSProperties = {
  position: 'absolute',
  right: '8px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '32px',
  height: '32px',
  border: 'none',
  borderRadius: 'var(--radius-sm)',
  backgroundColor: 'transparent',
  color: 'var(--color-ink-tertiary)',
  cursor: 'pointer',
  transition: 'background-color 0.15s ease, color 0.15s ease',
}

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
  color: 'var(--color-error)',
  margin: 0,
}

function EyeIcon({ visible }: { visible: boolean }) {
  if (visible) {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M12 5C7 5 2.73 8.11 1 12.5C2.73 16.89 7 20 12 20C17 20 21.27 16.89 23 12.5C21.27 8.11 17 5 12 5Z"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="12" cy="12.5" r="3.5" stroke="currentColor" strokeWidth="2" />
      </svg>
    )
  }

  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M9.88 9.88C9.32 10.44 9 11.2 9 12C9 13.66 10.34 15 12 15C12.8 15 13.56 14.68 14.12 14.12M3 3L21 21M10.59 6.59C11.05 6.5 11.52 6.5 12 6.5C17 6.5 21.27 9.61 23 14C22.36 15.61 21.39 17.06 20.21 18.24M17.94 17.94C16.23 19.24 14.18 20 12 20C7 20 2.73 16.89 1 12.5C1.96 10.03 3.62 7.9 5.76 6.3"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function PasswordInput({
  label,
  value,
  onChange,
  placeholder,
  error,
  disabled = false,
  id,
}: PasswordInputProps) {
  const [visible, setVisible] = useState(false)
  const generatedId = useId()
  const inputId = id ?? generatedId
  const errorId = `${inputId}-error`
  const hasError = Boolean(error)

  const handleFocus = (e: React.FocusEvent<HTMLInputElement>) => {
    if (!hasError) {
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

  const handleToggleHover = (e: React.MouseEvent<HTMLButtonElement>, hover: boolean) => {
    if (!disabled) {
      e.currentTarget.style.backgroundColor = hover ? 'rgba(44, 36, 22, 0.08)' : 'transparent'
      e.currentTarget.style.color = hover ? 'var(--color-ink)' : 'var(--color-ink-tertiary)'
    }
  }

  return (
    <div style={containerStyles}>
      <label htmlFor={inputId} style={labelStyles}>
        {label}
      </label>
      <div style={inputWrapperStyles}>
        <input
          id={inputId}
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          disabled={disabled}
          aria-invalid={hasError}
          aria-describedby={hasError ? errorId : undefined}
          style={getInputStyles(hasError, disabled)}
          onFocus={handleFocus}
          onBlur={handleBlur}
        />
        <button
          type="button"
          aria-label={visible ? 'Hide password' : 'Show password'}
          onClick={() => setVisible(!visible)}
          disabled={disabled}
          style={{
            ...toggleButtonStyles,
            opacity: disabled ? 0.5 : 1,
            cursor: disabled ? 'not-allowed' : 'pointer',
          }}
          onMouseEnter={(e) => handleToggleHover(e, true)}
          onMouseLeave={(e) => handleToggleHover(e, false)}
        >
          <EyeIcon visible={visible} />
        </button>
      </div>
      {hasError && (
        <p id={errorId} style={errorStyles} role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
