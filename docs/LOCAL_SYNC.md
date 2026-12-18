# Sync an installed local skill

Use the repository commit reported with the fix as the single baseline.
Pause scheduled runs while copying code. Run these commands from the clean
repository checkout, setting `skill_dir` to the existing installed skill
directory you actually use (do not point it at `~/.nz-savings`).

```bash
git status --short
git rev-parse HEAD
skill_dir=/absolute/path/to/your/installed/nz-savings
test -d "$skill_dir"
test -f "$skill_dir/SKILL.md"
backup_dir=$(mktemp -d "${TMPDIR:-/tmp}/nz-savings-skill-backup.XXXXXX")
cp -pR "$skill_dir" "$backup_dir/skill"
git archive HEAD | tar -x -C "$skill_dir"
diff -r -x __pycache__ src "$skill_dir/src"
cmp SKILL.md "$skill_dir/SKILL.md"
```

Check that HEAD is the intended commit and each command succeeds before
continuing. The archive contains tracked code/docs/synthetic fixtures only;
it overwrites matching tracked files without deleting other local files.
The backup is local and may contain private files: keep it private. Old
untracked code requires manual review; this procedure does not delete it.

Keep `~/.nz-savings/` and any custom `NZ_SAVINGS_HOME` directory untouched.
Do not copy, delete or replace watchlists, observations databases, caches,
fetcher state, private digests, or a manually downloaded MBIE CSV. Do not
use `rsync --delete`, `git clean`, or `privacy delete-all` to update a skill.
If the installed folder is itself a clean Git checkout, a normal
`git pull --ff-only` to the reported commit also preserves ignored state;
stop if local changes or a different remote need resolving.

Validate the copied code without using private state or the network:

```bash
cd "$skill_dir"
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m nz_savings watch add --help
PYTHONPATH=src python3 -m nz_savings landed --item 100 --shipping 10 --cashback-pct 10
```

The last example leaves tax unknown and keeps cashback separate. Resume
scheduled runs only after the installed code and SKILL.md match the commit.
