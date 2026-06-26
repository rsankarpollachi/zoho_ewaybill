# Step 1 — Scaffold + install `zoho_ewaybill`

## Outcome
- App `zoho_ewaybill` v0.0.1 is installed on site `canteen.localhost` (which already has `india_compliance` 16.3.2).
- The app source lives in the worktree at `/Users/rsankarpollachi/git/erpnext-FAC/zoho_ewaybill/` and is symlinked into `/Users/rsankarpollachi/frappe-bench/apps/zoho_ewaybill`.

## Final directory layout (Frappe v15/v16 standard)
```
zoho_ewaybill/
├── README.md                       (placeholder; full doc in step 7)
├── pyproject.toml                  (flit_core, dynamic version)
├── version.txt                     (0.0.1)
└── zoho_ewaybill/                  (python package)
    ├── __init__.py                 (__version__)
    ├── hooks.py                    (required_apps: frappe, erpnext, india_compliance)
    ├── modules.txt                 ("Zoho Ewaybill")
    ├── patches.txt                 (empty)
    ├── config/                     (desktop.py, docs.py)
    ├── public/, templates/, www/   (empty — Frappe expects them)
    └── zoho_ewaybill/              (third-level subpackage — required for `import zoho_ewaybill.zoho_ewaybill`)
        └── __init__.py
```

## Key fixes made during step 1 (the agent's initial scaffold had the wrong layout)
1. Switched `pyproject.toml` to the Frappe v15/v16 flit_core convention: `[build-system]` with `flit_core >=3.4,<4`, `dynamic = ["version"]`, `[tool.flit.module]` block, `requires-python = ">=3.10"`.
2. Added `version.txt` (flit_core reads `__version__` from there for editable installs).
3. Added placeholder `README.md` so flit_core's `readme = "README.md"` resolves.
4. Ran `pip install -e /Users/rsankarpollachi/git/erpnext-FAC/zoho_ewaybill` against the bench venv (`/Users/rsankarpollachi/frappe-bench/env/bin/pip`) to make the package importable.
5. Moved `hooks.py`, `modules.txt`, `patches.txt`, `config/`, `public/`, `templates/`, `www/` from the app root into the Python package `zoho_ewaybill/zoho_ewaybill/` (modern Frappe layout — everything inside the package).
6. Created the third-level subpackage `zoho_ewaybill/zoho_ewaybill/zoho_ewaybill/__init__.py` so Frappe's `sync_for` can do `import zoho_ewaybill.zoho_ewaybill` (it builds `app_name + "." + scrub(module_name)`).
7. Added `zoho_ewaybill` to `/Users/rsankarpollachi/frappe-bench/sites/apps.txt`.
8. Symlinked the worktree into `/Users/rsankarpollachi/frappe-bench/apps/zoho_ewaybill` (edits in the worktree are immediately visible to bench).

## Verify command — exact output
```
$ bench --site canteen.localhost install-app zoho_ewaybill; bench --site canteen.localhost list-apps | grep zoho_ewaybill
App frappe already installed
App erpnext already installed
App erpnext already installed
App india_compliance already installed
App zoho_ewaybill already installed
zoho_ewaybill    0.0.1   UNVERSIONED
```

## Notes for future steps
- Future edits should be made in `/Users/rsankarpollachi/git/erpnext-FAC/zoho_ewaybill/` (the symlink makes them visible to bench without copying).
- After any new doctype/custom-field file is added, run `bench --site canteen.localhost migrate` to sync.
- The Python package path used in `import` statements is `zoho_ewaybill.*` (NOT `zoho_ewaybill.zoho_ewaybill.*` for app code; the third-level subpackage is reserved for module-scoped artifacts like doctypes and workspaces).
