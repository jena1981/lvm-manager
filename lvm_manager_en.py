#!/usr/bin/env python3
"""
LVM Manager Tool - Complete and secure LVM partition management
Created to simplify LVM management with advanced security controls
"""

import os
import sys
import json
import subprocess
import re
import shutil
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from pathlib import Path
import time

class LVMError(Exception):
    """Custom exception for LVM errors"""
    pass

class LVMSafetyError(Exception):
    """Exception for safety rule violations"""
    pass

class LVMManager:
    """Complete and secure LVM operations management"""

    def __init__(self):
        self.dry_run = True
        self.backup_dir = "/var/backups/lvm-manager"
        self.log_file = "/var/log/lvm-manager.log"
        self.config_backup = f"{self.backup_dir}/lvm_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        # Safety checks
        self._check_root_privileges()
        self._ensure_backup_directory()
        self._backup_current_config()

    def _check_root_privileges(self) -> None:
        """Verify that the tool is run with root privileges"""
        if os.geteuid() != 0:
            raise LVMError("The tool must be run with root privileges")

    def _ensure_backup_directory(self) -> None:
        """Ensure backup directory exists"""
        try:
            Path(self.backup_dir).mkdir(parents=True, exist_ok=True)
            Path(os.path.dirname(self.log_file)).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise LVMError(f"Unable to create backup directory: {e}")

    def _log(self, message: str, level: str = "INFO") -> None:
        """Log operations with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] [{level}] {message}\n"

        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry)
        except Exception:
            pass

        print(f"[{level}] {message}")

    def _run_command(self, command: List[str], dry_run_check: bool = True) -> Tuple[bool, str, str]:
        """Execute a command with safety checks"""
        cmd_str = ' '.join(command)

        if dry_run_check and self.dry_run:
            self._log(f"DRY RUN: {cmd_str}", "DEBUG")
            return True, f"DRY RUN: {cmd_str}", ""

        self._log(f"Executing: {cmd_str}")

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode == 0:
                self._log(f"Command completed successfully")
                return True, result.stdout, result.stderr
            else:
                self._log(f"Command failed with code {result.returncode}: {result.stderr}", "ERROR")
                return False, result.stdout, result.stderr

        except subprocess.TimeoutExpired:
            self._log(f"Command timeout: {cmd_str}", "ERROR")
            return False, "", "Command timeout"
        except Exception as e:
            self._log(f"Error executing command: {e}", "ERROR")
            return False, "", str(e)

    def _backup_current_config(self) -> None:
        """Backup current LVM configuration"""
        try:
            config = {
                'timestamp': datetime.now().isoformat(),
                'physical_volumes': self.list_physical_volumes(),
                'volume_groups': self.list_volume_groups(),
                'logical_volumes': self.list_logical_volumes(),
                'block_devices': self.discover_available_disks()
            }

            with open(self.config_backup, 'w') as f:
                json.dump(config, f, indent=2)

            self._log(f"Configuration backup saved to: {self.config_backup}")
        except Exception as e:
            self._log(f"Error backing up configuration: {e}", "WARNING")

    def discover_available_disks(self) -> List[Dict[str, Any]]:
        """Automatic discovery of available disks"""
        self._log("Discovering available disks...")

        success, output, error = self._run_command(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE'], False)

        if not success:
            raise LVMError(f"Error discovering disks: {error}")

        try:
            data = json.loads(output)
            available_disks = []

            for device in data.get('blockdevices', []):
                if device.get('type') == 'disk':
                    disk_info = {
                        'name': f"/dev/{device['name']}",
                        'size': device['size'],
                        'type': device['type'],
                        'mountpoint': device.get('mountpoint'),
                        'fstype': device.get('fstype'),
                        'children': device.get('children', []),
                        'is_available': self._is_disk_available_for_lvm(device)
                    }
                    available_disks.append(disk_info)

            return available_disks

        except json.JSONDecodeError:
            raise LVMError("Error parsing lsblk output")

    def _is_disk_available_for_lvm(self, device: Dict) -> bool:
        """Check if a disk is available for LVM use"""
        if device.get('mountpoint'):
            return False

        if device.get('fstype') and device['fstype'] not in ['LVM2_member', None]:
            return False

        children = device.get('children', [])
        for child in children:
            if child.get('mountpoint') or (child.get('fstype') and child['fstype'] != 'LVM2_member'):
                return False

        return True

    def list_physical_volumes(self) -> List[Dict[str, str]]:
        """List all Physical Volumes"""
        success, output, error = self._run_command(['pvs', '--reportformat', 'json'], False)

        if not success:
            if "No physical volumes found" in error:
                return []
            raise LVMError(f"Error listing PVs: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('pv', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def list_volume_groups(self) -> List[Dict[str, str]]:
        """List all Volume Groups"""
        success, output, error = self._run_command(['vgs', '--reportformat', 'json'], False)

        if not success:
            if "No volume groups found" in error:
                return []
            raise LVMError(f"Error listing VGs: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('vg', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def list_logical_volumes(self) -> List[Dict[str, str]]:
        """List all Logical Volumes"""
        success, output, error = self._run_command(['lvs', '--reportformat', 'json'], False)

        if not success:
            if "No logical volumes found" in error:
                return []
            raise LVMError(f"Error listing LVs: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('lv', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def create_physical_volume(self, device: str, force: bool = False) -> bool:
        """Create a Physical Volume with safety checks"""
        self._log(f"Creating PV on {device}")

        if not self._validate_device_path(device):
            raise LVMSafetyError(f"Invalid device path: {device}")

        if not self._device_exists(device):
            raise LVMSafetyError(f"Device does not exist: {device}")

        if not force and not self._confirm_device_safe(device):
            raise LVMSafetyError(f"Device {device} contains data. Use force=True to overwrite")

        command = ['pvcreate']
        if force:
            command.append('-ff')
        command.append(device)

        success, output, error = self._run_command(command)

        if success:
            self._log(f"PV created successfully on {device}")
            return True
        else:
            raise LVMError(f"Error creating PV: {error}")

    def create_volume_group(self, vg_name: str, devices: List[str], pe_size: str = "4m") -> bool:
        """Create a Volume Group"""
        self._log(f"Creating VG {vg_name} with devices {devices}")

        if not self._validate_vg_name(vg_name):
            raise LVMSafetyError(f"Invalid VG name: {vg_name}")

        if self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} already exists")

        for device in devices:
            if not self._is_pv(device):
                raise LVMSafetyError(f"Device {device} is not a valid PV")

        command = ['vgcreate', '-s', pe_size, vg_name] + devices
        success, output, error = self._run_command(command)

        if success:
            self._log(f"VG {vg_name} created successfully")
            return True
        else:
            raise LVMError(f"Error creating VG: {error}")

    def extend_volume_group(self, vg_name: str, devices: List[str]) -> bool:
        """Extend a Volume Group by adding PVs"""
        self._log(f"Extending VG {vg_name} with devices {devices}")

        if not self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} does not exist")

        for device in devices:
            if not self._is_pv(device):
                raise LVMSafetyError(f"Device {device} is not a valid PV")
            if self._pv_in_use(device):
                raise LVMSafetyError(f"PV {device} is already in use")

        command = ['vgextend', vg_name] + devices
        success, output, error = self._run_command(command)

        if success:
            self._log(f"VG {vg_name} extended successfully")
            return True
        else:
            raise LVMError(f"Error extending VG: {error}")

    def create_logical_volume(self, vg_name: str, lv_name: str, size: str, filesystem: str = "ext4") -> bool:
        """Create a Logical Volume with filesystem"""
        self._log(f"Creating LV {lv_name} of {size} in VG {vg_name}")

        if not self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} does not exist")

        if not self._validate_lv_name(lv_name):
            raise LVMSafetyError(f"Invalid LV name: {lv_name}")

        if self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {lv_name} already exists in VG {vg_name}")

        if not self._validate_size_format(size):
            raise LVMSafetyError(f"Invalid size format: {size}")

        command = ['lvcreate', '-L', size, '-n', lv_name, vg_name]
        success, output, error = self._run_command(command)

        if not success:
            raise LVMError(f"Error creating LV: {error}")

        if filesystem and not self.dry_run:
            self._create_filesystem(f"/dev/{vg_name}/{lv_name}", filesystem)

        self._log(f"LV {lv_name} created successfully")
        return True

    def extend_logical_volume(self, vg_name: str, lv_name: str, new_size: str, resize_fs: bool = True) -> bool:
        """Extend a Logical Volume and optionally the filesystem"""
        self._log(f"Extending LV {vg_name}/{lv_name} to {new_size}")

        if not self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {vg_name}/{lv_name} does not exist")

        if not self._validate_size_format(new_size):
            raise LVMSafetyError(f"Invalid size format: {new_size}")

        lv_path = f"/dev/{vg_name}/{lv_name}"

        if not self._check_vg_free_space(vg_name, new_size):
            raise LVMSafetyError(f"Insufficient space in VG {vg_name}")

        if resize_fs:
            command = ['lvextend', '-r', '-L', new_size, lv_path]
        else:
            command = ['lvextend', '-L', new_size, lv_path]

        success, output, error = self._run_command(command)

        if success:
            self._log(f"LV {vg_name}/{lv_name} extended successfully")
            return True
        else:
            raise LVMError(f"Error extending LV: {error}")

    def create_snapshot(self, vg_name: str, lv_name: str, snapshot_name: str, size: str) -> bool:
        """Create a snapshot of a Logical Volume"""
        self._log(f"Creating snapshot {snapshot_name} of {vg_name}/{lv_name}")

        if not self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {vg_name}/{lv_name} does not exist")

        if self._lv_exists(vg_name, snapshot_name):
            raise LVMSafetyError(f"Snapshot {snapshot_name} already exists")

        command = ['lvcreate', '-L', size, '-s', '-n', snapshot_name, f"/dev/{vg_name}/{lv_name}"]
        success, output, error = self._run_command(command)

        if success:
            self._log(f"Snapshot {snapshot_name} created successfully")
            return True
        else:
            raise LVMError(f"Error creating snapshot: {error}")

    def _validate_device_path(self, device: str) -> bool:
        """Validate device path"""
        return re.match(r'^/dev/[a-zA-Z0-9_/]+$', device) is not None

    def _device_exists(self, device: str) -> bool:
        """Check if device exists"""
        return Path(device).exists()

    def _confirm_device_safe(self, device: str) -> bool:
        """Check if device is safe to use"""
        success, output, error = self._run_command(['file', '-s', device], False)

        if success and 'data' in output.lower():
            return True

        success, output, error = self._run_command(['blkid', device], False)
        return not success

    def _validate_vg_name(self, name: str) -> bool:
        """Validate Volume Group name"""
        return re.match(r'^[a-zA-Z0-9_.-]+$', name) is not None and len(name) <= 128

    def _validate_lv_name(self, name: str) -> bool:
        """Validate Logical Volume name"""
        return re.match(r'^[a-zA-Z0-9_.-]+$', name) is not None and len(name) <= 128

    def _validate_size_format(self, size: str) -> bool:
        """Validate size format"""
        return re.match(r'^\d+(\.\d+)?[kmgtKMGT]?[bB]?$', size) is not None

    def _vg_exists(self, vg_name: str) -> bool:
        """Check if a Volume Group exists"""
        success, output, error = self._run_command(['vgs', vg_name], False)
        return success

    def _lv_exists(self, vg_name: str, lv_name: str) -> bool:
        """Check if a Logical Volume exists"""
        success, output, error = self._run_command(['lvs', f"{vg_name}/{lv_name}"], False)
        return success

    def _is_pv(self, device: str) -> bool:
        """Check if a device is a Physical Volume"""
        success, output, error = self._run_command(['pvs', device], False)
        return success

    def _pv_in_use(self, device: str) -> bool:
        """Check if a PV is already in use"""
        pvs = self.list_physical_volumes()
        for pv in pvs:
            if pv.get('pv_name') == device and pv.get('vg_name'):
                return True
        return False

    def _check_vg_free_space(self, vg_name: str, required_size: str) -> bool:
        """Check free space in Volume Group"""
        success, output, error = self._run_command(['vgs', '--units', 'b', '--noheadings', '-o', 'vg_free', vg_name], False)

        if not success:
            return False

        try:
            free_bytes = int(output.strip().replace('B', ''))
            required_bytes = self._size_to_bytes(required_size)
            return free_bytes >= required_bytes
        except:
            return False

    def _size_to_bytes(self, size: str) -> int:
        """Convert size to bytes"""
        size = size.upper().replace('B', '')

        multipliers = {
            'K': 1024, 'M': 1024**2, 'G': 1024**3, 'T': 1024**4
        }

        if size[-1] in multipliers:
            return int(float(size[:-1]) * multipliers[size[-1]])
        else:
            return int(size)

    def _create_filesystem(self, device: str, fstype: str) -> bool:
        """Create filesystem on device"""
        self._log(f"Creating {fstype} filesystem on {device}")

        fs_commands = {
            'ext4': ['mkfs.ext4', '-F'],
            'ext3': ['mkfs.ext3', '-F'],
            'xfs': ['mkfs.xfs', '-f'],
            'btrfs': ['mkfs.btrfs', '-f']
        }

        if fstype not in fs_commands:
            raise LVMSafetyError(f"Filesystem {fstype} not supported")

        command = fs_commands[fstype] + [device]
        success, output, error = self._run_command(command)

        if success:
            self._log(f"Filesystem {fstype} created successfully")
            return True
        else:
            raise LVMError(f"Error creating filesystem: {error}")

    def get_system_overview(self) -> Dict[str, Any]:
        """Complete LVM system overview"""
        return {
            'available_disks': self.discover_available_disks(),
            'physical_volumes': self.list_physical_volumes(),
            'volume_groups': self.list_volume_groups(),
            'logical_volumes': self.list_logical_volumes(),
            'timestamp': datetime.now().isoformat()
        }

    def set_dry_run(self, enabled: bool) -> None:
        """Enable/disable dry run mode"""
        self.dry_run = enabled
        self._log(f"Dry run mode: {'ENABLED' if enabled else 'DISABLED'}")


def main():
    """Main function for testing"""
    try:
        lvm = LVMManager()

        print("=== LVM Manager Tool ===")
        print(f"Dry Run Mode: {lvm.dry_run}")
        print(f"Backup Directory: {lvm.backup_dir}")
        print(f"Log File: {lvm.log_file}")

        overview = lvm.get_system_overview()

        print("\n=== System Overview ===")
        print(f"Available Disks: {len(overview['available_disks'])}")
        print(f"Physical Volumes: {len(overview['physical_volumes'])}")
        print(f"Volume Groups: {len(overview['volume_groups'])}")
        print(f"Logical Volumes: {len(overview['logical_volumes'])}")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()