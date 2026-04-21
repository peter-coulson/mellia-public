/**
 * PrivacyPolicyPage - Privacy policy for Google OAuth compliance
 *
 * Public page accessible without authentication.
 * Uses readable content fonts with the paper background.
 */

import type { CSSProperties, ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { PaperBackground } from '@/components/background/PaperBackground'

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  minHeight: '100dvh',
  padding: '48px 24px',
  backgroundColor: 'var(--color-background)',
  position: 'relative',
}

const contentStyles: CSSProperties = {
  maxWidth: '720px',
  margin: '0 auto',
  position: 'relative',
  zIndex: 1,
}

const headerStyles: CSSProperties = {
  marginBottom: '32px',
}

const brandStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '2rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  textDecoration: 'none',
  display: 'inline-block',
  marginBottom: '16px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '2rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 8px',
}

const lastUpdatedStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
}

const sectionStyles: CSSProperties = {
  marginBottom: '32px',
}

const sectionTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.25rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 12px',
}

const paragraphStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  lineHeight: 1.7,
  color: 'var(--color-ink-secondary)',
  margin: '0 0 16px',
}

const listStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  lineHeight: 1.7,
  color: 'var(--color-ink-secondary)',
  margin: '0 0 16px',
  paddingLeft: '24px',
}

const listItemStyles: CSSProperties = {
  marginBottom: '8px',
}

const linkStyles: CSSProperties = {
  color: 'var(--color-accent)',
  textDecoration: 'none',
}

const footerStyles: CSSProperties = {
  marginTop: '48px',
  paddingTop: '24px',
  borderTop: '1px solid var(--color-border)',
}

// ============================================
// Component
// ============================================

