#!/bin/bash
# Script di installazione per LVM Manager Tool
# Installa e configura il tool per la gestione LVM

set -e

# Colori per output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Funzioni di utilità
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

# Verifica privilegi root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "Questo script deve essere eseguito come root"
        exit 1
    fi
}

# Verifica dipendenze del sistema
check_dependencies() {
    print_status "Verifica dipendenze del sistema..."

    # Verifica Python 3
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 non trovato. Installare python3"
        exit 1
    fi

    # Verifica versione Python
    python_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 6) else 1)'; then
        print_error "Python 3.6+ richiesto. Versione attuale: $python_version"
        exit 1
    fi

    # Verifica comandi LVM
    local lvm_commands=("lvm" "pvs" "vgs" "lvs" "lsblk" "blkid")
    for cmd in "${lvm_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            print_warning "Comando $cmd non trovato"
            missing_lvm=true
        fi
    done

    if [[ "$missing_lvm" == "true" ]]; then
        print_status "Installazione pacchetti LVM..."
        if command -v apt-get &> /dev/null; then
            apt-get update -qq
            apt-get install -y lvm2 util-linux
        elif command -v yum &> /dev/null; then
            yum install -y lvm2 util-linux
        elif command -v dnf &> /dev/null; then
            dnf install -y lvm2 util-linux
        else
            print_error "Gestore pacchetti non supportato. Installare manualmente: lvm2, util-linux"
            exit 1
        fi
    fi

    print_success "Dipendenze verificate"
}

# Test moduli Python
test_python_modules() {
    print_status "Test moduli Python..."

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
print('Tutti i moduli Python richiesti sono disponibili')
"

    if [[ $? -ne 0 ]]; then
        print_error "Moduli Python mancanti"
        exit 1
    fi

    print_success "Moduli Python OK"
}

# Configurazione directory
setup_directories() {
    print_status "Configurazione directory..."

    local install_dir="/opt/lvm-manager"
    local backup_dir="/var/backups/lvm-manager"
    local log_dir="/var/log"

    # Crea directory di installazione
    mkdir -p "$install_dir"
    mkdir -p "$backup_dir"
    mkdir -p "$log_dir"

    # Copia file
    cp lvm_manager.py "$install_dir/"
    cp lvm_cli.py "$install_dir/"
    cp lvm_utils.py "$install_dir/"
    cp README.md "$install_dir/"

    # Rendi eseguibili
    chmod +x "$install_dir"/*.py

    # Crea symlink
    ln -sf "$install_dir/lvm_cli.py" /usr/local/bin/lvm-manager

    # Imposta permessi
    chown -R root:root "$install_dir"
    chmod 755 "$install_dir"
    chmod 755 "$backup_dir"

    print_success "Directory configurate"
    print_status "Tool installato in: $install_dir"
    print_status "Comando disponibile: lvm-manager"
}

# Test installazione
test_installation() {
    print_status "Test installazione..."

    # Test import moduli
    cd /opt/lvm-manager
    python3 -c "
import sys
sys.path.insert(0, '/opt/lvm-manager')
from lvm_manager import LVMManager
from lvm_utils import LVMUtils
print('Import moduli: OK')
"

    if [[ $? -ne 0 ]]; then
        print_error "Test import fallito"
        exit 1
    fi

    # Test comando CLI
    if ! /usr/local/bin/lvm-manager --help &> /dev/null; then
        print_error "Test comando CLI fallito"
        exit 1
    fi

    print_success "Installazione verificata"
}

# Crea script di manutenzione
create_maintenance_script() {
    print_status "Creazione script di manutenzione..."

    local maintenance_script="/usr/local/bin/lvm-maintenance"

    cat > "$maintenance_script" << 'EOF'
#!/bin/bash
# Script di manutenzione LVM automatica

LOG_FILE="/var/log/lvm-maintenance.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] === LVM Maintenance Check ===" >> "$LOG_FILE"

# Overview sistema
echo "[$DATE] System Overview:" >> "$LOG_FILE"
/usr/local/bin/lvm-manager --overview >> "$LOG_FILE" 2>&1

# Verifica consistenza
echo "[$DATE] Checking LVM consistency..." >> "$LOG_FILE"
vgck >> "$LOG_FILE" 2>&1 || echo "[$DATE] No volume groups to check" >> "$LOG_FILE"

# Spazio disponibile
echo "[$DATE] Disk usage check:" >> "$LOG_FILE"
df -h | grep -E "mapper|dev.*lv" >> "$LOG_FILE" 2>&1 || echo "[$DATE] No LVM filesystems mounted" >> "$LOG_FILE"

echo "[$DATE] === Maintenance Complete ===" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
EOF

    chmod +x "$maintenance_script"
    print_success "Script di manutenzione creato: $maintenance_script"
}

# Configurazione cron (opzionale)
setup_cron() {
    print_status "Configurazione cron per manutenzione automatica..."

    local cron_file="/etc/cron.d/lvm-manager"

    cat > "$cron_file" << EOF
# LVM Manager - Manutenzione automatica
# Esegue ogni domenica alle 2:00
0 2 * * 0 root /usr/local/bin/lvm-maintenance

# Backup metadati ogni giorno alle 3:00
0 3 * * * root cd /opt/lvm-manager && python3 -c "from lvm_utils import LVMUtils; from lvm_manager import LVMManager; utils = LVMUtils(LVMManager()); utils.backup_metadata('/var/backups/lvm-manager')" >> /var/log/lvm-backup.log 2>&1
EOF

    print_success "Cron configurato per manutenzione automatica"
    print_status "Manutenzione: ogni domenica alle 2:00"
    print_status "Backup metadati: ogni giorno alle 3:00"
}

# Configurazione logrotate
setup_logrotate() {
    print_status "Configurazione logrotate..."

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

    print_success "Logrotate configurato"
}

# Mostra informazioni post-installazione
show_post_install_info() {
    echo
    print_success "=== LVM Manager Tool Installato con Successo ==="
    echo
    echo -e "${BLUE}Comando principale:${NC}"
    echo "  lvm-manager                    # Interfaccia interattiva"
    echo "  lvm-manager --overview         # Panoramica sistema"
    echo "  lvm-manager --no-dry-run       # Modalità operativa"
    echo
    echo -e "${BLUE}File di configurazione:${NC}"
    echo "  /opt/lvm-manager/              # Directory installazione"
    echo "  /var/backups/lvm-manager/      # Backup configurazioni"
    echo "  /var/log/lvm-manager.log       # Log operazioni"
    echo
    echo -e "${BLUE}Manutenzione automatica:${NC}"
    echo "  /usr/local/bin/lvm-maintenance # Script manutenzione"
    echo "  /etc/cron.d/lvm-manager        # Configurazione cron"
    echo
    echo -e "${YELLOW}⚠️  IMPORTANTE:${NC}"
    echo "  - Il tool parte sempre in modalità DRY-RUN per sicurezza"
    echo "  - Eseguire SEMPRE backup prima di operazioni in produzione"
    echo "  - Testare in ambiente non critico prima dell'uso"
    echo
    echo -e "${GREEN}Per iniziare:${NC} sudo lvm-manager"
    echo
}

# Funzione principale
main() {
    echo "=== LVM Manager Tool - Installer ==="
    echo

    check_root
    check_dependencies
    test_python_modules
    setup_directories
    test_installation
    create_maintenance_script

    # Chiedi se configurare automazione
    echo
    read -p "Configurare manutenzione automatica (cron + logrotate)? [Y/n]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
        setup_cron
        setup_logrotate
    fi

    show_post_install_info
}

# Verifica se eseguito direttamente
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi