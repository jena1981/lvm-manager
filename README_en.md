# LVM Manager Tool

A complete, secure, and user-friendly tool for managing LVM (Logical Volume Manager) partitions in Linux.

## 🎯 Objectives

- **Simplicity**: Intuitive interface even for non-expert users
- **Security**: Advanced controls to prevent data loss
- **Robustness**: Error handling and atomic operations
- **Automation**: Guided wizards for complex operations

## 🚀 Key Features

### ✅ Implemented Functionality

- **Automatic discovery** of available disks
- **Safe creation** of Physical Volumes (PV)
- **Complete management** of Volume Groups (VG)
- **Creation and resize** of Logical Volumes (LV)
- **Snapshots** for backup and testing
- **Monitoring** of space and performance
- **Configuration validation**
- **Automatic metadata backup**
- **Dry-run mode** for safe testing

### 🛡️ Safety Features

- Root privilege verification
- Automatic configuration backup before every operation
- Complete input parameter validation
- Device and volume existence checks
- Explicit confirmations for destructive operations
- Detailed logging of all operations
- System privilege and dependency verification
- Robust error handling with rollback
- Space monitoring to prevent overflow
- LVM metadata consistency checks

## 📁 Project Structure

```
LVM/
├── lvm_manager_en.py   # Core engine with all LVM functionality
├── lvm_cli_en.py       # Interactive user interface
├── lvm_utils_en.py     # Advanced utilities and automation
├── README_en.md        # This documentation
└── examples/           # Usage examples
```

## 🛠️ Installation and Requirements

### System Requirements

- Linux with LVM installed
- Python 3.6+
- Root privileges
- LVM2 packages: `lvm2`, `lsblk`, `blkid`

### Installation

```bash
# Clone or copy files
git clone <repository> /opt/lvm-manager
cd /opt/lvm-manager

# Make executable
chmod +x lvm_cli_en.py lvm_manager_en.py lvm_utils_en.py

# Verify dependencies
python3 -c "import json, subprocess, re, pathlib; print('OK')"
```

## 🎮 Usage

### Interactive Interface (Recommended)

```bash
# Start in safe mode (dry-run)
sudo python3 lvm_cli_en.py

# Start in operational mode
sudo python3 lvm_cli_en.py --no-dry-run

# System overview only
sudo python3 lvm_cli_en.py --overview
```

### Main Menu

```
=== LVM MANAGER - MAIN MENU ===
Mode: 🔒 DRY RUN

1. System Overview
2. Create Physical Volume
3. Create Volume Group
4. Extend Volume Group
5. Create Logical Volume
6. Extend Logical Volume
7. Create Snapshot
8. Toggle Dry Run
0. Exit
```

### Programmatic Usage

```python
from lvm_manager_en import LVMManager

# Initialize manager
lvm = LVMManager()

# Disable dry-run for real operations
lvm.set_dry_run(False)

# Disk discovery
disks = lvm.discover_available_disks()
print(f"Available disks: {len(disks)}")

# Create Physical Volume
lvm.create_physical_volume("/dev/sdb1", force=True)

# Create Volume Group
lvm.create_volume_group("vg_data", ["/dev/sdb1"])

# Create Logical Volume
lvm.create_logical_volume("vg_data", "lv_web", "10G", "ext4")

# Extend Logical Volume
lvm.extend_logical_volume("vg_data", "lv_web", "20G", resize_fs=True)
```

## 📖 Practical Examples

### 1. Complete Setup from Scratch

```python
from lvm_utils_en import quick_setup

# LV configuration
lv_configs = [
    {"name": "root", "size": "20G", "filesystem": "ext4"},
    {"name": "home", "size": "50G", "filesystem": "ext4"},
    {"name": "var", "size": "10G", "filesystem": "ext4"},
    {"name": "swap", "size": "4G", "filesystem": "swap"}
]

# Automatic setup
success = quick_setup("/dev/sdb", "vg_system", lv_configs)
```

### 2. Existing System Expansion

```python
from lvm_manager_en import LVMManager

lvm = LVMManager()
lvm.set_dry_run(False)

# Add new disk to existing VG
lvm.create_physical_volume("/dev/sdc", force=True)
lvm.extend_volume_group("vg_data", ["/dev/sdc"])

# Expand existing LV
lvm.extend_logical_volume("vg_data", "lv_home", "100G", resize_fs=True)
```

