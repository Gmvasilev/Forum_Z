# Forum Z frontend: "Halo" design handoff

This folder is everything needed to build the frontend:

| What | Where |
|---|---|
| Styles (tokens + components) | [`app/static/css/style.css`](../../app/static/css/style.css) |
| Mockup screenshots (every page and key state) | [`mockups/`](mockups/) |
| This spec: routes, API calls, permissions, states | this file |

The interactive mockups also live on a private claude.ai canvas (owner only):
https://claude.ai/artifact/LXZqQMV48c7932u2FhEfKT

> **The mockups use fake data.** Usernames, counts and dates are placeholders. The topic page
> has a dashed **"MOCKUP · VIEW AS"** bar and the error page has a dashed **"MOCKUP · PREVIEW"**
> bar. Those only switch the mockup between states: **do not build them.**

---

## 1. How to build it

The repo already has the skeleton: Jinja templates in `app/templates/`, empty web routers in
`app/routers/web/` (commented out in `app/main.py`), and `base.html` already links `style.css`.

- **Pages are server-rendered.** Each web router calls the **services** directly (same as the API
  routers do) and renders a template. Don't call our own `/api` over HTTP from Python.
  Keep the layering from `CLAUDE.md`: web router → service → repository.
- **Clickable parts that shouldn't reload the page use small JS files** in `app/static/js/`
  calling `/api/...` with `fetch`. The auth cookies are sent automatically (same origin), and
  `authenticate` refreshes an expired access token by itself. Errors come back as JSON with a
  `detail` message: show it inline.
- **Plain HTML forms are fine** for login, register, new/edit topic and account, if you prefer
  them over `fetch`. Either way, show the backend's error message next to the form.
- **Styling:** use the classes in `style.css` (cheat sheet in section 5). Only write new CSS
  for things the sheet doesn't cover, and use its CSS variables (`var(--accent)` etc.).
- **Icons:** inline stroke SVGs, `viewBox="0 0 24 24"`, `class="icon"`. No emoji, no icon font.
- **Build one feature at a time, one PR each** (order in section 4).

### Suggested web routes

| Page | Route | Who | Mockup |
|---|---|---|---|
| Login | `/login` | guests only | `01-login.png` |
| Register | `/register` | guests only | `02-register.png` |
| Home (all topics) | `/` | logged in | `03-home.png`, `04-home-filtered-account-menu.png` |
| Topic | `/topics/{id}` | logged in | `05`–`08` |
| New topic | `/topics/new` | logged in | `09-new-topic.png` |
| Edit topic | `/topics/{id}/edit` | topic author | `10-edit-topic.png` |
| Invitations | `/invitations` | logged in | `11-invitations.png`, `12-invitations-empty.png` |
| My account | `/account` | logged in | `13-account.png`, `14-account-errors-and-deactivate.png` |
| Top users | `/top-users` | anyone | `16-top-users.png` |
| Admin: users | `/admin/users` | admins | `15-admin-users.png` |
| Error | (rendered on errors) | anyone | `17-error-404.png`, `18-error-403.png`, `19-error-503.png` |

Guests opening a logged-in page → redirect to `/login`. Logged-in users opening `/login` or
`/register` → redirect to `/`. This mirrors `require_auth` / `require_guest`.

---

## 2. Shared layout

### Header (every logged-in page)

```
[Z Forum Z]  Board  Top users  Invitations [3]  Admin*        [Search]  [+ New topic]  [ni ▾]
```

- **Board** → `/`, **Top users** → `/top-users`, **Invitations** → `/invitations`.
- The active link gets `.nav__link.is-active` (blue underline).
- **Invitations badge** = `total` from `GET /api/users/me/invitations?limit=1`. Hide it at 0.
- **Admin** link only when the JWT role is `"admin"`.
- **Search** box only on Home (it filters the list). It shows a `/` shortcut hint; the shortcut is optional.
- **+ New topic** is hidden on the New/Edit topic pages.
- **Avatar** = first two letters of the username. Clicking it opens the account menu
  (`04-home-filtered-account-menu.png`): username + email, **My account**, **Invitations**,
  **Log out** (`DELETE /api/sessions/current`, then go to `/login`).

