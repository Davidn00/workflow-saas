
# Contributing

## Language

Use English for source code, identifiers, commit messages, API error
codes, and public technical documentation.

The product interface supports Spanish and English.

## Branching

- `main`: stable, verified changes.
- `feat/<short-description>`: feature development.
- `fix/<short-description>`: bug fixes.
- `docs/<short-description>`: documentation-only changes.
- `refactor/<short-description>`: internal restructuring.
- `test/<short-description>`: test-only changes.

Create short-lived branches from `main`. Merge only after relevant
tests and quality checks pass.

## Commit messages

Use Conventional Commits:

- `feat`: add a capability.
- `fix`: correct a defect.
- `docs`: update documentation.
- `test`: add or modify tests.
- `refactor`: restructure without changing behavior.
- `build`: update dependencies or build configuration.
- `ci`: change automation.
- `chore`: maintenance.

Examples:

- `docs: define product requirements and API contracts`
- `chore: initialize repository structure`
- `build: configure backend dependencies`
- `feat: add versioned health endpoints`
- `test: cover API readiness checks`

## Naming conventions

### Python
- Modules and functions: `snake_case`.
- Classes: `PascalCase`.
- Constants: `UPPER_SNAKE_CASE`.
- Private implementation details: leading underscore.

### TypeScript
- Components and types: `PascalCase`.
- Variables and functions: `camelCase`.
- Constants: `UPPER_SNAKE_CASE` when appropriate.
- Files: follow the naming convention of the component or module.

### API
- URL collections: plural nouns.
- URL segments: `kebab-case`.
- JSON properties: `snake_case`.
- Stable error identifiers: `snake_case`.

### Database
- Tables and columns: `snake_case`.
- Tables: plural nouns.
- Primary keys: `id`.
- Organization-scoped entities: `organization_id`.

## Quality expectations

- Keep business logic out of HTTP route handlers.
- Validate external input with explicit schemas.
- Never commit credentials or local environment files.
- Add tests for new behavior and important failure cases.
- Document significant architectural decisions.
- Run relevant tests and quality checks before pushing changes.
- Never bypass organization authorization in application services.
- AI tools must not bypass normal permission checks.
