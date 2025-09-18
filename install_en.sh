#!/bin/bash
# Installation script for LVM Manager Tool
# Installs and configures the tool for LVM management

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Utility functions
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check root privileges
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Check system dependencies
check_dependencies() {
    print_status "Checking system dependencies..."

    # Check Python 3
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found. Please install python3"
        exit 1
    fi

    # Check Python version
    python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 6) else 1)'; then
        print_error "Python 3.6+ required. Current version: $python_version"
        exit 1
    fi

    # Check LVM commands
    local lvm_commands=("lvm" "pvs" "vgs" "lvs" "lsblk" "blkid")
    for cmd in "${lvm_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            print_warning "Command $cmd not found"
            missing_lvm=true
        fi
    done

    if [[ "$missing_lvm" == "true" ]]; then
        print_status "Installing LVM packages..."
        if command -v apt-get &> /dev/null; then
            apt-get update -qq
            apt-get install -y lvm2 util-linux
        elif command -v yum &> /dev/null; then
            yum install -y lvm2 util-linux
        elif command -v dnf &> /dev/null; then
            dnf install -y lvm2 util-linux
        else
            print_error "Unsupported package manager. Please install manually: lvm2, util-linux"
            exit 1
        fi
    fi

    print_success "Dependencies verified"
}

# Test Python modules
test_python_modules() {
    print_status "Testing Python modules..."

    python3 -c "
import json
import subprocess
import re
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import time
import argparse
import shutil
import tarfile
print('All required Python modules are available')
"

    if [[ $? -ne 0 ]]; then
        print_error "Missing Python modules"
        exit 1
    fi

    print_success "Python modules OK"
}

