/**
 * SubscribePage - Subscription paywall page
 *
 * Shown to authenticated users without an active subscription.
 * Allows selecting a plan and redirecting to Stripe Checkout.
 * Handles return from Stripe with polling for subscription status.
 */

import { useState, useEffect, useCallback, type CSSProperties, type ReactNode } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { SketchyButton } from '@/components/sketchy'
import { PricingCard, type PlanType } from '@/components/pricing'
import { Spinner } from '@/components/feedback/Spinner'
import { useAuthStore } from '@/stores/authStore'
import { getSubscriptionPrices, createCheckout, type SubscriptionPrices } from '@/api/subscription'

// ============================================
// Styles
// ============================================

const pageStyles: CSSProperties = {
  minHeight: '100vh',
  display: 'flex',
  flexDirection: 'column',
  justifyContent: 'center',
}

const contentStyles: CSSProperties = {
  maxWidth: '600px',
  width: '100%',
  margin: '0 auto',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  textAlign: 'center',
  padding: 'clamp(24px, 5vh, 48px) clamp(16px, 5vw, 32px)',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.75rem, 4vw, 2.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 12px 0',
}

const taglineStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: 'clamp(1.2rem, 2.25vw, 1.45rem)',
  fontWeight: 600,
  color: 'var(--color-ink-tertiary)',
  margin: '0 0 40px 0',
}

const pricingGridStyles: CSSProperties = {
  display: 'grid',
  gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
  gap: '20px',
  width: '100%',
  marginBottom: '56px',
}

const ctaContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '16px',
  marginBottom: '24px',
}

const trustStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.85rem',
  color: 'var(--color-ink-tertiary)',
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
}

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-rating-again)',
  backgroundColor: 'rgba(239, 68, 68, 0.1)',
  padding: '12px 16px',
  borderRadius: '8px',
  marginBottom: '16px',
  textAlign: 'center',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '16px',
  padding: '48px',
}

const loadingTextStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  color: 'var(--color-ink-secondary)',
}

const signOutLinkStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  textDecoration: 'underline',
  cursor: 'pointer',
  marginTop: '24px',
}

// ============================================
// Components
// ============================================

function LockIcon(): ReactNode {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  )
}

// ============================================
// Main Component
// ============================================

export default function SubscribePage(): ReactNode {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { user, signOut, fetchSubscription, subscription } = useAuthStore()

  const [prices, setPrices] = useState<SubscriptionPrices | null>(null)
  const [selectedPlan, setSelectedPlan] = useState<PlanType>('yearly')
  const [isLoading, setIsLoading] = useState(false)
  const [isPricesLoading, setIsPricesLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isPolling, setIsPolling] = useState(false)

  // Fetch subscription status and prices on mount
  useEffect(() => {
    // Always fetch fresh subscription status
    if (user) {
      void fetchSubscription()
    }

    const fetchPrices = async () => {
      try {
        const data = await getSubscriptionPrices()
        setPrices(data)
      } catch (err) {
        console.error('Failed to fetch prices:', err)
        setError('Failed to load pricing. Please refresh the page.')
      } finally {
        setIsPricesLoading(false)
      }
    }
    void fetchPrices()
  }, [user, fetchSubscription])

  // Poll for subscription status after successful checkout
  const pollSubscription = useCallback(async () => {
    setIsPolling(true)
    const maxAttempts = 30
    let attempts = 0

    const poll = async () => {
      attempts++
      await fetchSubscription()

      // Check if we now have access
      const currentSubscription = useAuthStore.getState().subscription
      if (currentSubscription?.has_access) {
        setIsPolling(false)
        void navigate('/', { replace: true })
        return
      }

      if (attempts < maxAttempts) {
        setTimeout(() => void poll(), 1000)
      } else {
        setIsPolling(false)
        setError('Subscription activation is taking longer than expected. Please refresh the page.')
      }
    }

    await poll()
  }, [fetchSubscription, navigate])

  // Handle return from Stripe checkout
  useEffect(() => {
    const success = searchParams.get('success')
    const canceled = searchParams.get('canceled')

    if (success === 'true') {
      // Start polling for subscription status
      void pollSubscription()
    } else if (canceled === 'true') {
      setError('Checkout was canceled. Select a plan to try again.')
    }
  }, [searchParams, pollSubscription])

  // Redirect to app if already has access
  useEffect(() => {
    if (subscription?.has_access) {
      void navigate('/', { replace: true })
    }
  }, [subscription, navigate])

  const handleCheckout = () => {
    if (!prices) return

    const priceId = selectedPlan === 'monthly' ? prices.monthly : prices.yearly
    if (!priceId) {
      setError('Selected plan is not available.')
      return
    }

    setIsLoading(true)
    setError(null)

    createCheckout(priceId)
      .then(({ checkout_url }) => {
        // Redirect to Stripe
        window.location.href = checkout_url
      })
      .catch((err) => {
        console.error('Checkout failed:', err)
        setError('Failed to start checkout. Please try again.')
        setIsLoading(false)
      })
  }

  const handleSignOut = () => {
    void signOut().then(() => {
      void navigate('/', { replace: true })
    })
  }

  // Show polling state
  if (isPolling) {
    return (
      <div style={pageStyles}>
        <div style={loadingContainerStyles}>
          <Spinner size="lg" />
          <p style={loadingTextStyles}>Activating your subscription...</p>
        </div>
      </div>
    )
  }

  // Show loading while fetching prices
  if (isPricesLoading) {
    return (
      <div style={pageStyles}>
        <div style={loadingContainerStyles}>
          <Spinner size="lg" />
        </div>
      </div>
    )
  }

  return (
    <div style={pageStyles}>
      <div style={contentStyles}>
        <h1 style={titleStyles}>Subscribe to Mellia</h1>
        <p style={taglineStyles}>Create memories that stick with you</p>

        {error && <div style={errorStyles}>{error}</div>}

        <div style={pricingGridStyles}>
          <PricingCard
            type="monthly"
            selectable
            selected={selectedPlan === 'monthly'}
            onSelect={() => setSelectedPlan('monthly')}
            disabled={!prices?.monthly}
          />
          <PricingCard
            type="yearly"
            selectable
            selected={selectedPlan === 'yearly'}
            onSelect={() => setSelectedPlan('yearly')}
            disabled={!prices?.yearly}
          />
        </div>

        <div style={ctaContainerStyles}>
          <SketchyButton onClick={handleCheckout} disabled={isLoading || !prices}>
            {isLoading ? 'Loading...' : 'Continue to payment'}
          </SketchyButton>

          <div style={trustStyles}>
            <LockIcon />
            Secure checkout powered by Stripe
          </div>
        </div>

        {user && (
          <button type="button" onClick={handleSignOut} style={signOutLinkStyles}>
            Sign out ({user.email})
          </button>
        )}
      </div>
    </div>
  )
}
