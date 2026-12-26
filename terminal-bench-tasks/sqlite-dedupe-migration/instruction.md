Our shop database at `/app/app.db` (SQLite) has duplicate customer accounts: the signup form never normalised emails, so the same person often exists as `Asha.3@gmail.com`, ` asha.3@gmail.com` and `ASHA.3@GMAIL.COM`. We want to add a unique index on email, which needs a clean-up first.

Write a Python 3 script at `/app/migrate.py` that migrates a database in place from schema version 1 to version 2:

```
python3 /app/migrate.py <path-to-db>
```

We will run it on production copies, not only on `/app/app.db`, so it must work from the rules below and not from this sample's data. Use only the standard library. You may test on `/app/app.db` as much as you like.

Tables (version 1, `PRAGMA user_version` is 0):
- `users(id, email, name, created_at)`: `email` and `created_at` may be NULL; `created_at` is an ISO-8601 UTC string like `2025-03-07T10:15:00Z`.
- `orders(id, user_id, total_cents, placed_at)`
- `addresses(id, user_id, line)`

Rules:
1. A user's normalised email is the email with leading and trailing whitespace removed, then lower-cased. Users whose normalised emails are equal are the same person. Users with a NULL email are never merged and are left exactly as they are.
2. For each group of the same person, keep the user with the smallest `id`. Set its `email` to the normalised email, its `name` to the first non-empty `name` in the group by ascending `id` (keep its own name if none is non-empty), and its `created_at` to the earliest non-NULL `created_at` in the group (NULL if all are NULL). Users that are alone in their group still get their email normalised.
3. Move every order and address of the other users in the group to the kept user, then delete the other users. Never delete, add or change any other order data. Orders whose `user_id` matches no user stay as they are.
4. After merging, if a user has several addresses with exactly the same `line`, keep only the one with the smallest address `id`.
5. Create a unique index named `users_email_unique` on `users(email)` and set `PRAGMA user_version = 2`.
6. Make the migration all-or-nothing: if it fails part way, the database must be left as it was. Running the script on a database that is already at version 2 must change nothing and exit 0.