```html
<header class="site-header">
  <div class="site-header__inner">
    <a class="logo" href="/"><span class="logo__mark">Z</span>Forum Z</a>
    <nav class="nav">
      <a class="nav__link is-active" href="/">Board</a>
      <a class="nav__link" href="/top-users">Top users</a>
      <a class="nav__link" href="/invitations">Invitations <span class="count">3</span></a>
    </nav>
    <span class="site-header__spacer"></span>
    <div class="site-header__actions">
      <a class="btn btn--primary btn--header" href="/topics/new">…icon… New topic</a>
      <div class="menu-wrap">
        <button class="avatar avatar--header" aria-haspopup="menu" aria-expanded="false">ni</button>
        <div class="menu" role="menu" hidden>…</div>
      </div>
    </div>
  </div>
</header>
```

### Common rules

- **Relative times** ("15m ago", "5h ago", "3d ago") come from `created_at`.
- **Blocked users** (`is_blocked`) can read but can't create topics, reply, edit, change
  visibility or pick a best reply (`require_not_blocked`). They can still delete their own topics.
  Hide those buttons for them, or show the 403 message if they try.
- **Error responses:** 401 → go to `/login`. Full-page 403 / 404 / 503 → error page.
  Errors from a form or button (403, 409, 422…) → show `detail` inline next to it.
- **Loading:** buttons get `.is-loading` plus a `<span class="spinner">` while a request runs,
  and their label changes ("Saving", "Posting", "Inviting").

---

## 3. Pages

Response shapes come from `app/models/`. Validation limits are the backend's: enforce them in the
form too, with counters where the mockup shows them.

### Login: `01-login.png`
- Fields: username, password (eye button toggles visibility).
- **Log in** → `POST /api/sessions` `{username, password}`. It sets the cookies → go to `/`.
- Error 401: "Invalid username or password" under the form.
- Stats at the bottom: `GET /api/` → `cnt_topics`, `cnt_users`.
- "New here? Create account" → `/register`.

### Register: `02-register.png`
- Fields and limits (`UserIn`): first name and last name 2–32 · username 2–16 (counter
  "9 / 16") · email 6–254 · password min 8 · confirm password.
