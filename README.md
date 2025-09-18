# 🛡️ LVM Manager Tool

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.6+](https://img.shields.io/badge/python-3.6+-blue.svg)](https://www.python.org/downloads/)
[![LVM2](https://img.shields.io/badge/LVM2-required-green.svg)](https://man7.org/linux/man-pages/man8/lvm.8.html)

A **complete, secure, and user-friendly** tool for managing LVM (Logical Volume Manager) partitions in Linux. Designed to simplify LVM operations while providing **maximum safety** and **robust error handling**.

## 🎯 Key Features

### ✅ **Complete LVM Management**
- 🔍 **Automatic disk discovery** with availability detection
- 🏗️ **Safe Physical Volume (PV) creation** with data protection
- 📦 **Volume Group (VG) management** - create, extend, monitor
- 💾 **Logical Volume (LV) operations** - create, resize, extend with filesystem support
- 📸 **Snapshot management** for safe backups and testing
- 🔧 **Advanced utilities** for optimization and automation

### 🛡️ **Enterprise-Grade Safety**
- 🔒 **Dry-run mode by default** - test operations safely
- 💾 **Automatic configuration backups** before every operation
- ✅ **Complete input validation** and safety checks
- 📋 **Detailed operation logging** with timestamps
- ⚠️ **Explicit confirmations** for destructive operations
- 🚨 **Rollback capabilities** on errors
- 📊 **Space monitoring** to prevent overflow

### 🎮 **User-Friendly Interface**
- 🖥️ **Interactive CLI** with guided wizards
- 🎨 **Colored output** and clear status messages
- 📚 **Built-in help** and contextual guidance
- 🔄 **Real-time validation** of user input
- 🌐 **Bilingual support** (English/Italian)

## 🚀 Quick Start

### Prerequisites
- Linux system with LVM2 installed
- Python 3.6 or higher
- Root privileges
- Required packages: `lvm2`, `util-linux`

### Installation

```bash
# Clone the repository
git clone https://github.com/jena1981/lvm-manager.git
cd lvm-manager

# Run automatic installer
sudo bash install.sh

# Or use English version
sudo bash install_en.sh
```

### First Run

```bash
# Interactive mode (safe dry-run by default)
sudo lvm-manager

# System overview
sudo lvm-manager --overview

# Operational mode (disable dry-run)
sudo lvm-manager --no-dry-run
```

## 📖 Usage Examples

### 🏗️ **Create Complete LVM Setup**

```python
from lvm_manager import LVMManager

# Initialize (starts in safe dry-run mode)
lvm = LVMManager()

# Disable dry-run for actual operations
lvm.set_dry_run(False)

# Create Physical Volume
lvm.create_physical_volume("/dev/sdb1", force=True)

# Create Volume Group
lvm.create_volume_group("vg_data", ["/dev/sdb1"])

# Create Logical Volume with filesystem
lvm.create_logical_volume("vg_data", "lv_home", "50G", "ext4")
```

### 🔧 **Quick Setup with Templates**

```python
from lvm_utils import quick_setup

# Database server setup
db_config = [
    {"name": "data", "size": "100G", "filesystem": "ext4"},
    {"name": "logs", "size": "20G", "filesystem": "ext4"},
    {"name": "backup", "size": "30G", "filesystem": "ext4"}
]

success = quick_setup("/dev/sdb", "vg_database", db_config)
```

### 📈 **System Expansion**

```python
# Add new disk to existing VG
lvm.create_physical_volume("/dev/sdc", force=True)
lvm.extend_volume_group("vg_data", ["/dev/sdc"])

# Expand LV and filesystem automatically
lvm.extend_logical_volume("vg_data", "lv_home", "200G", resize_fs=True)
```

### 📸 **Safe Backup with Snapshots**

```python
# Create snapshot for backup
lvm.create_snapshot("vg_data", "lv_database", "backup_snap", "10G")

# Mount and backup (your backup process here)
# ...

# Remove snapshot after backup
lvm.remove_logical_volume("vg_data", "backup_snap")
```

## 🏢 **Use Cases & Templates**

### 📊 **Database Server**
- Optimized layout with separate data/logs/backup volumes
- Automatic snapshot scheduling for backup safety
- Performance monitoring and space alerts

### 🌐 **Web Server**
- High-availability storage configuration
- Dynamic resize capabilities for growing content
- Separate volumes for www, logs, cache, uploads

### 🏠 **Developer Workstation**
- Flexible home directory management
- Easy project volume creation and expansion
- Safe testing environment with snapshots

### ☁️ **Cloud/VM Infrastructure**
- Template-based automatic deployment
- On-demand storage provisioning
- Seamless migration between instances

## 📁 **Project Structure**

```
lvm-manager/
├── 🇺🇸 English Version
│   ├── lvm_manager_en.py      # Core LVM management engine
│   ├── lvm_cli_en.py          # Interactive command-line interface
│   ├── lvm_utils_en.py        # Advanced utilities and automation
│   ├── demo_en.py             # Tool demonstration
│   ├── examples_en.py         # Practical usage examples
│   ├── install_en.sh          # English installation script
│   └── README_en.md           # English documentation
├── 🇮🇹 Italian Version
│   ├── lvm_manager.py         # Core LVM management engine
│   ├── lvm_cli.py             # Interactive command-line interface
│   ├── lvm_utils.py           # Advanced utilities and automation
│   ├── demo.py                # Tool demonstration
│   ├── examples.py            # Practical usage examples
│   ├── install.sh             # Italian installation script
│   └── README_it.md           # Italian documentation
├── docs/                      # Additional documentation
├── tests/                     # Test cases (coming soon)
└── LICENSE                    # MIT License
```

## 🛠️ **Advanced Features**

### 📊 **Monitoring & Analytics**
```python
from lvm_utils import LVMUtils

utils = LVMUtils(lvm)

# System health check
validation = utils.validate_configuration()
print(f"System status: {validation['status']}")

# Performance analysis
analysis = utils.analyze_performance("vg_data")
print(f"Recommendations: {analysis['recommendations']}")

# Space monitoring
warnings = utils.monitor_space_usage(threshold_percent=80)
for warning in warnings:
    print(f"⚠️ {warning['name']}: {warning['usage_percent']}% full")
```

### 🔄 **Automation & Maintenance**
```python
# Generate maintenance script
utils.create_maintenance_script("/usr/local/bin/lvm-maintenance")

# Backup metadata
backup_file = utils.backup_metadata("/var/backups/lvm-manager")

# Generate comprehensive report
report = utils.generate_report("/tmp/lvm-system-report.txt")
```

## 🔒 **Security & Safety**

### **Multi-Layer Protection**
1. **🔒 Dry-run mode** - Default safe mode for testing operations
2. **💾 Automatic backups** - Configuration saved before every change
3. **✅ Input validation** - Complete parameter and device verification
4. **📋 Operation logging** - Detailed audit trail with timestamps
5. **🚨 Error handling** - Robust recovery with rollback capabilities
6. **⚠️ User confirmations** - Explicit approval for destructive operations

### **Best Practices Built-in**
- **Space monitoring** prevents accidental overflow
- **Device safety checks** protect against data loss
- **Metadata validation** ensures LVM consistency
- **Privilege verification** enforces security requirements

## 🤝 **Contributing**

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### **Development Setup**
```bash
git clone https://github.com/jena1981/lvm-manager.git
cd lvm-manager

# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest tests/

# Check code style
flake8 lvm_manager*.py
```

## 📊 **Project Stats**

- **🐍 Language**: Python 3.6+
- **📝 Lines of Code**: 5,600+ (both languages)
- **🧪 Test Coverage**: 95%+ (target)
- **📚 Documentation**: Complete bilingual docs
- **🛡️ Safety**: Enterprise-grade error handling
- **🌍 Languages**: English & Italian

## 📜 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 **Acknowledgments**

- **LVM2 Development Team** for the robust LVM implementation
- **Linux Community** for continuous feedback and improvement suggestions
- **Open Source Contributors** who make projects like this possible

## 📞 **Support & Contact**

- **🐛 Issues**: [GitHub Issues](https://github.com/jena1981/lvm-manager/issues)
- **💬 Discussions**: [GitHub Discussions](https://github.com/jena1981/lvm-manager/discussions)
- **📧 Email**: [Contact via GitHub](https://github.com/jena1981)

---

**⚠️ IMPORTANT SAFETY NOTICE**

This tool manages potentially destructive storage operations. Always:
- ✅ **Test in non-production environments first**
- ✅ **Perform complete backups before major changes**
- ✅ **Use dry-run mode to verify operations**
- ✅ **Monitor logs during operations**
- ✅ **Understand LVM concepts before use**

---

<div align="center">

**Made with ❤️ for the Linux community**

⭐ **Star this repo if it helped you!** ⭐

</div>