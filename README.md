
# OpenStack Volume Backup Script

This Python script automates the process of managing backups for OpenStack volumes. It supports full and incremental backups, handles volumes in use or available state, and ensures backups are processed in controlled batches.

---

## Table of Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Configuration](#configuration)
4. [Script Workflow](#script-workflow)
5. [Example Usage](#example-usage)
6. [Backup Management](#backup-management)
7. [Error Handling](#error-handling)
8. [Customization](#customization)
9. [Developer Notes](#developer-notes)
10. [License](#license)

---

## Features

- **Dynamic Backup Naming**:
  - The first backup of the day has no suffix (e.g., `backup-volume_id-YYYY-MM-DD`).
  - Subsequent backups are suffixed with `(1)`, `(2)`, etc.
- **Full and Incremental Backup Management**:
  - The script creates full backups on Day 1 and incremental backups for the following days (up to 6 days).
  - Automatically creates a new full backup after 7 days.
- **Batch Processing**:
  - Limits the number of simultaneous backups (default: 2).
  - Waits for ongoing backups to complete before starting new ones.
- **Volume Filtering**:
  - Option to back up all volumes or manually specify the volumes to back up.
- **State Awareness**:
  - Handles `in-use` volumes using the `--force` flag.
  - Skips `error` volumes and logs alarms for them.
- **Error Logging**:
  - Logs failures and critical events to an external alarm file.

---

## Requirements

1. **Python Environment**:
   - Python 3.6 or later.
2. **Dependencies**:
   - `openstack` CLI tool configured and accessible.
3. **OpenStack Environment File**:
   - The script requires an OpenStack `openrc` file for authentication (`source` before execution).

---

## Configuration

### Constants

| Constant                  | Description                                                                        | Example Value                        |
|---------------------------|------------------------------------------------------------------------------------|--------------------------------------|
| `PROJECT_ID`              | The OpenStack project ID for the volumes to back up.                              | `"1234567890abcdef"`                 |
| `BACKUP_USER_ENV_FILE`    | Path to the OpenStack `openrc` file for authentication.                            | `"/path/to/openrc.sh"`               |
| `ALARM_FILE`              | Path to the log file for storing alarms and errors.                               | `"/path/to/alarm_log.txt"`           |
| `KEEP_DAYS`               | Number of days in one backup chain (1 full + 6 incremental backups).              | `7`                                  |
| `SELECT_ALL_VOLUMES`      | Whether to back up all volumes (`True`) or specific volumes (`False`).            | `True`                               |
| `MANUAL_VOLUME_IDS`       | List of volume IDs to back up (used if `SELECT_ALL_VOLUMES` is `False`).          | `["volume_id_1", "volume_id_2"]`     |
| `MAX_SIMULTANEOUS_BACKUPS`| Maximum number of backups processed simultaneously.                               | `2`                                  |
| `STATUS_CHECK_INTERVAL`   | Time in seconds between status checks for ongoing backups.                       | `30`                                 |

---

## Script Workflow

1. **Authentication**:
   - Sources the `BACKUP_USER_ENV_FILE` for OpenStack credentials.

2. **Volume Selection**:
   - Fetches the list of volumes from the specified project.
   - Filters volumes based on the `SELECT_ALL_VOLUMES` and `MANUAL_VOLUME_IDS` settings.

3. **Backup Naming**:
   - Checks existing backups for each volume to determine the correct name for new backups.

4. **Backup Creation**:
   - Creates full or incremental backups based on the current backup chain.
   - Handles `in-use` volumes with the `--force` flag.

5. **Batch Processing**:
   - Limits simultaneous backups to `MAX_SIMULTANEOUS_BACKUPS`.
   - Waits for ongoing backups to complete before processing the next batch.

6. **Error Logging**:
   - Logs skipped volumes (e.g., in `error` state) and failed commands to the `ALARM_FILE`.

---

## Example Usage

### Running the Script

1. Configure the constants in the script.
2. Run the script with Python:
   ```bash
   python3 backup_script.py
   ```

### Backup Names

The script dynamically generates backup names:

| Execution Time | Backup Name Example                                |
|----------------|----------------------------------------------------|
| First backup   | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27` |
| Second backup  | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27(1)` |
| Third backup   | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27(2)` |

---

## Backup Management

1. **Day 1**: Full backup.
2. **Days 2-6**: Incremental backups.
3. **Day 7**: New full backup; deletes the first chain (backwards deletion).

---

## Error Handling

### Alarm Logging

The script logs errors and skipped volumes to the `ALARM_FILE` with a timestamp. Example:
```
2024-11-27 14:45:12: Volume 5a263cc1-db46-44cd-a782-287341714595 is in error state and backup was skipped.
2024-11-27 14:46:05: Command failed: Unable to connect to OpenStack API.
```

---

## Customization

- **Backup All Volumes**:
  Set `SELECT_ALL_VOLUMES = True` to back up all volumes in the project.
  
- **Specify Volumes**:
  List specific volume IDs in `MANUAL_VOLUME_IDS` and set `SELECT_ALL_VOLUMES = False`.

- **Adjust Batch Size**:
  Change `MAX_SIMULTANEOUS_BACKUPS` to control how many backups run concurrently.

---

## Developer Notes

### Adding Features

If you need to add functionality (e.g., email notifications or advanced monitoring), consider modifying the `log_alarm` function or integrating additional OpenStack APIs.

---

## License

This script is licensed under the MIT License. Feel free to modify and distribute it as needed.
