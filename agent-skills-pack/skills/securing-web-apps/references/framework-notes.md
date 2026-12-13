# Framework-specific security notes

Read only the section for the framework in use.

## Contents
- React
- Next.js (App Router)
- Vue / Nuxt, Svelte / SvelteKit, Angular
- Node.js / Express / Fastify / NestJS
- Django
- FastAPI / Flask
- Ruby on Rails
- Laravel
- Spring Boot
- Go (net/http, Gin, Echo, Fiber)
- Supabase / Firebase (BaaS)

## React

- JSX escapes text by default. Risk sinks: `dangerouslySetInnerHTML`, `href={userUrl}` (`javascript:`), `ref.current.innerHTML`, `eval`-style libraries, unsanitized Markdown renderers (configure `rehype-sanitize`; disable raw HTML).
- Validate URLs: `const safe = /^(https?:|mailto:|\/)/i.test(url) ? url : "#"`.
- Client checks (hiding buttons) are UX only; enforce on the API.
- Never put secrets in client bundles; anything in the build is public.
- Keep React and React DOM patched: React Server Components had critical RCE (CVE-2025-55182 "React2Shell", Dec 2025) affecting react-server-dom-* packages and frameworks using them; upgrade immediately when advisories appear.

## Next.js (App Router)

- Middleware/proxy is not an authorization layer on its own. CVE-2025-29927 let `x-middleware-subrequest` bypass middleware (fixed in 12.3.5, 13.5.9, 14.2.25, 15.2.3). Check auth again in the route handler, server action, or data access layer.
- Server Actions are public HTTP endpoints. In every action: authenticate, authorize the specific object, validate input with Zod, then act.
```ts
"use server";
export async function deletePost(formData: FormData) {
  const session = await auth();
  if (!session) throw new Error("Unauthorized");
  const { id } = z.object({ id: z.string().uuid() }).parse({ id: formData.get("id") });
  const post = await db.post.findFirst({ where: { id, authorId: session.user.id } });
  if (!post) throw new Error("Not found");
  await db.post.delete({ where: { id } });
}
```
- Use a Data Access Layer (`server-only` package) so database code never ships to the client; return DTOs, not whole rows, to Client Components (props are serialized to the browser).
- `NEXT_PUBLIC_*` variables are embedded in client JS. Secrets go in server-only env vars.
- Use `taintObjectReference` / `taintUniqueValue` (experimental) to stop secrets from crossing into Client Components.
- CSP with nonces: generate in middleware/proxy, pass via header, read with `headers()` in the root layout; requires dynamic rendering.
- `next/image` remote patterns: list exact hosts (open image optimizers are SSRF/DoS vectors).
- Route handlers (`app/api/*/route.ts`): add rate limiting (Upstash, Redis), body size limits, and auth.
- Set `poweredByHeader: false`.

## Vue / Nuxt, Svelte / SvelteKit, Angular

- Vue: avoid `v-html` with user data; never compile user templates. Nuxt server routes need their own auth; `runtimeConfig.public` is public.
- SvelteKit: `{@html}` is a raw sink; `$env/static/private` and `$env/dynamic/private` stay server-side, `PUBLIC_*` is public; form actions need authz; built-in CSRF origin check (`csrf.checkOrigin`) stays on; CSP via `kit.csp` config with nonce mode.
- Angular: built-in sanitization; never call `bypassSecurityTrust*` with user data; enable Trusted Types support (`trusted-types angular`); use `HttpClient` XSRF support.

## Node.js / Express / Fastify / NestJS

- `helmet()` for headers; `express.json({ limit: "100kb" })`; `app.disable("x-powered-by")`; `trust proxy` set correctly behind load balancers (else rate limits use the proxy IP).
- Validation: Zod/Joi/Ajv/class-validator with `whitelist: true, forbidNonWhitelisted: true` (NestJS).
- Prototype pollution: never deep-merge untrusted objects into plain objects; reject `__proto__`, `constructor`, `prototype` keys; use `Object.create(null)` maps or `Map`.
- Rate limiting: `express-rate-limit` / `@fastify/rate-limit` with Redis store in multi-instance deployments.
- `child_process.execFile` with args array, never `exec` with user input.
- Run with `--disallow-code-generation-from-strings` where possible; Node's permission model (`--permission`) for scripts that should not touch the filesystem/network.
- Keep on an active LTS release.

