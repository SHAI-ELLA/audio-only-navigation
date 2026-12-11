# Repository collaboration instructions

These instructions apply throughout this research repository and to work prepared
for university teammates.

## Git and pull requests

- Use descriptive commit messages that identify the change and its purpose.
- Keep each commit focused on logically related changes. Separate unrelated work.
- Update the relevant Pull Request description whenever significant changes are
  pushed. Describe the final implementation and validation, not just the original
  proposal. Verify that the remote branch and PR reflect the pushed changes.
- Never merge a Pull Request without the repository owner's explicit approval.
  Permission to commit, push, or update a PR is not permission to merge it.

## Documentation

- Document what changed, why it changed, implementation decisions, relevant
  alternatives considered, validation results, known limitations, and exact
  reproduction instructions. Scale the detail to the change; keep PR summaries
  concise and link to technical documentation for longer explanations.
- Update README and relevant technical documentation whenever public interfaces,
  setup instructions, or architecture change. Keep commands consistent across
  documents and state prerequisites and execution context.
- Maintain a concise `CHANGELOG.md` for meaningful changes. Ground historical
  entries in Git history or recorded evidence; do not invent dates, implementation
  details, or results. Distinguish commit dates from experiment dates.

## Evidence and reproducibility

- Distinguish confirmed experimental results from hypotheses, expectations, and
  unverified claims. State evidence gaps and the scope of each conclusion.
- Never report tests as passing unless they were actually executed successfully.
  Identify commands, relevant versions, execution context, and outcomes. Label
  historical results as historical; report skipped, failed, or blocked checks.
- Preserve research reproducibility: retain dependency pins, configuration,
  seeds where applicable, source revisions, and artifact provenance. Do not
  imply deterministic acoustic samples or scientific validity beyond the checks
  performed.
- Validate reproduction instructions in the intended execution context. A
  sandbox-only pass does not establish ordinary WSL terminal compatibility.
- Keep generated experimental artifacts outside Git, including audio, arrays,
  images, videos, scenes, caches, and run logs. Preserve existing results and
  reference external artifacts through portable locations and checksums where
  useful. Commit reusable source and documentation rather than generated data.

## Privacy and research scope

- Do not expose credentials, personal machine paths, or private information in
  commits, documentation, PR descriptions, or shared logs. Use portable paths
  such as `$HOME` or explicit placeholders, and review diffs before publication.
- Preserve the audio-only policy boundary: coordinates, poses, maps, RGB, and
  human-debug metadata must not become policy observations. Document intentional
  changes to research mechanics explicitly rather than introducing them as
  incidental infrastructure work.
