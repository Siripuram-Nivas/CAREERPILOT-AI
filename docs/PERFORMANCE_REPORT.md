# Performance Report (Phase 6)

Measured from `vite build` output (production), before vs after route-level
code splitting (`React.lazy` per page; auth + shell eager).

| Bundle | Before (Phase 5) | After (Phase 6) |
|--------|------------------|-----------------|
| Main entry JS | 961.89 kB (gzip 281.22 kB) — single chunk, warning >500 kB | `index-*.js` **411.88 kB (gzip 127.13 kB)** |
| CSS | 24.97 kB (5.57 gzip) | 30.41 kB (6.32 gzip) |
| Lazy page chunks | — | Dashboard 7.9, Profile 12.8, Careers 12.8, SkillGap/Roadmap 16.1, Coach/Lab/Settings 17.6, Placement+Analytics (incl. Recharts) 473.9 kB (135.8 gzip), small API chunks ≤2.3 kB |

Initial load (login route) now downloads only the entry chunk; Recharts
( Placement/Analytics chunk) loads only when those pages open — a **57%
reduction in initial JS gzip** (281→127 kB), measured from build output,
not estimated.

Remaining notes:
- PlacementAnalytics chunk (474 kB) is dominated by Recharts; acceptable
  since it is off the critical path. Further splitting charts per-component
  was judged negligible benefit for now.
- No virtualization needed at current data sizes; TanStack Query caches
  (30 s staleTime) avoid duplicate refetches.
- Build warnings: only the generic chunk-size advisory for the lazy
  analytics chunk.
