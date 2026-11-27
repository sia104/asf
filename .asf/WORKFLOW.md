+++
# ASF workflow configuration for the factory repository itself (sia104/asf).
#
# This file keeps every default from `.adlc/defaults/WORKFLOW.md` (a test
# enforces that) and adds the factory's own code. A project overrides the
# bundled default by committing its own `.asf/WORKFLOW.md`. Tier
# computation always uses the union of: the non-removable floor built into
# `risk.py`, this configuration as it exists on the base branch, and the
# configuration in the working tree. A change therefore cannot lower its own
# tier by editing configuration; removing a default takes effect only after
# the edit has landed on the base branch.
#
# Pattern rules (case-insensitive, repo-relative POSIX paths):
#   - a pattern without "/" matches any single path segment at any depth;
#   - a pattern with "/" is anchored at the repository root;
#   - "*" and "?" match within one segment, "**" matches any number of segments.

[risk.high_risk_paths]
auth = ["*auth*", "*login*", "*passw*", "*credential*", "*permission*"]
payments = ["*payment*", "*billing*", "*checkout*", "*invoice*", "*stripe*"]
crypto = ["*crypt*", "*cipher*", "*signing*", "*.pem", "*.key", "*.p12", "*secret*"]
migrations = ["*migrat*", "alembic", "*.sql"]
infra-deploy = [
  "*deploy*",
  "infra",
  "infrastructure",
  "terraform",
  "*.tf",
  "*.tfvars",
  "k8s",
  "kubernetes",
  "helm",
  "charts",
  "Chart.yaml",
  "kustomization.y*ml",
  "Kustomization",
  "kustomize",
  "ansible",
  "Dockerfile*",
  "*compose*.y*ml",
  "Procfile",
  "fly.toml",
  "vercel.json",
  "netlify.toml",
]
ci = [
  ".github/**",
  ".gitlab-ci.yml",
  ".gitlab/**",
  ".circleci/**",
  "Jenkinsfile",
  ".buildkite/**",
  "azure-pipelines.yml",
  ".azure-pipelines/**",
  "bitbucket-pipelines.yml",
  ".travis.yml",
  "appveyor.yml",
  ".drone.yml",
  "cloudbuild.y*ml",
  "buildspec.y*ml",
]
asf-config = [".asf/**"]
factory-code = [
  ".adlc/**",
  ".codex/**",
  ".claude/**",
  ".agents/**",
  "AGENTS.md",
  "CLAUDE.md",
  "src/asf/**",
  "src/adlc_bootstrap/**",
  "bootstrap/**",
  "skills/**",
  "evals/**",
  "specs/**",
  "tests/**",
  "pyproject.toml",
  "uv.lock",
]
releases = ["*release*", "fastlane", "eas.json", ".goreleaser*"]

[risk]
# Labels can only raise the tier; no label lowers it.
high_risk_labels = ["high-risk", "security", "release", "infra", "migration", "breaking-change"]
# Landing targets (base branches) that are always high risk.
high_risk_targets = ["release/*", "release-*", "releases/*", "prod", "production"]
+++

# ASF workflow configuration (factory repository)

The TOML front matter above is the machine-readable configuration read by
`asf tier`. Everything below the closing `+++` is human documentation.

Public-repository first publication is always high risk: `asf` treats a change
as high risk when the configured repository visibility is `public` and the base
branch has not yet been published to `origin`.
