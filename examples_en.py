#!/usr/bin/env python3
"""
Practical usage examples for LVM Manager Tool
Shows real-world LVM configuration and management scenarios
"""

from lvm_manager_en import LVMManager, LVMError, LVMSafetyError
from lvm_utils_en import LVMUtils, quick_setup

def example_database_server():
    """Example: Database server setup"""
    print("=== EXAMPLE: Database Server Setup ===")
    print("Optimal configuration for database server with data/logs separation")
    print()

    # Example code (in dry-run mode for demo)
    example_code = '''
# 1. Initialize LVM manager
lvm = LVMManager()
lvm.set_dry_run(False)  # Only after verifying configuration!

# 2. Prepare disks for database
database_disks = ["/dev/sdb", "/dev/sdc"]  # Two disks for performance
for disk in database_disks:
    lvm.create_physical_volume(disk, force=True)

# 3. Create Volume Group for database
lvm.create_volume_group("vg_database", database_disks)

# 4. Create optimized Logical Volumes
lvm.create_logical_volume("vg_database", "lv_data", "80G", "ext4")
lvm.create_logical_volume("vg_database", "lv_logs", "20G", "ext4")
lvm.create_logical_volume("vg_database", "lv_backup", "30G", "ext4")
lvm.create_logical_volume("vg_database", "lv_temp", "10G", "ext4")

# 5. Create snapshot for backup
lvm.create_snapshot("vg_database", "lv_data", "backup_snap", "15G")

print("Database server setup completed!")
'''
    print(example_code)

def example_web_server():
    """Example: Web server setup"""
    print("=== EXAMPLE: Web Server Setup ===")
    print("Configuration for web server with dynamic storage management")
    print()

    example_code = '''
# Quick setup for web server
web_config = [
    {"name": "www", "size": "50G", "filesystem": "ext4"},
    {"name": "logs", "size": "20G", "filesystem": "ext4"},
    {"name": "cache", "size": "10G", "filesystem": "ext4"},
    {"name": "uploads", "size": "30G", "filesystem": "ext4"}
]

# Automatic setup
success = quick_setup("/dev/sdb", "vg_web", web_config)

if success:
    print("Web server configured successfully!")

    # Mount the volumes
    mount_commands = [
        "mkdir -p /var/www /var/log/web /var/cache/web /var/uploads",
        "mount /dev/vg_web/www /var/www",
        "mount /dev/vg_web/logs /var/log/web",
        "mount /dev/vg_web/cache /var/cache/web",
        "mount /dev/vg_web/uploads /var/uploads"
    ]

    for cmd in mount_commands:
        print(f"Execute: {cmd}")
'''
    print(example_code)

def example_expansion():
    """Example: Existing system expansion"""
    print("=== EXAMPLE: System Expansion ===")
    print("How to expand an existing LVM system by adding storage")
    print()

    example_code = '''
lvm = LVMManager()
lvm.set_dry_run(False)

# 1. Add new disk to system
new_disk = "/dev/sdd"
lvm.create_physical_volume(new_disk, force=True)

# 2. Extend existing Volume Group
existing_vg = "vg_data"
lvm.extend_volume_group(existing_vg, [new_disk])

# 3. Expand Logical Volume that needs more space
lvm.extend_logical_volume(existing_vg, "lv_home", "200G", resize_fs=True)

# 4. Verify result
utils = LVMUtils(lvm)
analysis = utils.analyze_performance(existing_vg)
print(f"Performance analysis: {analysis['recommendations']}")
'''
    print(example_code)

def example_backup_strategy():
    """Example: Backup strategy with snapshots"""
    print("=== EXAMPLE: Backup with Snapshots ===")
    print("Safe backup strategy using LVM snapshots")
    print()

    example_code = '''
import time
from datetime import datetime

def backup_with_snapshot(vg_name, lv_name, backup_dir):
    """Safe backup with snapshot"""
    lvm = LVMManager()

    # 1. Create snapshot
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    snapshot_name = f"{lv_name}_backup_{timestamp}"

    try:
        # Snapshot at 20% of original LV size
        lvm.create_snapshot(vg_name, lv_name, snapshot_name, "10G")

        # 2. Mount snapshot for backup
        snapshot_path = f"/dev/{vg_name}/{snapshot_name}"
        mount_point = f"/mnt/backup_{timestamp}"

        # Backup commands
        backup_commands = [
            f"mkdir -p {mount_point}",
            f"mount {snapshot_path} {mount_point}",
            f"rsync -av {mount_point}/ {backup_dir}/",
            f"umount {mount_point}",
            f"rmdir {mount_point}"
        ]

        for cmd in backup_commands:
            print(f"Executing: {cmd}")
            # subprocess.run(cmd.split())

        # 3. Remove snapshot after backup
        lvm.remove_logical_volume(vg_name, snapshot_name)
        print(f"Backup completed: {backup_dir}")

    except Exception as e:
        print(f"Backup error: {e}")
        # Cleanup snapshot on error
        try:
            lvm.remove_logical_volume(vg_name, snapshot_name)
        except:
            pass

# Usage example
backup_with_snapshot("vg_data", "lv_database", "/backup/database")
'''
    print(example_code)

