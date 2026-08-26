# shared-types

Generated TypeScript types for the DigiTwin API, produced on demand from the
running backend's OpenAPI schema:

```bash
cd apps/web
npm run gen:types   # writes ../../packages/shared-types/api.d.ts
```

`api.d.ts` is gitignored — it's a build artifact, not hand-maintained. For
the vertical-slice frontend, hand-written types in `apps/web/src/lib/types.ts`
are used directly instead of importing from here, since keeping a handful of
types in sync by hand was simpler than wiring up an npm workspace for this
slice. Once the API surface stabilizes, switching `apps/web` to import
generated types from this package is a mechanical change.
