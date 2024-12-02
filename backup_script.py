import subprocess
import datetime
import json
import time
from concurrent.futures import ThreadPoolExecutor

# Constants
PROJECT_ID = "your_project_id"  # Replace with your OpenStack project ID
BACKUP_USER_ENV_FILE = "/path/to/backup_user_openrc.sh"  # Replace with the sourced OpenStack environment file
ALARM_FILE = "/path/to/alarm_log.log"  # Replace with your desired alarm log file location
KEEP_DAYS = 7  # Days in one backup chain (1 full + 6 incremental backups)
SELECT_ALL_VOLUMES = False  # Set to True to backup all volumes, False for manual selection
MANUAL_VOLUME_IDS = ["volume_id_1", "volume_id_2", "volume_id_3", "volume_id_4"]  # Replace with your volumes
MAX_SIMULTANEOUS_BACKUPS = 2  # Maximum number of simultaneous backups
STATUS_CHECK_INTERVAL = 30  # Time in seconds between backup status checks

def run_command(command):
    """
    Executes a shell command and returns the output.
    Logs an alarm if the command fails.
    
    Args:
        command (str): The shell command to run.
    
    Returns:
        str or None: The command's output if successful, or None if it fails.
    """
    try:
        result = subprocess.run(command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        log_alarm(f"Command failed: {e.stderr}")
        return None

def log_alarm(message):
    """
    Logs an alarm message to the specified alarm file with a timestamp.
    
    Args:
        message (str): The alarm message to log.
    """
    with open(ALARM_FILE, "a") as file:
        file.write(f"{datetime.datetime.now()}: {message}\n")

def get_volumes():
    """
    Retrieves the list of volumes in the specified project.
    
    Returns:
        list: A list of dictionaries representing the volumes, or an empty list if none are found.
    """
    command = f"openstack volume list --project {PROJECT_ID} -f json"
    output = run_command(command)
    if output is None:
        log_alarm("Failed to retrieve volumes.")
        return []
    return json.loads(output)

def get_backups():
    """
    Retrieves the list of all volume backups available to the current user.
    
    Returns:
        list: A list of dictionaries representing the backups, or an empty list if none are found.
    """
    command = "openstack volume backup list -f json"
    output = run_command(command)
    if output is None:
        log_alarm("Failed to retrieve backups.")
        return []
    return json.loads(output)

def get_backup_details(backup_id):
    """
    Retrieves detailed information about a specific backup.
    
    Args:
        backup_id (str): The ID of the backup.
    
    Returns:
        dict or None: The backup details as a dictionary, or None if the command fails.
    """
    command = f"openstack volume backup show {backup_id} -f json"
    output = run_command(command)
    if output:
        return json.loads(output)
    return None

def create_backup(volume_id, is_incremental, force=False):
    """
    Creates a backup for the specified volume.
    Dynamically determines the backup name based on existing backups for the same day.
    
    Args:
        volume_id (str): The ID of the volume to back up.
        is_incremental (bool): Whether to create an incremental backup.
        force (bool): Whether to force backup for in-use volumes.
    
    Returns:
        str or None: The ID of the created backup, or None if the backup creation fails.
    """
    today_date = datetime.date.today().strftime("%Y-%m-%d")
    
    # Fetch all backups for the current volume
    command = f"openstack volume backup list --volume {volume_id} -f json"
    output = run_command(command)
    if output is None:
        log_alarm(f"Failed to retrieve backups for volume {volume_id}")
        return None
    
    backups = json.loads(output) if output else []
    
    # Check for existing backups with today's date
    existing_backups = [
        b["Name"] for b in backups if b["Name"] and today_date in b["Name"]
    ]
    
    # Determine the next suffix
    if not existing_backups:
        # No backups exist for today; this is the first one
        backup_name = f"backup-{volume_id}-{today_date}"
    else:
        # Determine the next available suffix
        suffixes = [
            int(name.split("(")[-1][:-1]) for name in existing_backups if "(" in name and ")" in name
        ]
        next_suffix = max(suffixes, default=0) + 1
        backup_name = f"backup-{volume_id}-{today_date}({next_suffix})"
    
    # Prepare the backup creation command
    backup_type = "--incremental" if is_incremental else ""
    force_flag = "--force" if force else ""
    command = f"openstack volume backup create {backup_type} {force_flag} --name \"{backup_name}\" {volume_id} -f json"
    
    # Run the backup creation command
    output = run_command(command)
    if output is None:
        log_alarm(f"Failed to create backup for volume {volume_id}")
        return None
    
    # Parse and return the backup ID
    backup_info = json.loads(output)
    print(f"Backup created: {backup_name}")
    return backup_info.get("id")

def check_backup_status(backup_id):
    """
    Checks the status of a specific backup.
    
    Args:
        backup_id (str): The ID of the backup.
    
    Returns:
        str or None: The status of the backup, or None if the command fails.
    """
    details = get_backup_details(backup_id)
    if details:
        return details.get("status")
    return None

def wait_for_backups_to_complete(backup_ids):
    """
    Waits for all backups in a batch to complete before proceeding to the next batch.
    
    Args:
        backup_ids (list): List of backup IDs to monitor.
    """
    while True:
        all_completed = True
        for backup_id in backup_ids:
            status = check_backup_status(backup_id)
            print(f"Debug: Backup {backup_id} status: {status}")
            if status not in ["available", "error"]:
                all_completed = False
                break
        if all_completed:
            print("All backups in the current batch are complete.")
            break
        time.sleep(STATUS_CHECK_INTERVAL)

def filter_volumes(volumes):
    """
    Filters the list of volumes based on the SELECT_ALL_VOLUMES setting.
    
    Args:
        volumes (list): List of all volumes in the project.
    
    Returns:
        list: Filtered list of volumes to back up.
    """
    if SELECT_ALL_VOLUMES:
        print("Debug: Backing up all volumes.")
        return volumes
    filtered_volumes = [v for v in volumes if v["ID"] in MANUAL_VOLUME_IDS]
    print(f"Debug: Filtered volumes: {filtered_volumes}")
    return filtered_volumes

def backup_chain_for_volume(volume, backups):
    """
    Manages the backup chain for a specific volume (full and incremental backups).
    
    Args:
        volume (dict): The volume details.
        backups (list): List of all backups available.
    
    Returns:
        str or None: The ID of the created backup, or None if no backup is created.
    """
    volume_id = volume["ID"]
    status = volume["Status"]

    if status == "error":
        log_alarm(f"Volume {volume_id} is in error state and backup was skipped.")
        return None

    force_flag = status == "in-use"

    # Filter backups associated with this volume
    volume_backups = [
        get_backup_details(b["ID"]) for b in backups if b["ID"] and b["Name"] and b["Name"].startswith(f"backup-{volume_id}")
    ]
    volume_backups = [b for b in volume_backups if b is not None]
    sorted_backups = sorted(volume_backups, key=lambda b: b["created_at"], reverse=True)

    # Identify full backups
    full_backups = [b for b in sorted_backups if not b.get("is_incremental", True)]
    latest_full_backup = full_backups[0] if full_backups else None

    # Count incremental backups in the current chain
    incremental_backups = [
        b for b in sorted_backups if b.get("is_incremental", False) and b["data_timestamp"] >= (latest_full_backup["data_timestamp"] if latest_full_backup else "")]
    chain_length = (1 if latest_full_backup else 0) + len(incremental_backups)

    print(f"Debug: Volume {volume_id} chain length: {chain_length}")

    # Decide whether to create a full or incremental backup
    if chain_length >= 7 or not latest_full_backup:
        print(f"Creating full backup for volume {volume_id}")
        return create_backup(volume_id, is_incremental=False, force=force_flag)
    else:
        print(f"Creating incremental backup for volume {volume_id}")
        return create_backup(volume_id, is_incremental=True, force=force_flag)

def backup_chain(volumes, backups):
    """
    Processes backups in batches, ensuring previous backups complete before starting new ones.
    
    Args:
        volumes (list): List of volumes to back up.
        backups (list): List of all existing backups.
    """
    for i in range(0, len(volumes), MAX_SIMULTANEOUS_BACKUPS):
        batch = volumes[i:i + MAX_SIMULTANEOUS_BACKUPS]
        print(f"Processing batch: {[volume['ID'] for volume in batch]}")

        # Start backups for the current batch
        backup_ids = []
        for volume in batch:
            backup_id = backup_chain_for_volume(volume, backups)
            if backup_id:
                backup_ids.append(backup_id)

        # Wait for backups in the current batch to complete
        if backup_ids:
            print(f"Waiting for backups to complete: {backup_ids}")
            wait_for_backups_to_complete(backup_ids)

def backup_job():
    """
    Main function to execute the backup job.
    Sources the OpenStack environment, fetches volumes, and manages the backup process.
    """
    run_command(f"source {BACKUP_USER_ENV_FILE}")  # Source the OpenStack environment for backup_user

    volumes = get_volumes()
    if not volumes:
        print("No volumes found in the project.")
        return

    volumes = filter_volumes(volumes)  # Apply volume filtering logic
    backups = get_backups()

    # Process backups with batch control
    backup_chain(volumes, backups)

if __name__ == "__main__":
    print("Starting backup process...")
    backup_job()
    print("Backup process completed.")
