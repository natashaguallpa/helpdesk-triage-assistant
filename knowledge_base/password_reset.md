# Password Reset / Account Lockout
category: account
keywords: password, reset, locked, lockout, login, log in, sign in, credentials, mfa, 2fa, duo, authentication, account

## Symptoms
- User cannot log in or sees "account locked"
- Multi-factor (MFA/Duo) prompt not arriving

## Fix steps
1. Verify the user's identity following the identity verification policy.
2. Direct the user to the self-service password reset portal.
3. If locked out, wait 15 minutes or unlock the account in the admin console.
4. For MFA issues, confirm the registered device and re-send the push or offer a bypass code per policy.

## Escalate when
- Account shows signs of compromise (unknown logins, password changed without the user) -> Security Team
