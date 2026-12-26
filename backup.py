import argparse
import datetime
import filecmp
import logging
import os
import shutil
import sys


def configure_logging():
    """Write backup activity to backup.log in the current working directory."""
    logging.basicConfig(
        filename=os.path.join(os.getcwd(), "backup.log"),
        filemode="a",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        encoding="utf-8",
    )


def paths_overlap(path_a, path_b):
    """Return True when either path is the same as, or inside, the other."""
    path_a = os.path.normcase(os.path.realpath(path_a))
    path_b = os.path.normcase(os.path.realpath(path_b))
    try:
        common_path = os.path.commonpath([path_a, path_b])
    except ValueError:
        # Different drives on Windows cannot overlap.
        return False
    return common_path == path_a or common_path == path_b


def file_needs_copy(source_file, destination_file):
    """Return (True, reason) for new/changed files, otherwise (False, reason)."""
    if not os.path.exists(destination_file):
        return True, "New file"

    if not os.path.isfile(destination_file):
        return True, "Destination path is not a regular file"

    source_stat = os.stat(source_file)
    backup_stat = os.stat(destination_file)

    if source_stat.st_size != backup_stat.st_size:
        return True, "Modified file (size changed)"

    # Modification time is a quick signal. If it matches, compare the actual
    # bytes as well so same-size edits with preserved timestamps are detected.
    if source_stat.st_mtime_ns != backup_stat.st_mtime_ns:
        return True, "Modified file (timestamp changed)"

    if not filecmp.cmp(source_file, destination_file, shallow=False):
        return True, "Modified file (content changed)"

    return False, "Unchanged file"


def list_zip_backups(backup_root):
    """Return matching ZIP backup paths, newest first."""
    if not os.path.isdir(backup_root):
        return []

    archives = []
    with os.scandir(backup_root) as entries:
        for entry in entries:
            if (
                entry.is_file(follow_symlinks=False)
                and entry.name.startswith("Backup_")
                and entry.name.lower().endswith(".zip")
            ):
                archives.append(entry.path)

    archives.sort(
        key=lambda path: os.stat(path).st_mtime_ns,
        reverse=True,
    )
    return archives


def rotate_zip_backups(backup_root, keep):
    """Delete older matching ZIP archives and return removed/retained counts."""
    archives = list_zip_backups(backup_root)
    removed = 0

    for old_archive in archives[keep:]:
        os.remove(old_archive)
        removed += 1
        print("Removed old backup:", os.path.basename(old_archive))
        logging.info("Removed old ZIP backup: %s", old_archive)

    retained = min(len(archives), keep)
    print("ZIP backups retained:", retained)
    logging.info(
        "ZIP rotation completed | Retained: %d | Removed: %d",
        retained,
        removed,
    )
    return removed, retained


def preview_zip_rotation(backup_root, keep, proposed_archive_name):
    """Show what ZIP rotation would do without creating or deleting anything."""
    existing_archives = list_zip_backups(backup_root)
    projected_count = len(existing_archives) + 1
    projected_removals = max(0, projected_count - keep)

    print("DRY RUN: ZIP archive would be created:", proposed_archive_name)
    if projected_removals:
        print("DRY RUN: Older ZIP archives that would be removed:")
        for old_archive in existing_archives[-projected_removals:]:
            print("  ", os.path.basename(old_archive))
    else:
        print("DRY RUN: No existing ZIP archives would be removed.")

    print("ZIP backups that would be retained:", min(projected_count, keep))
    logging.info(
        "DRY RUN - ZIP creation and rotation preview | Existing: %d | "
        "Projected retained: %d | Projected removals: %d",
        len(existing_archives),
        min(projected_count, keep),
        projected_removals,
    )


