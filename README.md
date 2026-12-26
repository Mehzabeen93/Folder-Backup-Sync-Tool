# Folder Backup / Sync Tool

## About the Project

This is a Python project that automatically backs up files from one folder to another.

It can identify new and modified files, skip unchanged files, create ZIP backups, and remove older ZIP archives automatically.

## Features

- **Folder Backup:** Copies files from the Source folder to the Backups folder.
- **Incremental Backup:** Copies only new and modified files.
- **Dry Run:** Previews backup operations without copying or deleting files.
- **Logging:** Records backup activities and errors in a log file.
- **ZIP Compression:** Creates compressed ZIP backup files.
- **Backup Rotation:** Keeps the latest requested number of ZIP archives.
- **Error Handling:** Handles missing source folders and other file-operation errors.

## Technologies Used

- Python
- OS module
- Shutil module
- Datetime module
- Argparse module
- Logging module

No third-party Python packages are required.

## Project Structure

```text
Folder_Backup_Tool/
│
├── Source/
│   ├── file1.txt
│   ├── file2.txt
│   └── file3.txt
│
├── Backups/
│   └── Latest/
│
├── backup.py
├── backup.log
├── README.md
└── .gitignore
```

The Backups folder and backup.log are generated automatically when the program runs.

## How to Run the Project

Open the project folder in VS Code and open the terminal.

**1. Preview a backup**

```bash
python backup.py --source Source --destination Backups --dry-run
```

**2. Run a backup**

```bash
python backup.py --source Source --destination Backups
```

**3. Create a ZIP backup**

```bash
python backup.py --source Source --destination Backups --zip
```

**4. Keep only the latest three ZIP backups**

```bash
python backup.py --source Source --destination Backups --zip --keep 3
```

**5. View the backup log**

```powershell
Get-Content .\backup.log
```

**6. View all available commands**

```bash
python backup.py --help
```

## What I Learned

Through this project, I gained practical experience with:

- Python file and folder management.
- Working with timestamps.
- Automating backup operations.
- Using command-line arguments.
- Handling errors.
- Recording activities using logging.
- Creating ZIP archives.
- Managing older backups.




