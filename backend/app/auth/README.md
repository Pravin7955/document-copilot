# Supabase Auth setup

This guide configures email sign-up, email confirmation, frontend redirects, and an optional domain restriction for Document Copilot.

## Configure Supabase Auth

In the Supabase Dashboard, open **Authentication → Sign In / Providers → Email** and:

1. Enable new user sign-ups.
2. Enable email confirmation.

Then open **Authentication → URL Configuration**:

1. Set **Site URL** to the deployed frontend origin, such as `https://your-frontend.up.railway.app`.
2. Add the local and deployed frontend origins to **Redirect URLs**:

   ```text
   http://localhost:5173/**
   https://your-frontend.up.railway.app/**
   ```

Replace the deployed example with the actual frontend URL. The frontend uses its current origin as the email confirmation redirect, so each origin must be allowlisted.

For production email delivery, configure custom SMTP under **Authentication → SMTP Settings**. Supabase's default email service is intended for testing and has delivery restrictions.

## Configure the allowed email domain

The backend setting `ALLOWED_EMAIL_DOMAIN` is optional. Set it in `backend/.env` and in the deployed backend service's environment to restrict protected API access:

```env
ALLOWED_EMAIL_DOMAIN=driftwood.com
```

The value is a single domain without `@`. Domain matching is case-insensitive and exact; `user@driftwood.com` is allowed, while subdomains such as `user@research.driftwood.com` are not. Leave the setting blank or unset to allow any confirmed email domain.

The backend checks this setting independently on protected API requests. To reject disallowed users before Supabase creates their accounts, also configure the Before User Created hook below with the same domain.

### Create the hook function

In the Supabase Dashboard, open **SQL Editor** and run this function for the `driftwood.com` example:

```sql
create or replace function public.hook_allow_driftwood_signup(event jsonb)
returns jsonb
language plpgsql
as $$
declare
  signup_email text := lower(coalesce(event->'user'->>'email', ''));
begin
  if signup_email !~ '^[^@]+@driftwood[.]com$' then
    return jsonb_build_object(
      'error',
      jsonb_build_object(
        'http_code', 403,
        'message', 'Sign up with a @driftwood.com email address.'
      )
    );
  end if;

  return '{}'::jsonb;
end;
$$;

grant execute on function public.hook_allow_driftwood_signup(jsonb)
  to supabase_auth_admin;

revoke execute on function public.hook_allow_driftwood_signup(jsonb)
  from authenticated, anon, public;
```

If the allowed domain changes, update both the SQL regular expression and rejection message to match `ALLOWED_EMAIL_DOMAIN`.

### Enable the hook

1. Open **Authentication → Hooks**.
2. Enable **Before User Created**.
3. Select the Postgres function `public.hook_allow_driftwood_signup` and save.

The function returns `{}` for an allowed email and an error response for a rejected email. If `ALLOWED_EMAIL_DOMAIN` is blank, disable this domain-specific hook too; otherwise the hook and backend would apply different rules.

## Verify the setup

1. Sign up with an address at the configured domain. Supabase should send a confirmation email.
2. Try an address at another domain. The hook should reject it before account creation.
3. Confirm the allowed account's email, sign in, and verify that protected API access works.

If confirmation emails do not arrive, check the SMTP configuration and Supabase Auth logs.
