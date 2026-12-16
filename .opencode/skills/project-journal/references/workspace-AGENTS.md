# smilers task workspace placement

All smilers task workspaces MUST live under
`/home/wave/src/pet/smilers/repos/jj-workspaces/<project>_<task>/`, including research and
verification working copies. The primary `/home/wave/src/pet/smilers/` remains its
integration home.

MUST use the primary's current `just workspace-new <task> [revision]` recipe.
DO NOT create sibling, `/tmp` or in-tree working copies by hand. MUST read the
primary's
`/home/wave/src/pet/smilers/.opencode/skills/project-journal/references/workspaces.md` before
creating or moving a workspace. Preserve each task's local files, history, issue
ownership and bookmark gates.

This ancestor instruction is installed as the `repos/jj-workspaces/AGENTS.md`
symlink; its maintained source belongs to smilers.