# Setup directories
setup_directories() {
    print_status "Setting up directories..."

    local install_dir="/opt/lvm-manager"
    local backup_dir="/var/backups/lvm-manager"
    local log_dir="/var/log"

    # Create installation directory
    mkdir -p "$install_dir"
    mkdir -p "$backup_dir"
    mkdir -p "$log_dir"

    # Copy files
    cp lvm_manager_en.py "$install_dir/"
    cp lvm_cli_en.py "$install_dir/"
    cp lvm_utils_en.py "$install_dir/"
    cp README_en.md "$install_dir/"

    # Make executable
    chmod +x "$install_dir"/*.py

    # Create symlink
    ln -sf "$install_dir/lvm_cli_en.py" /usr/local/bin/lvm-manager

    # Set permissions
    chown -R root:root "$install_dir"
    chmod 755 "$install_dir"
    chmod 755 "$backup_dir"

    print_success "Directories configured"
    print_status "Tool installed in: $install_dir"
    print_status "Command available: lvm-manager"
}

# Test installation
test_installation() {
    print_status "Testing installation..."

    # Test module imports
    cd /opt/lvm-manager
    python3 -c "
import sys
sys.path.insert(0, '/opt/lvm-manager')
from lvm_manager_en import LVMManager
from lvm_utils_en import LVMUtils
print('Module imports: OK')
"

    if [[ $? -ne 0 ]]; then
        print_error "Import test failed"
        exit 1
    fi

    # Test CLI command
    if ! /usr/local/bin/lvm-manager --help &> /dev/null; then
        print_error "CLI command test failed"
        exit 1
    fi

    print_success "Installation verified"
}

# Create maintenance script
create_maintenance_script() {
    print_status "Creating maintenance script..."

    local maintenance_script="/usr/local/bin/lvm-maintenance"

    cat > "$maintenance_script" << 'EOF'
#!/bin/bash
# Automatic LVM maintenance script

LOG_FILE="/var/log/lvm-maintenance.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] === LVM Maintenance Check ===" >> "$LOG_FILE"

# System overview
echo "[$DATE] System Overview:" >> "$LOG_FILE"
/usr/local/bin/lvm-manager --overview >> "$LOG_FILE" 2>&1

# Check consistency
echo "[$DATE] Checking LVM consistency..." >> "$LOG_FILE"
vgck >> "$LOG_FILE" 2>&1 || echo "[$DATE] No volume groups to check" >> "$LOG_FILE"

# Available space
echo "[$DATE] Disk usage check:" >> "$LOG_FILE"
df -h | grep -E "mapper|dev.*lv" >> "$LOG_FILE" 2>&1 || echo "[$DATE] No LVM filesystems mounted" >> "$LOG_FILE"

echo "[$DATE] === Maintenance Complete ===" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
EOF

    chmod +x "$maintenance_script"
    print_success "Maintenance script created: $maintenance_script"
}

# Setup cron (optional)
setup_cron() {
    print_status "Setting up cron for automatic maintenance..."

    local cron_file="/etc/cron.d/lvm-manager"

    cat > "$cron_file" << EOF
# LVM Manager - Automatic maintenance
# Runs every Sunday at 2:00 AM
0 2 * * 0 root /usr/local/bin/lvm-maintenance

# Metadata backup daily at 3:00 AM
0 3 * * * root cd /opt/lvm-manager && python3 -c "from lvm_utils_en import LVMUtils; from lvm_manager_en import LVMManager; utils = LVMUtils(LVMManager()); utils.backup_metadata('/var/backups/lvm-manager')" >> /var/log/lvm-backup.log 2>&1
EOF

    print_success "Cron configured for automatic maintenance"
    print_status "Maintenance: every Sunday at 2:00 AM"
    print_status "Metadata backup: daily at 3:00 AM"
}

# Setup logrotate
setup_logrotate() {
    print_status "Setting up logrotate..."

    local logrotate_file="/etc/logrotate.d/lvm-manager"

    cat > "$logrotate_file" << EOF
/var/log/lvm-manager.log {
    weekly
    rotate 12
    compress
    delaycompress
    missingok
    notifempty
    create 644 root root
}

/var/log/lvm-maintenance.log {
    monthly
    rotate 6
    compress
    delaycompress
    missingok
    notifempty
    create 644 root root
}

/var/log/lvm-backup.log {
    monthly
    rotate 3
    compress
    delaycompress
    missingok
    notifempty
    create 644 root root
}
EOF

    print_success "Logrotate configured"
}

# Show post-installation information
show_post_install_info() {
    echo
    print_success "=== LVM Manager Tool Successfully Installed ==="
    echo
    echo -e "${BLUE}Main command:${NC}"
    echo "  lvm-manager                    # Interactive interface"
    echo "  lvm-manager --overview         # System overview"
    echo "  lvm-manager --no-dry-run       # Operational mode"
    echo
    echo -e "${BLUE}Configuration files:${NC}"
    echo "  /opt/lvm-manager/              # Installation directory"
    echo "  /var/backups/lvm-manager/      # Configuration backups"
    echo "  /var/log/lvm-manager.log       # Operations log"
    echo
    echo -e "${BLUE}Automatic maintenance:${NC}"
    echo "  /usr/local/bin/lvm-maintenance # Maintenance script"
    echo "  /etc/cron.d/lvm-manager        # Cron configuration"
    echo
    echo -e "${YELLOW}⚠️  IMPORTANT:${NC}"
    echo "  - The tool always starts in DRY-RUN mode for safety"
    echo "  - ALWAYS perform backups before production operations"
    echo "  - Test in non-critical environment before use"
    echo
    echo -e "${GREEN}To get started:${NC} sudo lvm-manager"
    echo
}

# Main function
main() {
    echo "=== LVM Manager Tool - Installer ==="
    echo

    check_root
    check_dependencies
    test_python_modules
    setup_directories
    test_installation
    create_maintenance_script

    # Ask if configure automation
    echo
    read -p "Configure automatic maintenance (cron + logrotate)? [Y/n]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
        setup_cron
        setup_logrotate
    fi

    show_post_install_info
}

# Check if run directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi