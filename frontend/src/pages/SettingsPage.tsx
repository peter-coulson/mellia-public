/**
 * SettingsPage - User preferences with notebook aesthetic
 *
 * Single sketchy card containing all settings sections with hand-drawn dividers.
 * Uses the sidebar layout pattern consistent with other pages.
 */

import { useState, type CSSProperties, type ReactNode } from 'react'
import { NotebookSidebar, MenuButton, VerticalDivider } from '@/components/layout'
import { SketchyCard, SketchyCheckbox, SketchyButton, HandDrawnDivider } from '@/components/sketchy'
import { Spinner } from '@/components/feedback'
import { ChangePasswordModal } from '@/components/auth/ChangePasswordModal'
import { useAuthStore } from '@/stores/authStore'
import { usePreferences, useUpdatePreferences } from '@/api/preferences'
import { useAppConfig } from '@/api/config'
import { useDecks, useDeleteDeck } from '@/api/decks'
import { useIsMobile } from '@/hooks/useMediaQuery'

// ============================================
// Styles
// ============================================

const layoutStyles: CSSProperties = {
  display: 'flex',
  minHeight: '100vh',
}

const mainStyles: CSSProperties = {
  flex: 1,
  padding: '2rem',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
}

const mainMobileStyles: CSSProperties = {
  ...mainStyles,
  paddingTop: '4.5rem',
  alignItems: 'stretch',
}

const contentStyles: CSSProperties = {
  width: '100%',
  maxWidth: '500px',
}

const cardInnerStyles: CSSProperties = {
  padding: '24px',
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
}

const sectionStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
}

const sectionLabelStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '0.95rem',
  fontWeight: 600,
  color: 'var(--color-ink-subtle)',
  textTransform: 'uppercase',
  letterSpacing: '0.08em',
  marginBottom: '4px',
}

const optionsContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
}

const dividerContainerStyles: CSSProperties = {
  padding: '12px 0',
}

const emailDisplayStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  padding: '10px 0',
}

const accountActionsStyles: CSSProperties = {
  display: 'flex',
  flexWrap: 'wrap',
  gap: '12px',
  marginTop: '8px',
}

const deckListStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  marginTop: '8px',
}

const deckItemStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px',
  borderRadius: '4px',
  backgroundColor: 'var(--color-paper-light)',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
}

const deckNameStyles: CSSProperties = {
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '400px',
}

const errorContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '16px',
  minHeight: '400px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  color: 'var(--color-ink-tertiary)',
}

// ============================================
// Component
// ============================================