def example_monitoring():
    """Example: Monitoring and maintenance"""
    print("=== EXAMPLE: System Monitoring ===")
    print("How to monitor and maintain an LVM system in production")
    print()

    example_code = '''
def daily_maintenance():
    """Daily LVM system maintenance"""
    lvm = LVMManager()
    utils = LVMUtils(lvm)

    print("=== LVM Maintenance ===")

    # 1. Configuration validation
    validation = utils.validate_configuration()
    print(f"System status: {validation['status']}")

    if validation['issues']:
        print("⚠️  Issues found:")
        for issue in validation['issues']:
            print(f"  - {issue}")

    # 2. Space check
    warnings = utils.monitor_space_usage(threshold_percent=85)
    if warnings:
        print("⚠️  Space nearly exhausted:")
        for warning in warnings:
            print(f"  - {warning['name']}: {warning['usage_percent']}%")

    # 3. Performance analysis
    vgs = lvm.list_volume_groups()
    for vg in vgs:
        analysis = utils.analyze_performance(vg['vg_name'])
        if analysis['recommendations']:
            print(f"📊 Recommendations for {vg['vg_name']}:")
            for rec in analysis['recommendations']:
                print(f"  - {rec}")

    # 4. Metadata backup
    backup_file = utils.backup_metadata("/var/backups/lvm-manager")
    print(f"✅ Metadata backup: {backup_file}")

    # 5. Complete report
    report = utils.generate_report(f"/var/log/lvm-report-{datetime.now().strftime('%Y%m%d')}.txt")
    print("✅ Report generated")

# Run maintenance
daily_maintenance()
'''
    print(example_code)

def example_templates():
    """Example: Templates for common use cases"""
    print("=== EXAMPLE: Configuration Templates ===")
    print("Pre-configured templates for different scenarios")
    print()

    templates = {
        "workstation": {
            "description": "Developer workstation configuration",
            "disks": ["/dev/sdb"],
            "vg_name": "vg_work",
            "layout": [
                {"name": "home", "size": "100G", "filesystem": "ext4"},
                {"name": "projects", "size": "50G", "filesystem": "ext4"},
                {"name": "docker", "size": "30G", "filesystem": "ext4"},
                {"name": "swap", "size": "8G", "filesystem": "swap"}
            ]
        },
        "mail_server": {
            "description": "Email server",
            "disks": ["/dev/sdb", "/dev/sdc"],
            "vg_name": "vg_mail",
            "layout": [
                {"name": "mailboxes", "size": "200G", "filesystem": "ext4"},
                {"name": "logs", "size": "20G", "filesystem": "ext4"},
                {"name": "queue", "size": "10G", "filesystem": "ext4"},
                {"name": "backup", "size": "50G", "filesystem": "ext4"}
            ]
        },
        "file_server": {
            "description": "Shared file server",
            "disks": ["/dev/sdb", "/dev/sdc", "/dev/sdd"],
            "vg_name": "vg_files",
            "layout": [
                {"name": "shares", "size": "500G", "filesystem": "ext4"},
                {"name": "users", "size": "200G", "filesystem": "ext4"},
                {"name": "backup", "size": "100G", "filesystem": "ext4"}
            ]
        }
    }

    example_code = '''
def apply_template(template_name):
    """Apply a predefined template"""
    templates = {...}  # As above

    if template_name not in templates:
        print(f"Template {template_name} not found")
        return False

    template = templates[template_name]
    print(f"Applying template: {template['description']}")

    # Automatic setup
    success = quick_setup(
        template['disks'][0],  # Main disk
        template['vg_name'],
        template['layout']
    )

    if success and len(template['disks']) > 1:
        # Add additional disks
        lvm = LVMManager()
        lvm.set_dry_run(False)

        for disk in template['disks'][1:]:
            lvm.create_physical_volume(disk, force=True)
            lvm.extend_volume_group(template['vg_name'], [disk])

    return success

# Usage examples
apply_template("workstation")
apply_template("mail_server")
apply_template("file_server")
'''
    print(example_code)

def example_troubleshooting():
    """Example: Common problem resolution"""
    print("=== EXAMPLE: Troubleshooting ===")
    print("How to diagnose and resolve common problems")
    print()

    example_code = '''
def troubleshoot_lvm():
    """Diagnose common LVM problems"""

    print("🔍 LVM System Diagnostics")

    # 1. Check LVM services
    checks = [
        ("Kernel modules", "lsmod | grep dm_"),
        ("LVM tools", "which lvm"),
        ("Device mapper", "ls /dev/mapper/"),
        ("VG status", "vgs"),
        ("LV status", "lvs"),
        ("PV status", "pvs")
    ]

    for check_name, command in checks:
        print(f"Checking {check_name}...")
        # result = subprocess.run(command.split(), capture_output=True)
        # print(f"  Status: {'OK' if result.returncode == 0 else 'FAIL'}")

    # 2. Common problems and solutions
    solutions = {
        "VG not found": [
            "vgscan",
            "vgchange -ay",
            "Check /etc/lvm/lvm.conf"
        ],
        "PV not found": [
            "pvscan",
            "Check physical disk status",
            "Verify device paths"
        ],
        "LV not accessible": [
            "lvchange -ay /dev/vg/lv",
            "Check filesystem errors",
            "fsck /dev/vg/lv"
        ],
        "Space issues": [
            "Check free space: vgs",
            "Extend VG: vgextend",
            "Clean old snapshots"
        ]
    }

    print("\\n🛠️  Common Problem Solutions:")
    for problem, steps in solutions.items():
        print(f"\\n{problem}:")
        for step in steps:
            print(f"  - {step}")

troubleshoot_lvm()
'''
    print(example_code)

def main():
    """Run all examples"""
    examples = [
        example_database_server,
        example_web_server,
        example_expansion,
        example_backup_strategy,
        example_monitoring,
        example_templates,
        example_troubleshooting
    ]

    for i, example in enumerate(examples, 1):
        example()
        if i < len(examples):
            input("\nPress ENTER for next example...")
            print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()