### 3. Backup with Snapshots

```python
# Create snapshot for backup
lvm.create_snapshot("vg_data", "lv_database", "backup_snap", "10G")

# After backup, remove snapshot
# lvm.remove_logical_volume("vg_data", "backup_snap")
```

### 4. Monitoring and Maintenance

```python
from lvm_utils_en import LVMUtils

utils = LVMUtils(lvm)

# Check system status
validation = utils.validate_configuration()
print(f"Status: {validation['status']}")

# Monitor space usage
warnings = utils.monitor_space_usage(threshold_percent=80)
for warning in warnings:
    print(f"Warning: {warning['name']} at {warning['usage_percent']}%")

# Generate complete report
report = utils.generate_report("/tmp/lvm_report.txt")
print(report)
```

## 🔧 Advanced Configuration

### Suggested Layouts for Use Cases

```python
from lvm_utils_en import LVMUtils

utils = LVMUtils(lvm)

# Database server layout
db_layout = utils.suggest_lv_layout("vg_db", "database")
# Result: data (70%), logs (20%), backup (10%)

# Web server layout
web_layout = utils.suggest_lv_layout("vg_web", "web")
# Result: www (60%), logs (25%), cache (15%)

# General layout
general_layout = utils.suggest_lv_layout("vg_system", "general")
# Result: root (30%), home (40%), var (20%), swap (10%)
```

### Maintenance Script

```python
# Generate automatic maintenance script
utils.create_maintenance_script("/usr/local/bin/lvm_maintenance.sh")

# Run with cron weekly
# 0 2 * * 0 /usr/local/bin/lvm_maintenance.sh >> /var/log/lvm_maintenance.log
```

## 📊 Monitoring and Logging

### Log Files

- **Operations**: `/var/log/lvm-manager.log`
- **Config Backup**: `/var/backups/lvm-manager/`
- **Maintenance**: `/var/log/lvm_maintenance.log`

### Monitoring Commands

```bash
# View recent logs
tail -f /var/log/lvm-manager.log

# Check backups
ls -la /var/backups/lvm-manager/

# Quick status overview
sudo python3 lvm_cli_en.py --overview
```

## ⚠️ Security Considerations

### Before Using in Production

1. **ALWAYS** perform complete backups
2. **TEST** in non-critical environment
3. **VERIFY** dry-run mode
4. **CONFIRM** every destructive operation
5. **MONITOR** logs during operations

### High-Risk Operations

- **pvmove**: Can cause corruption if interrupted
- **resize shrink**: Can cause data loss if misconfigured
- **snapshot merge**: I/O spikes during merge

### Best Practices

- Always use snapshots before important changes
- Monitor available space regularly
- Maintain LVM metadata backups
- Document all configuration changes

## 🐛 Troubleshooting

### Common Problems

**Error: "Cannot create PV"**
```bash
# Check that disk is not mounted
lsblk /dev/sdX
umount /dev/sdX1  # if necessary

# Clean existing signatures
wipefs -a /dev/sdX1
```

**Error: "VG not found"**
```bash
# Scan for VGs
vgscan
vgchange -ay  # activate all VGs
```

**Error: "Insufficient space"**
```bash
# Check available space
vgs
pvs
# Consider adding PVs or cleaning data
```

### Emergency Recovery

```python
# Backup metadata before recovery
utils.backup_metadata("/emergency_backup/")

# Configuration validation
validation = utils.validate_configuration()
print("Issues:", validation['issues'])

# For serious problems, consult:
# - /etc/lvm/backup/ (automatic LVM backups)
# - /etc/lvm/archive/ (change archive)
```

## 🔮 Future Features

- [ ] Automatic migration between devices
- [ ] Integration with monitoring systems (Prometheus, etc.)
- [ ] Web interface
- [ ] Integrated RAID configuration
- [ ] Automatic encryption with LUKS
- [ ] Cloud configuration templates

## 📞 Support

For problems, suggestions, or contributions:

1. Check logs: `/var/log/lvm-manager.log`
2. Verify official LVM documentation
3. Test in safe environment with dry-run
4. Document steps to reproduce the problem

## 📄 License

This tool is released under MIT license. See LICENSE file for details.

---

**⚠️ IMPORTANT**: This tool manages potentially destructive data operations. Always use with caution, perform backups, and test in non-critical environments before production use.