export default function SettingsPage(): ReactNode {
  const isMobile = useIsMobile()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)
  const { user, authMethod, signOut } = useAuthStore()
  const [isPasswordModalOpen, setIsPasswordModalOpen] = useState(false)
  const [isSigningOut, setIsSigningOut] = useState(false)
  const [deletingDeckId, setDeletingDeckId] = useState<string | null>(null)

  const { data: preferences, isLoading, isError, refetch } = usePreferences()
  const { data: appConfig } = useAppConfig()
  const { data: decks } = useDecks()
  const updatePreferences = useUpdatePreferences()
  const deleteDeck = useDeleteDeck()

  // Get styles from config
  const imageStyles = appConfig?.image_styles ?? []
  const defaultImageStyle = appConfig?.defaults.image_style ?? 'ghibli'

  const isOAuthUser = authMethod === 'google'

  const handleGenderChange = (gender: 'male' | 'female') => {
    updatePreferences.mutate({ voice_gender: gender })
  }

  const handleImageStyleChange = (style: string) => {
    updatePreferences.mutate({ default_image_style: style })
  }

  const handleReviewBackStyleChange = (style: 'translation' | 'monolingual') => {
    updatePreferences.mutate({ review_back_style: style })
  }

  const handleSignOut = async () => {
    setIsSigningOut(true)
    try {
      console.log('[SettingsPage] Starting signout...')
      await signOut()
      console.log('[SettingsPage] Signout successful - ProtectedRoute will handle navigation')
      // Don't manually navigate - let ProtectedRoute redirect to /welcome
      // when it sees user is null
    } catch (error) {
      console.error('[SettingsPage] Signout failed:', error)
      setIsSigningOut(false)
    }
  }

  const handleDeleteDeck = async (deckId: string) => {
    if (deletingDeckId === deckId) {
      // Confirm delete
      try {
        await deleteDeck.mutateAsync(deckId)
        setDeletingDeckId(null)
      } catch (error) {
        console.error('Failed to delete deck:', error)
        setDeletingDeckId(null)
      }
    } else {
      // First click - show confirmation
      setDeletingDeckId(deckId)
    }
  }

  const handleCancelDelete = () => {
    setDeletingDeckId(null)
  }

  const renderContent = () => {
    if (isLoading) {
      return (
        <div style={loadingContainerStyles}>
          <Spinner size="lg" />
        </div>
      )
    }

    if (isError) {
      return (
        <div style={errorContainerStyles}>
          <span>Failed to load settings</span>
          <SketchyButton onClick={() => void refetch()}>try again</SketchyButton>
        </div>
      )
    }

    const currentGender = preferences?.voice_gender ?? 'female'
    const currentImageStyle = preferences?.default_image_style ?? defaultImageStyle
    const currentReviewBackStyle = preferences?.review_back_style ?? 'translation'

    return (
      <div style={contentStyles}>
        <SketchyCard elevation={2}>
          <div style={cardInnerStyles}>
            {/* Voice Section */}
            <div style={sectionStyles}>
              <span style={sectionLabelStyles}>voice</span>
              <div style={optionsContainerStyles}>
                <SketchyCheckbox
                  checked={currentGender === 'male'}
                  onChange={() => handleGenderChange('male')}
                  label="Male"
                  name="gender"
                />
                <SketchyCheckbox
                  checked={currentGender === 'female'}
                  onChange={() => handleGenderChange('female')}
                  label="Female"
                  name="gender"
                />
              </div>
            </div>

            <div style={dividerContainerStyles}>
              <HandDrawnDivider inset={0} />
            </div>

            {/* Image Style Section */}
            <div style={sectionStyles}>
              <span style={sectionLabelStyles}>default image style</span>
              <div style={optionsContainerStyles}>
                {imageStyles.map((style) => (
                  <SketchyCheckbox
                    key={style.code}
                    checked={currentImageStyle === style.code}
                    onChange={() => handleImageStyleChange(style.code)}
                    label={style.name}
                    description={style.description}
                    name="imageStyle"
                  />
                ))}
              </div>
            </div>

            <div style={dividerContainerStyles}>
              <HandDrawnDivider inset={0} />
            </div>

            {/* Review Card Back Style Section */}
            <div style={sectionStyles}>
              <span style={sectionLabelStyles}>review card back</span>
              <div style={optionsContainerStyles}>
                <SketchyCheckbox
                  checked={currentReviewBackStyle === 'translation'}
                  onChange={() => handleReviewBackStyleChange('translation')}
                  label="Translation"
                  description="Show English translation"
                  name="reviewBackStyle"
                />
                <SketchyCheckbox
                  checked={currentReviewBackStyle === 'monolingual'}
                  onChange={() => handleReviewBackStyleChange('monolingual')}
                  label="Monolingual"
                  description="Show definition in target language"
                  name="reviewBackStyle"
                />
              </div>
            </div>

            <div style={dividerContainerStyles}>
              <HandDrawnDivider inset={0} />
            </div>

            {/* Deck Management Section */}
            {decks && decks.length > 0 && (
              <>
                <div style={sectionStyles}>
                  <span style={sectionLabelStyles}>deck management</span>
                  <div style={deckListStyles}>
                    {decks.map((deck) => (
                      <div key={deck.id} style={deckItemStyles}>
                        <span style={deckNameStyles}>{deck.name}</span>
                        <div style={{ display: 'flex', gap: '8px' }}>
                          {deletingDeckId === deck.id ? (
                            <>
                              <SketchyButton
                                onClick={() => void handleDeleteDeck(deck.id)}
                                disabled={deleteDeck.isPending}
                              >
                                {deleteDeck.isPending ? 'deleting...' : 'confirm'}
                              </SketchyButton>
                              <SketchyButton onClick={handleCancelDelete}>cancel</SketchyButton>
                            </>
                          ) : (
                            <SketchyButton onClick={() => void handleDeleteDeck(deck.id)}>
                              delete
                            </SketchyButton>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={dividerContainerStyles}>
                  <HandDrawnDivider inset={0} />
                </div>
              </>
            )}

            {/* Account Section */}
            <div style={sectionStyles}>
              <span style={sectionLabelStyles}>account</span>
              <div style={emailDisplayStyles}>{user?.email ?? 'No email'}</div>
              <div style={accountActionsStyles}>
                {!isOAuthUser && (
                  <SketchyButton onClick={() => setIsPasswordModalOpen(true)}>
                    change password
                  </SketchyButton>
                )}
                <SketchyButton onClick={() => void handleSignOut()} disabled={isSigningOut}>
                  {isSigningOut ? 'signing out...' : 'sign out'}
                </SketchyButton>
              </div>
            </div>
          </div>
        </SketchyCard>
      </div>
    )
  }

  return (
    <div style={layoutStyles}>
      {/* Mobile: hamburger menu + slide-out sidebar */}
      {isMobile && (
        <>
          <MenuButton onClick={() => setIsSidebarOpen(true)} />
          <NotebookSidebar
            isMobile
            isOpen={isSidebarOpen}
            onClose={() => setIsSidebarOpen(false)}
          />
        </>
      )}

      {/* Desktop: permanent sidebar with divider */}
      {!isMobile && (
        <>
          <NotebookSidebar />
          <VerticalDivider />
        </>
      )}

      <main style={isMobile ? mainMobileStyles : mainStyles}>{renderContent()}</main>

      <ChangePasswordModal
        isOpen={isPasswordModalOpen}
        onClose={() => setIsPasswordModalOpen(false)}
      />
    </div>
  )
}
