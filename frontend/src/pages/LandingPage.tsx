/**
 * LandingPage - Marketing page for non-authenticated users
 *
 * Structure: Hero → Carousel → [New sections TBD] → Pricing → Footer
 * See docs/LANDING_PAGE_SECTIONS.md for section planning
 */

import { type CSSProperties, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { SketchyButton } from '@/components/sketchy'
import { PricingCard } from '@/components/pricing'
import { CardShowcase, SAMPLE_CARDS, CardCreationFlow } from '@/components/landing'

// ============================================
// Styles
// ============================================

const pageStyles: CSSProperties = {
  minHeight: '100vh',
  display: 'flex',
  flexDirection: 'column',
}

// Navigation
const navStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  padding: '16px clamp(16px, 5vw, 32px)',
}

const logoStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.35rem',
  fontWeight: 500,
  color: 'var(--color-ink)',
  textDecoration: 'none',
}

const navLinkStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.35rem',
  fontWeight: 500,
  color: 'var(--color-ink)',
  textDecoration: 'none',
}

// Hero
const heroStyles: CSSProperties = {
  minHeight: 'clamp(200px, 30vh, 400px)',
  display: 'flex',
  flexDirection: 'column',
  justifyContent: 'center',
  alignItems: 'center',
  textAlign: 'center',
  padding: 'clamp(24px, 5vh, 48px) clamp(16px, 5vw, 32px)',
}

const taglineStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(2.5rem, 6vw, 4rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  lineHeight: 1.1,
  maxWidth: '800px',
}

const subheadlineStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: 'clamp(1.2rem, 2.25vw, 1.45rem)',
  fontWeight: 600,
  color: 'var(--color-ink-tertiary)',
  margin: '24px 0 0 0',
  maxWidth: '500px',
}

// Sections
const sectionStyles: CSSProperties = {
  padding: '48px clamp(16px, 5vw, 32px)',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
}

const showcaseSectionStyles: CSSProperties = {
  padding: '16px 0 48px 0',
}

const sectionTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.75rem, 4vw, 2.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 16px 0',
  textAlign: 'center',
}

const sectionBodyStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-secondary)',
  lineHeight: 1.6,
  maxWidth: '600px',
  textAlign: 'center',
  margin: 0,
}

// Pricing CTA
const pricingCtaStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
  marginTop: '40px',
  marginBottom: '32px',
}

// Pricing
const pricingGridStyles: CSSProperties = {
  display: 'grid',
  gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
  gap: '20px',
  maxWidth: '600px',
  width: '100%',
  marginTop: '32px',
  marginBottom: '15px',
}

// Payment trust
const paymentTrustStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '12px',
  marginTop: '24px',
}

const cardIconsStyles: CSSProperties = {
  display: 'flex',
  gap: '8px',
  alignItems: 'center',
}

const stripeBadgeStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.85rem',
  color: 'var(--color-ink-tertiary)',
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
}

// Footer
const footerStyles: CSSProperties = {
  marginTop: 'auto',
  padding: '32px clamp(16px, 5vw, 32px)',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '20px',
}

const footerLinksStyles: CSSProperties = {
  display: 'flex',
  gap: '24px',
  flexWrap: 'wrap',
  justifyContent: 'center',
}

const footerLinkStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-tertiary)',
  textDecoration: 'none',
}

const footerCopyrightStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-subtle)',
}

// ============================================
// Components
// ============================================

function Navigation(): ReactNode {
  return (
    <nav style={navStyles}>
      <Link to="/" style={logoStyles}>
        Mellia
      </Link>
      <Link to="/login" style={navLinkStyles}>
        Log in
      </Link>
    </nav>
  )
}

function Hero(): ReactNode {
  return (
    <section style={heroStyles}>
      <h1 style={taglineStyles}>
        Create <em>memories</em> that stick with you
      </h1>
      <p style={subheadlineStyles}>Effortless flashcards for language learners</p>
    </section>
  )
}

function CardShowcaseSection(): ReactNode {
  return (
    <section style={showcaseSectionStyles}>
      <CardShowcase cards={SAMPLE_CARDS} />
    </section>
  )
}

function CardCreationSection(): ReactNode {
  return <CardCreationFlow />
}

const whyTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.1rem, 1.8vw, 1.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 12px 0',
}

const whyBodyStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-secondary)',
  lineHeight: 1.6,
  margin: '0 0 32px 0',
}

function WhyThisWorksSection(): ReactNode {
  return (
    <section style={sectionStyles}>
      <h2 style={sectionTitleStyles}>Why this works</h2>
      <div style={{ maxWidth: '600px', textAlign: 'center' }}>
        <h3 style={whyTitleStyles}>Your memory, not ours</h3>
        <p style={whyBodyStyles}>
          A stock beach photo won't stick. Your dad, your sandcastle, your shell on top—that's
          yours. You connect <em>praia</em> to memories you already have, ones that run deep.
        </p>
        <h3 style={whyTitleStyles}>You write it yourself</h3>
        <p style={whyBodyStyles}>
          Crafting "the waves getting closer" and "the shell on top" asks something of you. That
          effort binds the word to the memory.
        </p>
        <h3 style={whyTitleStyles}>No English on the card</h3>
        <p style={{ ...whyBodyStyles, margin: 0 }}>
          You see <em>praia</em>, you see the image, you know the meaning. No translation step.
          That's how fluency works.
        </p>
      </div>
    </section>
  )
}

