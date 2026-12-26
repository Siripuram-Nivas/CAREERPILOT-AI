# Frontend ↔ Backend API Integration (Phase 5)

Base URL: `VITE_API_BASE_URL` (default `http://localhost:8000`). All calls go
through `src/services/api/client.ts`; per-domain functions live in
`src/services/api/*Api.ts`. Full contract audit: `PHASE_5_FRONTEND_ASSESSMENT.md`.

## Envelope & errors

Backend success: `{success:true, data}` (AI Lab/Coach return raw objects —
client passes them through). Errors: `{success:false, error:{code,message,
details?}}` → thrown as `ApiError{status,code,message,details}` and rendered
via `ErrorState`/inline alerts. `422` details list field errors; `409`
duplicate email is special-cased on Register; `429` rate limiting surfaces
its message directly.

## Authentication flow (as implemented)

1. Register/login → `data{access_token, refresh_token, expires_in=15,
   refresh_expires_in=7, user}`. Access token → React state (memory).
   Refresh token → `sessionStorage` (`cp_refresh_token`).
2. Every authenticated request sends `Authorization: Bearer <access>`.
3. On `401`: single-flight `POST /auth/refresh` (rotation: server marks the
   old token rotated and issues a new pair), then **one** retry. If refresh
   fails (expired/reused/invalid), session is cleared and the user is sent
   to login — no loops. Reuse detection (server-side) revokes all sessions.
4. Logout calls `POST /auth/logout` (revokes access version + all refresh
   tokens), then clears memory + sessionStorage regardless of outcome.
5. Reload: if a refresh token exists in sessionStorage, one exchange
   restores the session; otherwise the user starts logged out.

### Security implication (documented, backend contract unchanged)

The backend returns refresh tokens in response bodies rather than HttpOnly
cookies, so **any XSS could read the sessionStorage refresh token**. Mitigations
in place: no `dangerouslySetInnerHTML`/unsafe HTML anywhere, tokens never
logged, access token never persisted, refresh token tab-scoped
(sessionStorage, not localStorage) and rotated on every use, server-side
reuse detection + 15-minute access lifetime. The clean fix is a future
backend change to HttpOnly/Secure/SameSite refresh cookies; the client would
then drop sessionStorage. This phase deliberately does not silently change
backend auth contracts.

## Per-domain integration notes

- **Profile:** `PATCH /profile` with only supported fields; unknown/identity
  fields are never sent (`email` display-only). Completion from
  `/profile/completion`.
- **Recommendations:** scores rendered verbatim; `score_breakdown` bars use
  backend `score` + `weight_used`; evidence traces from `matched_details`.
- **Skill gaps:** levels rendered as returned (`unknown` visually distinct);
  ordering uses backend `priority_score`.
- **Roadmap:** task toggle calls backend PATCH (backend is authority);
  blocked tasks are labelled and the backend response decides final state.
  Schedule from `data.schedule`; reschedule via `POST /{id}/schedule`.
- **Assessments:** questions endpoint is answer-free; answers selected in UI
  are sent to `/submit` for server scoring; result page separates observed
  score / estimated mastery / confirmed proficiency exactly as returned.
- **Analytics:** all five endpoints read-only; `insufficient_data` flags drive
  empty-state copy; no client-side aggregation beyond chart shaping.
- **AI Coach:** composed from `/analyze` + `/skill-gaps` (no `/chat` exists);
  `sources: []` is displayed honestly ("no external sources returned").
- **AI Lab:** BFS/A*/Bayesian/Plan/Classifier execute live backend code.
  Minimax displays the backend's placeholder response verbatim (best_move
  null). Inference (Module V) has no endpoint → explicit unavailable panel.
  Knowledge (Module VI) renders live careers/skills APIs.

## Environment

```env
# frontend/.env.local
VITE_API_BASE_URL=http://localhost:8000
```

Backend CORS already allows `localhost:5173` (Vite dev) with Authorization.
Production preview (`npm run build` + `npm run preview`) serves on 4173 —
point a reverse proxy or keep the backend CORS list updated for that origin
if you deploy the preview build behind a different host.