export default function PrivacyPolicyPage(): ReactNode {
  return (
    <div style={containerStyles}>
      <PaperBackground />

      <div style={contentStyles}>
        <header style={headerStyles}>
          <Link to="/login" style={brandStyles}>
            Mellia
          </Link>
          <h1 style={titleStyles}>Privacy Policy</h1>
          <p style={lastUpdatedStyles}>Last updated: February 3, 2026</p>
        </header>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Introduction</h2>
          <p style={paragraphStyles}>
            Mellia ("we," "our," or "us") is a vocabulary flashcard application that helps you learn
            new languages through spaced repetition and AI-generated images. This Privacy Policy
            explains how we collect, use, disclose, and safeguard your information when you use our
            service.
          </p>
          <p style={paragraphStyles}>
            By using Mellia, you agree to the collection and use of information in accordance with
            this policy.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Information We Collect</h2>
          <p style={paragraphStyles}>
            We collect information that you provide directly to us and information collected
            automatically when you use our service.
          </p>

          <p style={{ ...paragraphStyles, fontWeight: 600 }}>Account Information</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>
              Email address (required for account creation and authentication)
            </li>
            <li style={listItemStyles}>
              Authentication data from Google Sign-In (if you choose this method)
            </li>
          </ul>

          <p style={{ ...paragraphStyles, fontWeight: 600 }}>Learning Data</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>Vocabulary words you add to your decks</li>
            <li style={listItemStyles}>Your review history and spaced repetition progress</li>
            <li style={listItemStyles}>Language preferences and settings</li>
          </ul>

          <p style={{ ...paragraphStyles, fontWeight: 600 }}>Automatically Collected Information</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>
              Usage data (how you interact with the application features)
            </li>
            <li style={listItemStyles}>Device and browser information for service optimization</li>
          </ul>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>How We Use Your Information</h2>
          <p style={paragraphStyles}>We use the information we collect to:</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>Provide, maintain, and improve Mellia's services</li>
            <li style={listItemStyles}>
              Create and manage your account and authenticate your identity
            </li>
            <li style={listItemStyles}>
              Generate personalized flashcards with AI-generated images and audio
            </li>
            <li style={listItemStyles}>
              Track your learning progress using our spaced repetition algorithm
            </li>
            <li style={listItemStyles}>Respond to your requests and provide customer support</li>
            <li style={listItemStyles}>
              Send important service-related communications (such as password resets)
            </li>
          </ul>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Third-Party Services</h2>
          <p style={paragraphStyles}>
            We use the following third-party services to provide Mellia:
          </p>
          <ul style={listStyles}>
            <li style={listItemStyles}>
              <strong>Stripe</strong> - Payment processing
            </li>
            <li style={listItemStyles}>
              <strong>Supabase</strong> - Authentication and user management
            </li>
            <li style={listItemStyles}>
              <strong>Google Sign-In</strong> - Optional authentication method
            </li>
            <li style={listItemStyles}>
              <strong>Runware</strong> - AI image generation for flashcards
            </li>
            <li style={listItemStyles}>
              <strong>ElevenLabs</strong> - Text-to-speech audio generation
            </li>
            <li style={listItemStyles}>
              <strong>Google Gemini</strong> - AI-powered definitions and examples
            </li>
            <li style={listItemStyles}>
              <strong>Cloudflare R2</strong> - Media file storage
            </li>
            <li style={listItemStyles}>
              <strong>Railway</strong> - Application hosting and database
            </li>
          </ul>
          <p style={paragraphStyles}>
            Each of these services has their own privacy policies governing their use of data. We
            only share the minimum information necessary for these services to function.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Data Storage and Security</h2>
          <p style={paragraphStyles}>
            Your data is stored securely using industry-standard encryption and security practices.
            We use PostgreSQL databases hosted on Railway with encrypted connections. Media files
            (images and audio) are stored on Cloudflare R2.
          </p>
          <p style={paragraphStyles}>
            While we implement appropriate security measures, no method of transmission over the
            Internet or electronic storage is 100% secure. We cannot guarantee absolute security.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Data Retention</h2>
          <p style={paragraphStyles}>
            We retain your account data and learning progress for as long as your account is active.
            If you delete your account, we will delete your personal data within 30 days, except
            where we are required to retain it for legal purposes.
          </p>
          <p style={paragraphStyles}>
            Some anonymized or aggregated data may be retained for analytical purposes.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Your Rights</h2>
          <p style={paragraphStyles}>You have the right to:</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>
              <strong>Access</strong> - Request a copy of the personal data we hold about you
            </li>
            <li style={listItemStyles}>
              <strong>Correction</strong> - Request correction of inaccurate personal data
            </li>
            <li style={listItemStyles}>
              <strong>Deletion</strong> - Request deletion of your account and associated data
            </li>
            <li style={listItemStyles}>
              <strong>Export</strong> - Request an export of your learning data
            </li>
          </ul>
          <p style={paragraphStyles}>
            To exercise any of these rights, please contact us at the email address below.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Children's Privacy</h2>
          <p style={paragraphStyles}>
            Mellia is not intended for children under 13 years of age. We do not knowingly collect
            personal information from children under 13. If you are a parent or guardian and believe
            your child has provided us with personal information, please contact us.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Changes to This Policy</h2>
          <p style={paragraphStyles}>
            We may update this Privacy Policy from time to time. We will notify you of any changes
            by posting the new Privacy Policy on this page and updating the "Last updated" date.
          </p>
          <p style={paragraphStyles}>
            You are advised to review this Privacy Policy periodically for any changes.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Contact Us</h2>
          <p style={paragraphStyles}>
            If you have questions about this Privacy Policy or your personal data, please contact us
            at:
          </p>
          <p style={paragraphStyles}>
            <strong>Email:</strong> support@mellia.app
          </p>
        </section>

        <footer style={footerStyles}>
          <p style={paragraphStyles}>
            <Link to="/terms" style={linkStyles}>
              Terms of Service
            </Link>
            {' · '}
            <Link to="/login" style={linkStyles}>
              Back to Login
            </Link>
          </p>
        </footer>
      </div>
    </div>
  )
}
