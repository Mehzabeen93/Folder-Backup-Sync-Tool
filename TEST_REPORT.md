# Local Test Report

The updated `backup.py` was syntax-checked and exercised with temporary sample folders.

| Test | Result |
|---|---|
| Initial backup copies new files | Passed |
| Repeat backup skips unchanged files | Passed |
| Dry run identifies modified files without copying | Passed |
| Actual run copies only the modified file | Passed |
| ZIP archive creation | Passed |
| ZIP rotation retains the configured number and removes older matching archives | Passed |
| Dry-run ZIP/rotation preview does not create or delete archives | Passed |
| Missing source folder is reported with a non-zero exit code | Passed |
| `--keep 0` is rejected | Passed |
| Overlapping source and backup paths are rejected | Passed |
| Nested source folders are copied | Passed |

These tests were run in a temporary test directory in this environment. Run the manual checklist in `README.md` on your own computer before publishing to GitHub.
