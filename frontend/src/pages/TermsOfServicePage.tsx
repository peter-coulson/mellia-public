/**
 * TermsOfServicePage - Terms of service for Google OAuth compliance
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

export default function TermsOfServicePage(): ReactNode {
  return (
    <div style={containerStyles}>
      <PaperBackground />

      <div style={contentStyles}>
        <header style={headerStyles}>
          <Link to="/login" style={brandStyles}>
            Mellia
          </Link>
          <h1 style={titleStyles}>Terms of Service</h1>
          <p style={lastUpdatedStyles}>Last updated: February 3, 2026</p>
        </header>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Agreement to Terms</h2>
          <p style={paragraphStyles}>
            By accessing or using Mellia ("the Service"), you agree to be bound by these Terms of
            Service ("Terms"). If you do not agree to these Terms, please do not use the Service.
          </p>
          <p style={paragraphStyles}>
            We may modify these Terms at any time. Your continued use of the Service after any
            changes constitutes your acceptance of the new Terms.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Description of Service</h2>
          <p style={paragraphStyles}>
            Mellia is a vocabulary learning application that uses spaced repetition and AI-generated
            content to help you learn new languages. The Service includes:
          </p>
          <ul style={listStyles}>
            <li style={listItemStyles}>Vocabulary flashcard creation and management</li>
            <li style={listItemStyles}>AI-generated images and audio for flashcards</li>
            <li style={listItemStyles}>Spaced repetition review system</li>
            <li style={listItemStyles}>Progress tracking and statistics</li>
          </ul>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Account Registration</h2>
          <p style={paragraphStyles}>
            To use certain features of the Service, you must create an account. You agree to:
          </p>
          <ul style={listStyles}>
            <li style={listItemStyles}>Provide accurate and complete registration information</li>
            <li style={listItemStyles}>Maintain the security of your account credentials</li>
            <li style={listItemStyles}>
              Notify us immediately of any unauthorized access to your account
            </li>
            <li style={listItemStyles}>
              Accept responsibility for all activities that occur under your account
            </li>
          </ul>
          <p style={paragraphStyles}>
            You must be at least 13 years old to create an account and use the Service.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Acceptable Use</h2>
          <p style={paragraphStyles}>You agree not to use the Service to:</p>
          <ul style={listStyles}>
            <li style={listItemStyles}>
              Violate any applicable laws, regulations, or third-party rights
            </li>
            <li style={listItemStyles}>
              Upload or transmit malicious code, viruses, or harmful content
            </li>
            <li style={listItemStyles}>
              Attempt to gain unauthorized access to the Service or its systems
            </li>
            <li style={listItemStyles}>
              Interfere with or disrupt the Service or servers/networks connected to it
            </li>
            <li style={listItemStyles}>
              Use automated systems or bots to access the Service without permission
            </li>
            <li style={listItemStyles}>
              Create content that is offensive, illegal, or infringes on others' rights
            </li>
          </ul>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>User Content</h2>
          <p style={paragraphStyles}>
            You retain ownership of any content you create within the Service (such as custom
            vocabulary lists and notes). By using the Service, you grant us a limited license to
            store, display, and process your content solely for the purpose of providing the
            Service.
          </p>
          <p style={paragraphStyles}>
            AI-generated content (images, definitions, audio) created through the Service is subject
            to the terms of our third-party providers. You may use AI-generated content for personal
            learning purposes within the application.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Intellectual Property</h2>
          <p style={paragraphStyles}>
            The Service and its original content, features, and functionality are owned by Mellia
            and are protected by international copyright, trademark, and other intellectual property
            laws.
          </p>
          <p style={paragraphStyles}>
            Dictionary data, word definitions, and linguistic content may be sourced from third
            parties and are subject to their respective licenses.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Third-Party Services</h2>
          <p style={paragraphStyles}>
            The Service integrates with third-party services including Google Sign-In, AI providers,
            and cloud hosting services. Your use of these services is subject to their respective
            terms and privacy policies.
          </p>
          <p style={paragraphStyles}>
            We are not responsible for the availability, accuracy, or content of third-party
            services.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Service Availability</h2>
          <p style={paragraphStyles}>
            We strive to keep the Service available and functioning properly, but we do not
            guarantee uninterrupted or error-free operation. We may:
          </p>
          <ul style={listStyles}>
            <li style={listItemStyles}>Modify, suspend, or discontinue features at any time</li>
            <li style={listItemStyles}>Perform maintenance that may temporarily affect access</li>
            <li style={listItemStyles}>
              Experience outages due to circumstances beyond our control
            </li>
          </ul>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Disclaimer of Warranties</h2>
          <p style={paragraphStyles}>
            THE SERVICE IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND,
            EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO IMPLIED WARRANTIES OF
            MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT.
          </p>
          <p style={paragraphStyles}>
            We do not warrant that the Service will meet your specific requirements, that the
            results obtained from using the Service will be accurate or reliable, or that any errors
            in the Service will be corrected.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Limitation of Liability</h2>
          <p style={paragraphStyles}>
            TO THE MAXIMUM EXTENT PERMITTED BY LAW, MELLIA SHALL NOT BE LIABLE FOR ANY INDIRECT,
            INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, OR ANY LOSS OF PROFITS OR
            REVENUES, WHETHER INCURRED DIRECTLY OR INDIRECTLY, OR ANY LOSS OF DATA, USE, GOODWILL,
            OR OTHER INTANGIBLE LOSSES.
          </p>
          <p style={paragraphStyles}>
            Our total liability for any claims under these Terms shall not exceed the amount you
            paid us, if any, for the Service during the twelve months prior to the claim.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Indemnification</h2>
          <p style={paragraphStyles}>
            You agree to indemnify and hold harmless Mellia and its officers, directors, employees,
            and agents from any claims, damages, losses, liabilities, costs, or expenses arising
            from your use of the Service or violation of these Terms.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Subscription and Payments</h2>
          <p style={paragraphStyles}>
            Mellia offers paid subscription plans billed monthly or annually. By subscribing, you
            authorize us to charge your payment method on a recurring basis until you cancel.
            Subscription fees are charged in advance at the beginning of each billing period.
          </p>
          <p style={paragraphStyles}>
            We use Stripe to process payments. Your payment information is handled securely by
            Stripe and is subject to their{' '}
            <a
              href="https://stripe.com/privacy"
              style={linkStyles}
              target="_blank"
              rel="noopener noreferrer"
            >
              Privacy Policy
            </a>
            .
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Refunds and Cancellations</h2>
          <p style={paragraphStyles}>
            You may cancel your subscription at any time by contacting us at{' '}
            <a href="mailto:support@mellia.app" style={linkStyles}>
              support@mellia.app
            </a>
            .
          </p>
          <p style={paragraphStyles}>
            If you cancel within 7 days of your initial subscription purchase, you are eligible for
            a full refund. After 7 days, no refunds will be issued, but you will retain access to
            the Service until the end of your current billing period.
          </p>
          <p style={paragraphStyles}>
            Annual subscriptions are eligible for a full refund within 7 days of the initial
            purchase or renewal. No partial refunds are provided for unused portions of annual
            subscriptions.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Account Termination</h2>
          <p style={paragraphStyles}>
            You may delete your account at any time through the Service settings. We may suspend or
            terminate your account if you violate these Terms or engage in conduct that we determine
            is harmful to other users or the Service.
          </p>
          <p style={paragraphStyles}>
            Upon termination, your right to use the Service will immediately cease. Provisions of
            these Terms that by their nature should survive termination will survive.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Governing Law</h2>
          <p style={paragraphStyles}>
            These Terms shall be governed by and construed in accordance with applicable laws,
            without regard to conflict of law principles.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Dispute Resolution</h2>
          <p style={paragraphStyles}>
            Any disputes arising out of or relating to these Terms or the Service will first be
            attempted to be resolved through good-faith negotiation. If a dispute cannot be resolved
            through negotiation, it shall be resolved through binding arbitration or in the courts
            of competent jurisdiction.
          </p>
        </section>

        <section style={sectionStyles}>
          <h2 style={sectionTitleStyles}>Contact Information</h2>
          <p style={paragraphStyles}>
            If you have any questions about these Terms, please contact us at:
          </p>
          <p style={paragraphStyles}>
            <strong>Email:</strong> support@mellia.app
          </p>
        </section>

        <footer style={footerStyles}>
          <p style={paragraphStyles}>
            <Link to="/privacy" style={linkStyles}>
              Privacy Policy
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