## Django

- Production: `DEBUG=False`, explicit `ALLOWED_HOSTS`, `SECRET_KEY` from env, `SECURE_SSL_REDIRECT=True`, `SECURE_HSTS_SECONDS=63072000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SECURE_PROXY_SSL_HEADER` only behind a trusted proxy. Run `python manage.py check --deploy`.
- Django 6.0 ships built-in CSP support (`SECURE_CSP`); on older versions use `django-csp`.
- ORM is parameterized; danger zones: `.raw()`, `.extra()`, `RawSQL`, `cursor.execute(f"...")` — pass params separately.
- Templates auto-escape; `|safe`, `mark_safe`, `{% autoescape off %}` are raw sinks.
- Object-level permissions: filter querysets by `request.user` in `get_queryset()`; DRF: set `DEFAULT_PERMISSION_CLASSES` to `IsAuthenticated` and add object permissions.
- `PASSWORD_HASHERS` with Argon2 first (`django[argon2]`).

## FastAPI / Flask

- FastAPI: Pydantic models for every body/query (use `extra="forbid"`), dependency-injected auth (`Depends(current_user)`) on every router, response models to avoid leaking fields, `TrustedHostMiddleware`, CORS with explicit origins.
- SQLAlchemy: use bound parameters; `text()` only with `:params`.
- Flask: `SESSION_COOKIE_SECURE/HTTPONLY/SAMESITE`, Flask-WTF for CSRF, Flask-Talisman for headers, never `render_template_string` with user input, `debug=False` in prod (Werkzeug debugger = RCE).
- `yaml.safe_load`, never `pickle`/`marshal` on untrusted data; `defusedxml` for XML.

## Ruby on Rails

- Strong parameters (`params.require(:x).permit(...)`) against mass assignment.
- `protect_from_forgery with: :exception`; `config.force_ssl = true`; CSP via `content_security_policy` initializer with nonce generator.
- Avoid `html_safe`, `raw`, string-interpolated `where("name = '#{x}'")`; use `where(name: x)` or placeholders.
- Scope finds: `current_user.projects.find(params[:id])`; Pundit/CanCanCan for policies.
- Run Brakeman and bundler-audit in CI.

## Laravel

- Eloquent `$fillable` (not `$guarded = []`); Form Request validation; Policies/Gates with `authorize()` in controllers.
- Blade `{{ }}` escapes; `{!! !!}` is raw.
- `APP_DEBUG=false`, `APP_KEY` set and secret; `php artisan config:cache`.
- `DB::raw` / `whereRaw` only with bindings.
- Sanctum for SPA/API auth; rate limiting via `RateLimiter::for`.

## Spring Boot

- Spring Security: `SecurityFilterChain` with `authorizeHttpRequests` deny-by-default (`anyRequest().authenticated()`), method security (`@PreAuthorize`) for object checks.
- CSRF enabled for browser sessions; disable only for stateless token APIs with no cookie auth.
- JPA: named parameters; never concatenate JPQL/HQL.
- Actuator: expose only `health`/`info` publicly; secure the rest.
- Jackson: never enable default typing (`activateDefaultTyping`) on untrusted input.
- `DelegatingPasswordEncoder` with Argon2 or bcrypt.

## Go (net/http, Gin, Echo, Fiber)

- `database/sql` with `?`/`$1` placeholders; `html/template` (not `text/template`) for HTML.
- Server timeouts: set `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, `IdleTimeout` (zero values = Slowloris exposure); `http.MaxBytesReader` for bodies.
- Go 1.25+: `http.CrossOriginProtection` provides Fetch-Metadata based CSRF protection.
- `crypto/rand` for tokens; `subtle.ConstantTimeCompare` for secrets.
- `os.Root` (Go 1.24+) to confine file access to a directory.
- Run `govulncheck ./...` and `gosec` in CI.

## Supabase / Firebase (BaaS)

- The anon/public key is public; security is entirely Row Level Security (Supabase) or Security Rules (Firebase).
- Supabase: enable RLS on every table in exposed schemas; write policies using `auth.uid()`; never ship the `service_role` key to clients; check the Security Advisor; views run as definer unless `security_invoker = true`.
- Firebase: default-deny rules; validate `request.auth.uid` and data shape in rules; use App Check; test rules with the emulator.
