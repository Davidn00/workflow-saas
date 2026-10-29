
# Contributing

## Language

Use English for source code, identifiers, commit messages, and public
technical documentation.

## Branching

- main: stable, verified changes.
- feat/<short-description>: feature development.
- fix/<short-description>: bug fixes.
- docs/<short-description>: documentation-only changes.

## Commit messages

Use Conventional Commits:

- feat: add a capability
- fix: correct a defect
- docs: update documentation
- test: add or modify tests
- refactor: restructure without changing behavior
- build: update dependencies or build configuration
- ci: change automation
- chore: maintenance

Examples:

- docs: define product requirements
- chore: initialize repository structure
- build: configure backend dependencies
- feat: add versioned health endpoints
- test: cover application health endpoint

## Quality expectations

- Keep business logic out of HTTP route handlers.
- Validate external input with explicit schemas.
- Never commit credentials or local environment files.
- Add tests for new behavior and important failure cases.
- Document significant architectural decisions.
- Run relevant tests and quality checks before pushing changes.
