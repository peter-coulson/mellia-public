/**
 * RootPage - Entry point that shows different content based on auth state
 *
 * - Not logged in: Shows the LandingPage (marketing page)
 * - Logged in without subscription: Redirects to /subscribe
 * - Logged in with subscription: Shows the HomePage (decks screen)
 */

import { useEffect, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'
import { AppLoader } from '@/components/feedback/AppLoader'
import { GlobalShortcuts } from '@/components/layout/GlobalShortcuts'
import HomePage from './HomePage'
import LandingPage from './LandingPage'

export default function RootPage(): ReactNode {
  const navigate = useNavigate()
  const { user, isLoading, isInitialized, subscription, isSubscriptionLoading, fetchSubscription } =
    useAuthStore()

  // Fetch subscription when user is authenticated
  useEffect(() => {
    if (user && !subscription && !isSubscriptionLoading) {
      void fetchSubscription()
    }
  }, [user, subscription, isSubscriptionLoading, fetchSubscription])

  // Redirect to subscribe if no access
  useEffect(() => {
    if (user && subscription && !subscription.has_access) {
      void navigate('/subscribe', { replace: true })
    }
  }, [user, subscription, navigate])

  // Show loading state while auth is initializing
  if (!isInitialized || isLoading) {
    return <AppLoader />
  }

  // Not authenticated, show the landing page
  if (!user) {
    return <LandingPage />
  }

  // Show loading while fetching subscription
  if (!subscription || isSubscriptionLoading) {
    return <AppLoader />
  }

  // No subscription access - will redirect via useEffect above
  if (!subscription.has_access) {
    return <AppLoader />
  }

  // Authenticated with subscription, show the decks page
  return (
    <>
      <GlobalShortcuts />
      <HomePage />
    </>
  )
}