function AnkiExportSection(): ReactNode {
  return (
    <section style={sectionStyles}>
      <h2 style={sectionTitleStyles}>Export to Anki</h2>
      <p style={sectionBodyStyles}>
        Your cards, your system. Export to Anki with images, audio, and all metadata intact. Review
        anywhere, on any device.
      </p>
    </section>
  )
}

const languagesStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  gap: 'clamp(16px, 4vw, 32px)',
  flexWrap: 'wrap',
}

const languageItemStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.05rem',
  color: 'var(--color-ink-secondary)',
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
}

function LanguagesSection(): ReactNode {
  const languages = [
    { flag: '🇪🇸', name: 'Spanish' },
    { flag: '🇩🇪', name: 'German' },
    { flag: '🇫🇷', name: 'French' },
    { flag: '🇮🇹', name: 'Italian' },
    { flag: '🇵🇹', name: 'Portuguese' },
  ]

  return (
    <section style={sectionStyles}>
      <h2 style={sectionTitleStyles}>Supported languages</h2>
      <div style={languagesStyles}>
        {languages.map(({ flag, name }) => (
          <span key={name} style={languageItemStyles}>
            <span>{flag}</span>
            {name}
          </span>
        ))}
      </div>
    </section>
  )
}

function PricingSection(): ReactNode {
  return (
    <section style={sectionStyles}>
      <h2 style={sectionTitleStyles}>Simple pricing</h2>
      <p style={sectionBodyStyles}>
        One plan, everything included. Pay monthly or save with annual.
      </p>
      <div style={pricingGridStyles}>
        <PricingCard type="monthly" compact />
        <PricingCard type="yearly" compact />
      </div>
      <div style={pricingCtaStyles}>
        <Link to="/signup">
          <SketchyButton size="large">Get started</SketchyButton>
        </Link>
      </div>
      <div style={paymentTrustStyles}>
        <div style={cardIconsStyles}>
          {/* Visa */}
          <svg
            width="38"
            height="24"
            viewBox="0 0 38 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <rect width="38" height="24" rx="4" fill="#1A1F71" />
            <path
              d="M15.5 16H13.2L14.7 8H17L15.5 16ZM11.6 8L9.4 13.6L9.1 12.1L8.2 9C8.2 9 8.1 8 6.8 8H3L3 8.2C3 8.2 4.5 8.5 6.2 9.5L8.2 16H10.5L14 8H11.6ZM33 16H35L33.3 8H31.4C30.3 8 30 8.8 30 8.8L26.5 16H28.8L29.3 14.7H32.1L33 16ZM30 13L31.3 9.6L32 13H30ZM25.4 10.4L25.7 8.3C25.7 8.3 24.4 8 23 8C21.5 8 18 8.7 18 11.5C18 14.1 21.6 14.1 21.6 15.5C21.6 16.9 18.4 16.5 17.2 15.6L16.9 17.8C16.9 17.8 18.2 18.3 20.1 18.3C22 18.3 24.5 17.3 24.5 14.7C24.5 12.1 20.9 11.8 20.9 10.7C20.9 9.6 23.4 9.8 25.4 10.4Z"
              fill="white"
            />
          </svg>
          {/* Mastercard */}
          <svg
            width="38"
            height="24"
            viewBox="0 0 38 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <rect width="38" height="24" rx="4" fill="#252525" />
            <circle cx="15" cy="12" r="7" fill="#EB001B" />
            <circle cx="23" cy="12" r="7" fill="#F79E1B" />
            <path
              d="M19 6.8C20.8 8.2 22 10.5 22 12C22 13.5 20.8 15.8 19 17.2C17.2 15.8 16 13.5 16 12C16 10.5 17.2 8.2 19 6.8Z"
              fill="#FF5F00"
            />
          </svg>
          {/* Amex */}
          <svg
            width="38"
            height="24"
            viewBox="0 0 38 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <rect width="38" height="24" rx="4" fill="#006FCF" />
            <path
              d="M7 12L9 8H11L13 12L11 16H9L7 12ZM14 8H16L17 10L18 8H20V16H18V11L17 13H17L16 11V16H14V8ZM21 8H26V10H23V11H26V13H23V14H26V16H21V8ZM27 8H29L30 10L31 8H33L31 12L33 16H31L30 14L29 16H27L29 12L27 8Z"
              fill="white"
            />
          </svg>
        </div>
        <div style={stripeBadgeStyles}>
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
          Secure payments by Stripe
        </div>
      </div>
    </section>
  )
}

function Footer(): ReactNode {
  return (
    <footer style={footerStyles}>
      <div style={footerLinksStyles}>
        <Link to="/privacy" style={footerLinkStyles}>
          Privacy Policy
        </Link>
        <Link to="/terms" style={footerLinkStyles}>
          Terms of Service
        </Link>
        <a href="mailto:support@mellia.app" style={footerLinkStyles}>
          Contact
        </a>
        <Link to="/login" style={footerLinkStyles}>
          Log in
        </Link>
        <Link to="/signup" style={footerLinkStyles}>
          Sign up
        </Link>
      </div>
      <p style={footerCopyrightStyles}>© {new Date().getFullYear()} Mellia · United Kingdom</p>
    </footer>
  )
}

// ============================================
// Main Component
// ============================================

export default function LandingPage(): ReactNode {
  return (
    <div style={pageStyles}>
      <Navigation />
      <Hero />
      <CardShowcaseSection />
      <CardCreationSection />
      <WhyThisWorksSection />
      <AnkiExportSection />
      <LanguagesSection />
      <PricingSection />
      <Footer />
    </div>
  )
}
