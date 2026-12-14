# Agent Skills Pack: UI/UX design and OWASP-aligned secure coding

Four focused skills in the open Agent Skills format (`SKILL.md` folders), working in Claude (Code, apps, API), OpenAI Codex, Google Antigravity, xAI Grok Build, and other tools that read `SKILL.md` or `AGENTS.md`.

| Skill | What it does | Standards |
|---|---|---|
| `designing-ui-ux` | Design tokens, screen templates, component state matrices, UX patterns, motion, dark mode, responsive layouts, accessibility gate | WCAG 2.2 AA, Material 3 Expressive, Apple HIG, Core Web Vitals |
| `securing-web-apps` | Secure coding and review for web code: access control, injection, XSS, CSRF, SSRF, auth, sessions, passkeys, OAuth/OIDC, JWT, uploads, headers, CSP, framework notes | OWASP Top 10:2025, ASVS 5.0.0, Cheat Sheets, NIST SP 800-63B |
| `securing-android-apps` | Android storage (Keystore + Tink), network config, Credential Manager, biometrics, IPC, WebView, deep links, Play Integrity, R8, Play policy | OWASP MASVS v2.1.0, MASTG, MASWE |
| `building-secure-fullstack-apps` | Architecture, threat modeling, multi-tenant authz, APIs, RLS, secrets, CI/CD supply chain, cloud, AI/agent features, privacy, release gates, OWASP compliance map, worked ASVS L2 example app | ASVS 5.0 levels, Top 10:2025, API Top 10 2023, Proactive Controls 2024, WSTG, SAMM, LLM Top 10 2026, Agentic Top 10 2026, SLSA |

## Why four skills instead of one file
Anthropic, OpenAI, Google, and the Agent Skills spec all recommend focused skills with progressive disclosure: only each skill's name and description sit in context until a task matches, then `SKILL.md` loads, then reference files load on demand. One giant file would waste context and trigger less reliably. A single merged file is still provided in `dist/` for chat tools without skill support.

## Layout
```
agent-skills-pack/
  AGENTS.md            always-on rules (Codex, Antigravity, Grok Build, Cursor, Copilot...)
  CLAUDE.md            imports AGENTS.md for Claude Code
  GEMINI.md            imports AGENTS.md for Gemini CLI / Antigravity
  install.sh           copies or symlinks skills into the right folders
  skills/<name>/
    SKILL.md           frontmatter (name, description) + workflow, under 500 lines
    references/        detail loaded on demand (one level deep)
    assets/            templates and config files to copy
    scripts/           helper scripts (web skill only)
    agents/openai.yaml Codex app display metadata
  tools/validate_skills.py    spec and best-practice checks
  tools/build_all_in_one.py   builds dist/ALL-IN-ONE-SKILLS.md
  dist/ALL-IN-ONE-SKILLS.md   everything in one file
```

## Install

Quick: `./install.sh project /path/to/your/repo` or `./install.sh user` (add `--link` to symlink).

| Tool | Project scope | User scope | Notes |
|---|---|---|---|
| Claude Code | `.claude/skills/<name>/` | `~/.claude/skills/<name>/` | Invoke automatically or with `/<name>`; `CLAUDE.md` imports `AGENTS.md` |
| Claude apps (claude.ai, desktop) | — | Settings → Capabilities → Skills → upload a zip of one skill folder | Zip each folder separately |
| Claude API | — | Upload via the Skills API (`/v1/skills`) and attach with the code execution tool | Beta headers per Anthropic docs |
| OpenAI Codex (CLI, IDE, app) | `.agents/skills/<name>/` | `~/.agents/skills/<name>/` | Invoke with `$<name>` or implicitly; `agents/openai.yaml` adds UI metadata |
| Google Antigravity (App, CLI, IDE) | `.agents/skills/<name>/` (legacy `.agent/skills/`) | `~/.gemini/config/skills/<name>/` | Reads `AGENTS.md` and `GEMINI.md`; skills must sit directly under `skills/` |
| xAI Grok Build | `.grok/skills/` (also scans `.agents/skills`, `.claude/skills`) | `~/.grok/skills/` | Reads `AGENTS.md` |
| Cursor, Copilot, others | `.agents/skills/` or `.claude/skills/` where supported | — | Otherwise paste `dist/ALL-IN-ONE-SKILLS.md` into project rules/knowledge |
| Chat-only (ChatGPT projects, Gemini Gems, Grok projects) | — | Upload `dist/ALL-IN-ONE-SKILLS.md` as knowledge | No progressive disclosure |

The installer requires Python 3.9+ and Bash. It skips identical copies and preserves existing project instructions. If a skill folder differs, review the changes first. Add `--replace` to retain a backup at the printed path and replace the folder. Unexpected links require manual review. Avoid concurrent installs. If interrupted abruptly, check the printed backup paths before retrying.

The repository root links the web and full-stack skills under `.agents/skills/` for project use. Links follow edits to the checkout. Restart the agent session after installing so it rescans skills.

