#!/usr/bin/env python3
"""
LVM Manager CLI - Interactive user interface for LVM management
Simple and guided interface for safe LVM operations
"""

import sys
import os
import json
from typing import List, Dict, Any, Optional
import argparse
from datetime import datetime

# Import the LVM manager
from lvm_manager_en import LVMManager, LVMError, LVMSafetyError

class LVMCli:
    """Command line interface for LVM Manager"""

    def __init__(self):
        self.lvm = LVMManager()
        self.colors = {
            'red': '\033[91m',
            'green': '\033[92m',
            'yellow': '\033[93m',
            'blue': '\033[94m',
            'magenta': '\033[95m',
            'cyan': '\033[96m',
            'white': '\033[97m',
            'bold': '\033[1m',
            'end': '\033[0m'
        }

    def colorize(self, text: str, color: str) -> str:
        """Add colors to text if terminal supports them"""
        if os.isatty(sys.stdout.fileno()):
            return f"{self.colors.get(color, '')}{text}{self.colors['end']}"
        return text

    def print_header(self, title: str) -> None:
        """Print a colored header"""
        print(f"\n{self.colorize('=' * 60, 'cyan')}")
        print(f"{self.colorize(title.center(60), 'bold')}")
        print(f"{self.colorize('=' * 60, 'cyan')}")

    def print_warning(self, message: str) -> None:
        """Print a warning message"""
        print(f"{self.colorize('⚠️  WARNING:', 'yellow')} {message}")

    def print_error(self, message: str) -> None:
        """Print an error message"""
        print(f"{self.colorize('❌ ERROR:', 'red')} {message}")

    def print_success(self, message: str) -> None:
        """Print a success message"""
        print(f"{self.colorize('✅ SUCCESS:', 'green')} {message}")

    def print_info(self, message: str) -> None:
        """Print an info message"""
        print(f"{self.colorize('ℹ️  INFO:', 'blue')} {message}")

    def confirm_action(self, message: str, default: bool = False) -> bool:
        """Request confirmation from user"""
        default_text = "Y/n" if default else "y/N"
        response = input(f"{self.colorize('❓', 'yellow')} {message} [{default_text}]: ").strip().lower()

        if not response:
            return default

        return response in ['y', 'yes']

    def select_from_list(self, items: List[Dict], title: str, display_key: str, return_key: str = None) -> Optional[Any]:
        """Allow user to select from a list"""
        if not items:
            self.print_info("No items available")
            return None

        print(f"\n{self.colorize(title, 'bold')}")
        for i, item in enumerate(items):
            print(f"{i + 1}. {item[display_key]}")

        try:
            choice = int(input(f"\nSelect (1-{len(items)}) or 0 to cancel: "))
            if choice == 0:
                return None
            if 1 <= choice <= len(items):
                return items[choice - 1].get(return_key or display_key)
            else:
                self.print_error("Invalid selection")
                return None
        except ValueError:
            self.print_error("Please enter a valid number")
            return None

    def get_size_input(self, prompt: str) -> str:
        """Get size input with validation"""
        while True:
            size = input(f"{prompt} (e.g., 10G, 500M, 2T): ").strip()
            if not size:
                continue

            # Format validation
            import re
            if re.match(r'^\d+(\.\d+)?[kmgtKMGT]?[bB]?$', size):
                return size
            else:
                self.print_error("Invalid format. Use: 10G, 500M, 2T, etc.")

    def show_system_overview(self) -> None:
        """Show system overview"""
        self.print_header("LVM SYSTEM OVERVIEW")

        try:
            overview = self.lvm.get_system_overview()

            # Available disks
            print(f"\n{self.colorize('📀 AVAILABLE DISKS:', 'bold')}")
            disks = overview['available_disks']
            if disks:
                for disk in disks:
                    status = "✅ Available" if disk['is_available'] else "❌ In use"
                    print(f"  {disk['name']} ({disk['size']}) - {status}")
            else:
                print("  No disks found")

            # Physical Volumes
            print(f"\n{self.colorize('🔧 PHYSICAL VOLUMES:', 'bold')}")
            pvs = overview['physical_volumes']
            if pvs:
                for pv in pvs:
                    vg = pv.get('vg_name', 'Unassigned')
                    print(f"  {pv['pv_name']} -> VG: {vg} ({pv.get('pv_size', 'N/A')})")
            else:
                print("  No Physical Volumes found")

            # Volume Groups
            print(f"\n{self.colorize('📦 VOLUME GROUPS:', 'bold')}")
            vgs = overview['volume_groups']
            if vgs:
                for vg in vgs:
                    free = vg.get('vg_free', '0')
                    size = vg.get('vg_size', 'N/A')
                    print(f"  {vg['vg_name']}: {size} total, {free} free")
            else:
                print("  No Volume Groups found")

            # Logical Volumes
            print(f"\n{self.colorize('💾 LOGICAL VOLUMES:', 'bold')}")
            lvs = overview['logical_volumes']
            if lvs:
                for lv in lvs:
                    print(f"  {lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})")
            else:
                print("  No Logical Volumes found")

        except Exception as e:
            self.print_error(f"Error retrieving overview: {e}")

    def wizard_create_pv(self) -> None:
        """Wizard for creating Physical Volumes"""
        self.print_header("CREATE PHYSICAL VOLUME")

        try:
            # Show available disks
            disks = self.lvm.discover_available_disks()
            available_disks = [d for d in disks if d['is_available']]

            if not available_disks:
                self.print_info("No disks available for PV creation")
                return

            print(f"\n{self.colorize('Available disks:', 'bold')}")
            for i, disk in enumerate(available_disks):
                print(f"{i + 1}. {disk['name']} ({disk['size']})")

            choice = self.select_from_list(available_disks, "Select disk for PV:", 'name', 'name')
            if not choice:
                return

            # Confirmation
            if not self.confirm_action(f"Create PV on {choice}? All data will be lost!"):
                self.print_info("Operation cancelled")
                return

            # Creation
            self.lvm.create_physical_volume(choice, force=True)
            self.print_success(f"Physical Volume created on {choice}")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_vg(self) -> None:
        """Wizard for creating Volume Groups"""
        self.print_header("CREATE VOLUME GROUP")

        try:
            # List available PVs (not in use)
            all_pvs = self.lvm.list_physical_volumes()
            available_pvs = [pv for pv in all_pvs if not pv.get('vg_name')]

            if not available_pvs:
                self.print_info("No Physical Volumes available")
                return

            # VG name
            vg_name = input("Volume Group name: ").strip()
            if not vg_name:
                self.print_error("Name required")
                return

            # PV selection
            print(f"\n{self.colorize('Available Physical Volumes:', 'bold')}")
            selected_pvs = []

            for pv in available_pvs:
                if self.confirm_action(f"Include {pv['pv_name']} ({pv.get('pv_size', 'N/A')})?"):
                    selected_pvs.append(pv['pv_name'])

            if not selected_pvs:
                self.print_error("At least one PV must be selected")
                return

            # PE Size
            pe_size = input("Physical Extent size (default: 4m): ").strip() or "4m"

            # Confirmation
            print(f"\n{self.colorize('VG Configuration:', 'bold')}")
            print(f"Name: {vg_name}")
            print(f"PVs: {', '.join(selected_pvs)}")
            print(f"PE Size: {pe_size}")

            if not self.confirm_action("Confirm creation?"):
                self.print_info("Operation cancelled")
                return

            # Creation
            self.lvm.create_volume_group(vg_name, selected_pvs, pe_size)
            self.print_success(f"Volume Group {vg_name} created")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_extend_vg(self) -> None:
        """Wizard for extending Volume Groups"""
        self.print_header("EXTEND VOLUME GROUP")

        try:
            # Select existing VG
            vgs = self.lvm.list_volume_groups()
            if not vgs:
                self.print_info("No Volume Groups found")
                return

            vg_name = self.select_from_list(vgs, "Select Volume Group to extend:", 'vg_name', 'vg_name')
            if not vg_name:
                return

            # Available PVs
            all_pvs = self.lvm.list_physical_volumes()
            available_pvs = [pv for pv in all_pvs if not pv.get('vg_name')]

            if not available_pvs:
                self.print_info("No Physical Volumes available for extension")
                return

            # PV selection
            selected_pvs = []
            for pv in available_pvs:
                if self.confirm_action(f"Add {pv['pv_name']} ({pv.get('pv_size', 'N/A')})?"):
                    selected_pvs.append(pv['pv_name'])

            if not selected_pvs:
                self.print_error("At least one PV must be selected")
                return

            # Confirmation
            if not self.confirm_action(f"Extend VG {vg_name} with {', '.join(selected_pvs)}?"):
                self.print_info("Operation cancelled")
                return

            # Extension
            self.lvm.extend_volume_group(vg_name, selected_pvs)
            self.print_success(f"Volume Group {vg_name} extended")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_lv(self) -> None:
        """Wizard for creating Logical Volumes"""
        self.print_header("CREATE LOGICAL VOLUME")

        try:
            # Select VG
            vgs = self.lvm.list_volume_groups()
            if not vgs:
                self.print_info("No Volume Groups found")
                return

            vg_name = self.select_from_list(vgs, "Select Volume Group:", 'vg_name', 'vg_name')
            if not vg_name:
                return

            # LV name
            lv_name = input("Logical Volume name: ").strip()
            if not lv_name:
                self.print_error("Name required")
                return

            # Size
            size = self.get_size_input("LV size")

            # Filesystem
            filesystems = ['ext4', 'ext3', 'xfs', 'btrfs', 'none']
            print(f"\n{self.colorize('Filesystem:', 'bold')}")
            for i, fs in enumerate(filesystems):
                print(f"{i + 1}. {fs}")

            try:
                fs_choice = int(input("Select filesystem (default: ext4): ") or "1")
                filesystem = filesystems[fs_choice - 1] if 1 <= fs_choice <= len(filesystems) else 'ext4'
            except (ValueError, IndexError):
                filesystem = 'ext4'

            if filesystem == 'none':
                filesystem = None

            # Confirmation
            print(f"\n{self.colorize('LV Configuration:', 'bold')}")
            print(f"VG: {vg_name}")
            print(f"Name: {lv_name}")
            print(f"Size: {size}")
            print(f"Filesystem: {filesystem or 'None'}")

            if not self.confirm_action("Confirm creation?"):
                self.print_info("Operation cancelled")
                return

            # Creation
            self.lvm.create_logical_volume(vg_name, lv_name, size, filesystem)
            self.print_success(f"Logical Volume {vg_name}/{lv_name} created")

            if filesystem:
                mount_point = f"/mnt/{lv_name}"
                self.print_info(f"You can mount the volume with:")
                self.print_info(f"mkdir -p {mount_point}")
                self.print_info(f"mount /dev/{vg_name}/{lv_name} {mount_point}")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_extend_lv(self) -> None:
        """Wizard for extending Logical Volumes"""
        self.print_header("EXTEND LOGICAL VOLUME")

        try:
            # Select LV
            lvs = self.lvm.list_logical_volumes()
            if not lvs:
                self.print_info("No Logical Volumes found")
                return

            # Create display list for LVs
            lv_display = []
            for lv in lvs:
                display_name = f"{lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})"
                lv_display.append({
                    'display': display_name,
                    'vg_name': lv['vg_name'],
                    'lv_name': lv['lv_name']
                })

            selected = self.select_from_list(lv_display, "Select Logical Volume:", 'display')
            if not selected:
                return

            vg_name = selected['vg_name']
            lv_name = selected['lv_name']

            # New size
            new_size = self.get_size_input("New total size")

            # Resize filesystem
            resize_fs = self.confirm_action("Automatically resize filesystem?", default=True)

            # Confirmation
            print(f"\n{self.colorize('Extension configuration:', 'bold')}")
            print(f"LV: {vg_name}/{lv_name}")
            print(f"New size: {new_size}")
            print(f"Resize filesystem: {'Yes' if resize_fs else 'No'}")

            if not self.confirm_action("Confirm extension?"):
                self.print_info("Operation cancelled")
                return

            # Extension
            self.lvm.extend_logical_volume(vg_name, lv_name, new_size, resize_fs)
            self.print_success(f"Logical Volume {vg_name}/{lv_name} extended")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_snapshot(self) -> None:
        """Wizard for creating snapshots"""
        self.print_header("CREATE SNAPSHOT")

        try:
            # Select LV for snapshot
            lvs = self.lvm.list_logical_volumes()
            if not lvs:
                self.print_info("No Logical Volumes found")
                return

            lv_display = []
            for lv in lvs:
                display_name = f"{lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})"
                lv_display.append({
                    'display': display_name,
                    'vg_name': lv['vg_name'],
                    'lv_name': lv['lv_name']
                })

            selected = self.select_from_list(lv_display, "Select LV for snapshot:", 'display')
            if not selected:
                return

            vg_name = selected['vg_name']
            lv_name = selected['lv_name']

            # Snapshot name
            snapshot_name = input(f"Snapshot name (default: {lv_name}_snap): ").strip()
            if not snapshot_name:
                snapshot_name = f"{lv_name}_snap"

            # Snapshot size
            size = self.get_size_input("Snapshot size (suggested: 20% of original LV)")

            # Confirmation
            print(f"\n{self.colorize('Snapshot configuration:', 'bold')}")
            print(f"Original LV: {vg_name}/{lv_name}")
            print(f"Snapshot name: {snapshot_name}")
            print(f"Size: {size}")

            if not self.confirm_action("Confirm snapshot creation?"):
                self.print_info("Operation cancelled")
                return

            # Creation
            self.lvm.create_snapshot(vg_name, lv_name, snapshot_name, size)
            self.print_success(f"Snapshot {snapshot_name} created")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def toggle_dry_run(self) -> None:
        """Toggle dry run mode"""
        current = self.lvm.dry_run
        self.lvm.set_dry_run(not current)
        status = "ENABLED" if not current else "DISABLED"
        self.print_info(f"Dry Run Mode: {status}")

    def show_menu(self) -> None:
        """Show main menu"""
        self.print_header("LVM MANAGER - MAIN MENU")

        dry_run_status = self.colorize("🔒 DRY RUN", "yellow") if self.lvm.dry_run else self.colorize("🚨 LIVE", "red")
        print(f"Mode: {dry_run_status}")

        menu_options = [
            ("1", "System Overview", self.show_system_overview),
            ("2", "Create Physical Volume", self.wizard_create_pv),
            ("3", "Create Volume Group", self.wizard_create_vg),
            ("4", "Extend Volume Group", self.wizard_extend_vg),
            ("5", "Create Logical Volume", self.wizard_create_lv),
            ("6", "Extend Logical Volume", self.wizard_extend_lv),
            ("7", "Create Snapshot", self.wizard_create_snapshot),
            ("8", "Toggle Dry Run", self.toggle_dry_run),
            ("0", "Exit", None)
        ]

        print()
        for key, description, _ in menu_options:
            print(f"{self.colorize(key, 'cyan')}. {description}")

        return menu_options

    def run(self) -> None:
        """Run interactive interface"""
        try:
            while True:
                menu_options = self.show_menu()

                choice = input(f"\n{self.colorize('Select option:', 'bold')} ").strip()

                if choice == "0":
                    self.print_info("Goodbye!")
                    break

                # Find and execute option
                option_found = False
                for key, _, function in menu_options:
                    if choice == key and function:
                        print()
                        function()
                        input(f"\n{self.colorize('Press ENTER to continue...', 'cyan')}")
                        option_found = True
                        break

                if not option_found and choice != "0":
                    self.print_error("Invalid option")

        except KeyboardInterrupt:
            print(f"\n{self.colorize('Operation interrupted by user', 'yellow')}")
        except Exception as e:
            self.print_error(f"Unexpected error: {e}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="LVM Manager - Safe LVM partition management")
    parser.add_argument("--no-dry-run", action="store_true", help="Disable dry run mode")
    parser.add_argument("--overview", action="store_true", help="Show system overview only")

    args = parser.parse_args()

    try:
        cli = LVMCli()

        if args.no_dry_run:
            cli.lvm.set_dry_run(False)

        if args.overview:
            cli.show_system_overview()
        else:
            cli.run()

    except KeyboardInterrupt:
        print("\nOperation interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()