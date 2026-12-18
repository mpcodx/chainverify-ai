# Contributing to ChainVerify AI

Thank you for contributing to **ChainVerify AI**!

## Development Workflow

1. Fork the repository and create a branch from `develop`:
   - Features: `git checkout -b feature/short-description`
   - Bug fixes: `git checkout -b fix/short-description`
2. Copy `.env.example` to `.env` and configure your local environment.
3. Follow code quality standards:
   - Python: type hints on all functions, `ruff` formatting/linting, `pytest` tests.
   - Solidity: NatSpec comments, OpenZeppelin primitives, Hardhat tests.
   - TypeScript/Next.js: strict TypeScript, ESLint, unit/E2E tests.
4. Ensure no secrets, `.env` files, or private keys are staged.
5. Submit a pull request targeting `develop` using the PR template.

## Commit Message Convention

- `feat: ...` for new features
- `fix: ...` for bug fixes
- `security: ...` for security improvements
- `docs: ...` for documentation updates
- `test: ...` for tests
- `chore: ...` for maintenance
