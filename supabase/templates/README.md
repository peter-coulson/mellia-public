# Supabase Email Templates

Custom email templates following Mellia's hand-drawn notebook aesthetic.

## Templates

| Template | File | Supabase Setting |
|----------|------|------------------|
| Sign-up confirmation | `confirm-signup.html` | Authentication → Email Templates → Confirm signup |
| Password reset | `reset-password.html` | Authentication → Email Templates → Reset password |

## Setup

1. Go to your Supabase project dashboard
2. Navigate to **Authentication** → **Email Templates**
3. Select the template type (e.g., "Confirm signup")
4. Copy the HTML from the corresponding file and paste into the "Body" field
5. Set the subject line:
   - Confirm signup: `Confirm your Mellia account`
   - Reset password: `Reset your Mellia password`

## Design Elements

These templates use:

- **Colors:** Warm cream background (#f2ebe0), off-white cards (#faf8f3), terracotta accent (#b85c38)
- **Typography:** Fraunces (headings), Nunito (body), Caveat (buttons) via Google Fonts
- **Layout:** Centered card with dashed borders, paper-like shadows
- **Fallbacks:** System fonts for email clients that don't support web fonts

## Template Variables

Supabase automatically replaces these:

- `{{ .ConfirmationURL }}` - The action URL (confirm email, reset password)
- `{{ .SiteURL }}` - Your site's base URL
- `{{ .Email }}` - User's email address (if needed)

## Testing

Use Supabase's "Send test email" feature to preview how templates render in different email clients.