## Use
- Implicit: "Build a login page for my Next.js app" triggers `designing-ui-ux` and `securing-web-apps`.
- Explicit: `/building-secure-fullstack-apps plan an invoicing SaaS to ASVS L2` (Claude Code) or `$building-secure-fullstack-apps ...` (Codex).
- Review: "Review this PR against OWASP Top 10:2025 and give findings in the skill's format."
- Android: "Harden this manifest and storage code for a Play release."

## Validate and maintain
```bash
python3 tools/validate_skills.py          # spec checks: name, description, length, links, emojis
python3 tools/build_all_in_one.py         # regenerate dist/
bash skills/securing-web-apps/scripts/scan.sh .            # require complete scanner coverage
python3 skills/securing-web-apps/scripts/check_headers.py https://your.site
```
Test triggering the way OpenAI and Anthropic suggest: write 10–20 prompts that should and should not trigger each skill, run them, and tighten descriptions where activation misses. Review dated facts (Play target API, OWASP versions, framework CVEs) every 6 months.

## Customize
- Fill in "Project specifics" in `AGENTS.md` (commands, stack, directory map).
- Edit `skills/designing-ui-ux/assets/design-tokens.css` with your brand palette and fonts.
- Change the default ASVS level in `AGENTS.md` and the full-stack skill if your app is L1 or L3.

## Security of this pack
Skills can run scripts. Run scans only on trusted projects. Tools may contact external services or resolve dependencies. Read any third-party skill before installing it; research on public skill marketplaces found a large share with vulnerabilities, and skills that bundle scripts were more likely to be risky.

## Sources
- Anthropic: Agent Skills best practices https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices ; engineering post https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills ; Claude Code skills https://code.claude.com/docs/en/skills
- Agent Skills specification https://agentskills.io/specification.md and best practices https://agentskills.io/skill-creation/best-practices.md
- OpenAI: building skills https://learn.chatgpt.com/docs/build-skills ; evaluating skills https://developers.openai.com/blog/eval-skills ; skill-creator https://github.com/openai/skills/blob/main/skills/.system/skill-creator/SKILL.md
- Google Antigravity: skills https://antigravity.google/docs/skills/ ; customization discovery https://antigravity.google/docs/customization-discovery/ ; codelab https://codelabs.developers.google.com/getting-started-with-antigravity-skills
- xAI: skills, plugins, marketplaces https://docs.x.ai/build/features/skills-plugins-marketplaces ; Grok Build skills guide https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/08-skills.md
- Researchers: Simon Willison https://simonwillison.net/2025/Oct/16/claude-skills/ ; skill security studies https://arxiv.org/pdf/2510.26328 and https://arxiv.org/abs/2601.10338
- OWASP: Top 10:2025 https://owasp.org/Top10/2025/ ; ASVS 5.0 https://asvs.owasp.org/ ; MASVS https://mas.owasp.org/MASVS/ ; API Security Top 10 https://owasp.org/API-Security/ ; LLM Top 10 2026 https://genai.owasp.org/top-10-for-llm-applications-2026/ ; Agentic Top 10 2026 https://genai.owasp.org/top-10-for-agentic-applications-2026/ ; Proactive Controls https://top10proactive.owasp.org/ ; WSTG https://owasp.org/www-project-web-security-testing-guide/ ; SAMM https://owaspsamm.org/
- W3C WCAG 2.2 https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/
- Android: security best practices https://developer.android.com/privacy-and-security/security-best-practices ; target API https://developer.android.com/google/play/requirements/target-sdk ; 16 KB pages https://developer.android.com/guide/practices/page-sizes ; security-crypto status https://developer.android.com/reference/androidx/security/crypto/package-summary
- Material 3 Expressive https://m3.material.io/blog/building-with-m3-expressive

## License
MIT. Author: Brooklyn Bruce.

## Scan results and tests

The scanner requires Gitleaks, Semgrep, OSV-Scanner and Trivy. Root manifests also require their corresponding tools (npm, pnpm, pip-audit, govulncheck or bundle-audit). Python uses requirements.txt when present, otherwise the pyproject.toml project. Run separately in nested projects. Only exit 0 passes. Exit 1 requires triage because some scanners report findings and runtime errors with the same code. Exit 2 indicates incomplete coverage or a tool failure.

Run `python3 -B -m unittest discover -s tests` from this directory for disposable installer tests and stub scanner checks. Run `bash tests/database.sh` with PostgreSQL server binaries and citext installed as an unprivileged OS user. It tests a fresh schema, email lookup and tenant constraints in single-user mode.

For row visibility, use a disposable multi-user cluster and run the schema with psql as its administrator, supplying the two password variables securely and enabling ON_ERROR_STOP and a single transaction for setup. Then run tests/tenant.sql followed by tests/visibility.sql with ON_ERROR_STOP and autocommit enabled. Never run these fixtures against a shared database. The schema is for new installations. Existing databases need a separate migration.