def main():
    parser = argparse.ArgumentParser(description="Folder Backup Tool")
    parser.add_argument(
        "--source",
        required=True,
        help="Source folder path",
    )
    parser.add_argument(
        "--destination",
        required=True,
        help="Destination folder path",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview backup without copying files or deleting archives",
    )
    parser.add_argument(
        "--zip",
        action="store_true",
        help="Compress the Latest backup into a ZIP archive",
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=5,
        help="Number of ZIP backups to retain (default: 5; minimum: 1)",
    )

    args = parser.parse_args()

    if args.keep < 1:
        parser.error("--keep must be at least 1")

    source = os.path.abspath(os.path.expanduser(args.source))
    backup_root = os.path.abspath(os.path.expanduser(args.destination))
    backup_destination = os.path.join(backup_root, "Latest")

    # Include microseconds to avoid overwriting archives created in the same second.
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    archive_base = os.path.join(backup_root, f"Backup_{timestamp}")

    configure_logging()
    logging.info(
        "Backup started | Source: %s | Destination: %s | Dry Run: %s | ZIP: %s | Keep: %d",
        source,
        backup_root,
        args.dry_run,
        args.zip,
        args.keep,
    )

    print("Backup timestamp:", timestamp)

    if not os.path.isdir(source):
        message = f"Source folder does not exist or is not a directory: {source}"
        print(message)
        logging.error(message)
        return 1

    # Prevent the backup folder from being scanned as part of the source.
    if paths_overlap(source, backup_destination):
        message = (
            "Source and backup locations overlap. Choose separate folders; "
            "the backup destination must not be inside the source, and vice versa."
        )
        print(message)
        logging.error(message)
        return 2

    print("\nScanning source folder:")
    copied = 0
    skipped = 0
    errors = 0
    walk_errors = []

    def on_walk_error(error):
        walk_errors.append(error)
        logging.error(
            "Unable to scan directory %s: %s",
            getattr(error, "filename", "unknown"),
            error,
        )
        print("ERROR scanning directory:", getattr(error, "filename", "unknown"), "-", error)

    try:
        if not args.dry_run:
            os.makedirs(backup_root, exist_ok=True)

        for root, dirs, files in os.walk(source, onerror=on_walk_error):
            dirs.sort()
            files.sort()

            relative_folder = os.path.relpath(root, source)
            target_folder = os.path.join(backup_destination, relative_folder)

            # Create corresponding folders during a real backup, including empty folders.
            if not args.dry_run:
                os.makedirs(target_folder, exist_ok=True)

            for file_name in files:
                source_file = os.path.join(root, file_name)
                destination_file = os.path.join(target_folder, file_name)

                try:
                    should_copy, reason = file_needs_copy(
                        source_file,
                        destination_file,
                    )

                    if should_copy:
                        if args.dry_run:
                            print(f"{reason}: {file_name}")
                            logging.info(
                                "DRY RUN - %s: %s",
                                reason,
                                source_file,
                            )
                        else:
                            os.makedirs(target_folder, exist_ok=True)
                            shutil.copy2(source_file, destination_file)
                            print("Copied:", file_name)
                            logging.info("Copied file: %s", source_file)
                        copied += 1
                    else:
                        print("Skipped:", file_name)
                        logging.info("Skipped unchanged file: %s", source_file)
                        skipped += 1

                except OSError as error:
                    errors += 1
                    print(f"ERROR processing {source_file}: {error}")
                    logging.exception("Failed to process file: %s", source_file)

        errors += len(walk_errors)

        print()
        if args.dry_run:
            print("DRY RUN: No files copied or deleted.")
            logging.info(
                "Dry run completed | Files to copy: %d | Unchanged: %d | Errors: %d",
                copied,
                skipped,
                errors,
            )
        elif errors:
            print("Backup completed with errors.")
            logging.warning(
                "Backup completed with errors | Files copied: %d | Unchanged: %d | Errors: %d",
                copied,
                skipped,
                errors,
            )
        else:
            print("Incremental backup completed successfully!")
            logging.info(
                "Incremental backup completed | Files copied: %d | Unchanged: %d",
                copied,
                skipped,
            )

        print("Files copied / to copy:", copied)
        print("Unchanged files skipped:", skipped)
        print("Errors:", errors)

        # Create a ZIP only after a successful real backup, or preview it in dry-run mode.
        if args.zip:
            if args.dry_run:
                if os.path.isdir(backup_destination):
                    preview_zip_rotation(
                        backup_root,
                        args.keep,
                        os.path.basename(archive_base) + ".zip",
                    )
                else:
                    print("DRY RUN: No Latest backup exists yet; ZIP creation is not currently possible.")
                    logging.info("DRY RUN - No Latest backup exists for ZIP preview")
            elif errors:
                print("ZIP creation skipped because the backup had errors.")
                logging.warning("ZIP creation skipped because the backup had errors")
            elif os.path.isdir(backup_destination):
                archive_path = shutil.make_archive(
                    archive_base,
                    "zip",
                    root_dir=backup_destination,
                )
                print("ZIP archive created:", archive_path)
                logging.info("ZIP archive created: %s", archive_path)

                rotate_zip_backups(backup_root, args.keep)
            else:
                print("No Latest backup folder is available to compress.")
                logging.warning("No Latest backup folder available for ZIP compression")

        logging.info("Backup process finished")
        return 1 if errors else 0

    except OSError as error:
        print("Backup operation failed:", error)
        logging.exception("Backup operation failed due to an operating-system error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