- **Confirm password is checked in the frontend only** (there's a TODO for it in the backend).
  Show a check mark when they match and an error when they don't.
- **Create account** → `POST /api/users`. Then log in or send to `/login`.
- 409: the backend says "Username or email already taken." The mockup shows a username-only
  message: use the backend's text, since it doesn't say which field.

### Home: `03-home.png`, `04-home-filtered-account-menu.png`
- `GET /api/topics` with `search`, `category_id`, `sort_by`, `sort_order=desc`, `page`, `limit=10`
  → `Page[TopicListItem]` = `{items, total, page, limit}`.
- **Latest / Most replies** toggle → `sort_by=created_at` / `sort_by=reply_count`.
- **Category chips:** All (no filter) · General Discussion (`category_id=1`) · Issues (`2`).
  There is **no categories endpoint**: these ids come from `db_seed_script.sql` and stay hardcoded.
- **Search box** → `search=`.
- Keep the filters in the URL query (`/?category_id=2&sort_by=reply_count&page=3`) so pages and
  links remember them.
- **Row:** category, then LOCKED / PRIVATE badges · title (→ `/topics/{id}`) · "by author" ·
  "N replies · Started X ago".
- **Pagination:** "2,897 TOPICS · PAGE 1 / 290". Pages = `ceil(total / limit)`, showing
  1 2 3 … last, plus a next arrow.
- The skeleton row is the loading state (only if pages load with JS).
- **Empty result** (filter or search finds nothing): use `.empty-state`. It isn't in the
  mockups; use the same look as the empty invitations page.

### Topic: `05-topic-as-author.png`, `06-topic-as-admin-manage-invites.png`, `07-topic-as-invitee-locked.png`, `08-topic-left.png`
Data:
- `GET /api/topics/{id}` → `TopicDetail` (title, content, author, category, is_locked,
  is_private, reply_count, created_at, best_reply_id).
- `GET /api/topics/{id}/replies` → flat `ReplyResponse` list, oldest first. Each has `likes` and
  `dislikes`. Replies are **one level only**; there is no nesting.
- A private topic you can't see → 404 → error page.

Layout:
- Badges: **SOLVED** (when `best_reply_id` is set) · category · PUBLIC/PRIVATE · LOCKED.
- Opening post is `#1` with an AUTHOR badge. Replies are numbered `#2`, `#3`, … in order.
- A **best reply box** above the replies quotes the best reply, with a JUMP link to `#p{n}`.
- **Reply form** at the bottom (content 2–8192, counter). Hidden when locked; show the locked
  notice instead (`07`).

Actions and who sees them:

| Action | Author | Admin | Others | Call |
|---|---|---|---|---|
| Post reply | ✓ | ✓ | ✓ (with access) | `POST /api/topics/{id}/replies` `{content}` |
| Edit own reply (inline textarea) | own | own | own | `PATCH /api/replies/{id}` `{content}` |
| Delete reply | own | **any** | own | `DELETE /api/replies/{id}` |
| Like / dislike | ✓ | ✓ | ✓ | `PUT /api/replies/{id}/reactions` `{reaction_type: "like"\|"dislike"}` · click again to remove: `DELETE` same URL |
| Mark / unmark best reply | ✓ | | | `PUT /api/topics/{id}/best-reply` `{reply_id}` · `DELETE` same URL |
| Edit topic | ✓ | | | → `/topics/{id}/edit` |
| Make private / public | ✓ | | | `PUT /api/topics/{id}/visibility` `{is_private}` |
| Manage invites (private only) | ✓ | ✓ | | see below |
| Delete topic (with confirm) | ✓ | ✓ | | `DELETE /api/topics/{id}` → go to `/` |
| Lock / unlock | | ✓ | | `PUT /api/topics/{id}/lock` `{is_locked}` |
| Leave topic (with confirm) | | | invitee | `PUT /api/topics/{id}/invitations/me` `{status: "declined"}` → show `08` |

- **Sidebar groups:** "YOUR TOPIC" (author), "MODERATION" (admin), "PRIVATE TOPIC" + Leave
  (an invitee of a private topic). Compare the user's `user_id` with `topic.author.user_id`; the
  admin flag comes from the JWT role.
- **No reactions on locked topics, and not on your own reply**: the backend refuses both
  (`reactions_service._ensure_can_react`). Show the counts but make the buttons inactive
  (`aria-disabled="true"`) with a tooltip.
- **My reaction highlight:** `.act.is-on` on the button I chose. `ReplyResponse` doesn't say
  which one I chose; only `GET /api/replies/{id}/reactions` → `current_user_reaction` does.
  That's one call per reply: fine for now, or add the field to the replies endpoint later.
- Edit and delete of replies still work on locked topics (the backend only blocks new replies).
- The **reading timeline** in the sidebar ("#4 / 9 posts read") is **decoration only**: nothing
  tracks reading. Either drop it or make it follow the scroll position.

**Manage invites dialog** (`06`): author or admin, private topics only.
- List: `GET /api/topics/{id}/invitations?limit=100` → `Page[InvitationResponse]`
  (`user`, `status` pending/accepted/declined, `answered_at`).
- **Invite** by username → `POST /api/topics/{id}/invitations` `{username}`.
  - 409 "… already has a pending/accepted invitation" → show under the input.
  - The author can't invite themselves; invites to public topics are refused. Show the message.
  - Unknown username → 404 "User … does not exist." Show it under the input, not the error page.
  - Re-inviting someone who **declined** sets them back to pending ("Invite again" button).
- **Remove (×)** → `DELETE /api/topics/{id}/invitations?user_id={user_id}`.

### New topic: `09-new-topic.png`
- Category radio cards (ids 1 and 2, hardcoded) · title 16–128 · content 32–8192, with counters
  and errors (the mockup shows the "too short" error state) · **Private topic** switch with
  helper text.
- **Create topic** → `POST /api/topics` `{title, content, category_id, is_private}` → go to the new topic.

### Edit topic: `10-edit-topic.png`
- Same form, filled in. **No privacy switch**: privacy is changed from the topic page
  (the note on the form says so).
- **Save changes** → `PATCH /api/topics/{id}` with only the changed fields of `{title, content, category_id}`.
- Cancel / Back → the topic. Only the author (not blocked) may edit; anyone else gets a 403.

### Invitations: `11-invitations.png`, `12-invitations-empty.png`
- `GET /api/users/me/invitations` → `Page[MyInvitation]` (`topic_id`, `topic_title`, `author`),
  pending only. "PENDING N" = `total`. Page through it if `total > limit`.
- **Accept** → `PUT /api/topics/{topic_id}/invitations/me` `{status: "accepted"}`. While it runs
  the row shows a spinner; then an ACCEPTED tag and an "Open topic →" link.
- **Decline** → first an inline red confirm ("You won't be able to accept it later unless
  {author} invites you again"), then `{status: "declined"}` and the row disappears.
- When nothing is pending, show the empty state.
- Update the header badge after each answer.

### My account: `13-account.png`, `14-account-errors-and-deactivate.png`
- `GET /api/users/me` → `UserFullOut`. Profile card: full name, role badge, @username · email,
  "MEMBER SINCE {month year}".
- Form: first name, last name, email (username is read-only: it can't change), new password +
  confirm (checked in the frontend), **current password (required)**.
- **Save changes** → `PATCH /api/users/me` with `current_password` plus only the changed fields
  (`first_name`, `last_name`, `email`, `new_password`). At least one change is required.
  - Wrong current password → 401 "Invalid username or password" under that field (`14`).
  - Email taken → 409, shown under the email field.
  - Success → "✓ Changes saved".
- **Deactivate account** → inline confirm → `DELETE /api/users/me` (it clears the cookies) → `/login`.

### Top users: `16-top-users.png`
- `GET /api/users/top` → up to 10 × `UserRatingOut` (`username`, `rating`). Public: no login needed.
- Ranks 1–3 get the blue podium style. Bar width = `rating / top rating`. Highlight my own row
  ("YOU") when logged in.
- The info card explains the formula from `users_service._calculate_rating`:
  share of likes × √(likes + dislikes).

### Admin: users: `15-admin-users.png`
- `GET /api/users?username=…` (or `email=`, `first_name=`, `last_name=`). The segmented control
  picks which field the search box fills. Returns a plain list (no paging).
- Columns: user (avatar, username, joined) · name + email · role · status · access.
- **Role** User/Admin toggle → `PUT /api/users/{username}/role` `{role}`.
- **Block / Unblock** → `PUT /api/users/{username}/access` `{is_blocked}`. Blocked rows are faded.
- The header shows "8 USERS · 1 BLOCKED".
- **Your own row is read-only** (no role toggle, no block button). This is a frontend rule only:
  the backend doesn't stop an admin demoting or blocking themselves.

### Error page: `17-error-404.png`, `18-error-403.png`, `19-error-503.png`
- **404** `RefferenceNotFoundError`: also what a private topic you can't see returns.
- **403** `AuthorizationError`.
- **503** `DatabaseUnavailableError`: red icon, a **Try again** button (reloads the page) plus Back to board.
- Wire it through the existing exception handler: HTML requests get the template, `/api` keeps JSON.

---

## 4. Build order (one PR each)

1. Base layout: header, account menu, logout, error page, mount the web routers.
2. Login + register.
3. Home: list, search, category, sort, pagination.
4. Topic: detail, replies, post/edit/delete reply, reactions, best reply.
5. New topic + edit topic.
6. Topic owner/admin tools: visibility, lock, delete, manage invites, leave.
7. Invitations page + header badge.
8. My account.
9. Top users.
10. Admin: users.

---

## 5. `style.css` cheat sheet

| Area | Classes |
|---|---|
| Page shells | `.page` + `.page--home` / `--topic` / `--form` / `--account` / `--board` / `--wide` · `.page-title` · `.page-sub` · `.page-head` · `.back-link` |
| Header | `.site-header` `.site-header__inner` `.logo` `.logo__mark` `.nav` `.nav__link(.is-active)` `.count` `.search` `.menu-wrap` `.menu` `.menu__head` `.menu__item(--first, --danger)` |
| Avatar | `.avatar` + `--sm` / `--md` / `--header` / `--lg` |
| Buttons | `.btn` + `--primary` / `--ghost` / `--danger` / `--danger-outline` / `--plain` · sizes `--sm` / `--xs` / `--block` / `--header` / `--icon` · `.is-loading` + `.spinner` |
| Text actions | `.act` `.act--danger` `.act--best` `.act.is-on` `[aria-disabled]` |
| Forms | `.form-stack` `.form-row` `.field__top` `.field__label` `.field__counter(.is-over)` `.field__hint` `.field__error` `.field__ok` `.input(.is-invalid, --readonly)` `.input__trail` `.textarea(--reply, --edit, .is-invalid)` `.radio-cards` `.radio-card` `.radio-card__dot` `.switch-row` `.switch` `.switch__track` `.form-footer` `.form-footer__note` |
| Toggles and tags | `.chips` `.chip(.is-active)` `.seg` `.seg__btn(.is-active)` `.seg--sm` `.badge` + `--soft` / `--accent` / `--danger` / `--admin` · `.pill` + `--dot` / `--accent` / `--danger` |
| Home | `.home-head` `.topic-list` `.topic-row` `.topic-row__inner` `__top` `__cat` `__title` `__by` `__meta` · `.skeleton` `.skeleton__bar` · `.pagination` `.page-btn(.is-current)` `.page-gap` |
| Topic | `.topic-layout` `.topic-main` `.topic-aside` `.crumbs` `.topic-badges` `.topic-title` `.topic-meta` `.post(--op, .is-pending)` `.post__head` `__author` `__when` `__num` `__body` `__actions` `__edit-actions` `.best-reply` (+ `__head` `__label` `__from` `__jump`) `.replies-head` `.reply-form` `.reply-form__foot` `.timeline` `.aside-group` `__label` `__actions` |
| Feedback | `.card` `.notice(--locked, --compact)` `.confirm` `.confirm__actions` `.empty-state` (+ `__icon`) `.overlay` `.dialog` (+ `__head` `__title` `__sub`) |
| Lists | `.list-label` `.person` `.person__info` `.invite` (+ `__icon` `__title` `__by` `__actions`) `.user-grid(--head)` `.user-row(.is-blocked)` `__who` `__email` `__access` `.rank-grid(--head)` `.rank-row(.is-me, .is-podium)` `.rank(--podium)` `.bar` `.bar__fill` `.rating` |
| Account | `.profile-card` (+ `__name` `__sub` `__since`) `.settings-section(--danger)` `__desc` `.settings-actions` |
| Auth | `.auth` `.auth__card(--wide)` `.auth__title` `.auth__switch` `.auth__stats` `.auth__stat` |
| Error | `.error-page(--down)` `__icon` `__code` `__title` `__text` `__actions` |
| Helpers | `.mono` (uppercase mono label) `.muted` `.soft` `.text-danger` `.sr-only` `.icon(--sm, --lg)` |

Colours, fonts, radii and widths are CSS variables at the top of `style.css`. Fonts (Manrope
for headings, Inter for text, JetBrains Mono for labels) load from Google Fonts via `@import`.
