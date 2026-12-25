# Phase 9: automated checks

GitHub Actions runs the project's backend and frontend checks on pushes and pull
requests targeting `main`, with a manual `workflow_dispatch` option.

The backend job installs the pinned requirements, checks Python syntax, and runs
the full `unittest` suite, including the integrated account, movie, and AI journey
and the Phase 8 guardrail regression tests. It uses test configuration only and
does not need production database, SMTP, Groq, or Railway secrets.

The frontend job runs `npm ci`, ESLint, and the production Vite build. Both jobs
must pass for a change to be considered ready. Workflow results are available in
the repository's **Actions** tab.
