#!/usr/bin/env python3
"""
Esempi pratici di utilizzo del LVM Manager Tool
Mostra scenari reali di configurazione e gestione LVM
"""

from lvm_manager import LVMManager, LVMError, LVMSafetyError
from lvm_utils import LVMUtils, quick_setup

def example_database_server():
    """Esempio: Setup per server database"""
    print("=== ESEMPIO: Setup Server Database ===")
    print("Configurazione ottimale per server database con separazione dati/logs")
    print()

    # Codice esempio (in modalità dry-run per demo)
    example_code = '''
# 1. Inizializza manager LVM
lvm = LVMManager()
lvm.set_dry_run(False)  # Solo dopo aver verificato la configurazione!

# 2. Prepara dischi per database
database_disks = ["/dev/sdb", "/dev/sdc"]  # Due dischi per prestazioni
for disk in database_disks:
    lvm.create_physical_volume(disk, force=True)

# 3. Crea Volume Group per database
lvm.create_volume_group("vg_database", database_disks)

# 4. Crea Logical Volumes ottimizzati
lvm.create_logical_volume("vg_database", "lv_data", "80G", "ext4")
lvm.create_logical_volume("vg_database", "lv_logs", "20G", "ext4")
lvm.create_logical_volume("vg_database", "lv_backup", "30G", "ext4")
lvm.create_logical_volume("vg_database", "lv_temp", "10G", "ext4")

# 5. Crea snapshot per backup
lvm.create_snapshot("vg_database", "lv_data", "backup_snap", "15G")

print("Database server setup completato!")
'''
    print(example_code)

def example_web_server():
    """Esempio: Setup per server web"""
    print("=== ESEMPIO: Setup Server Web ===")
    print("Configurazione per server web con gestione dinamica del storage")
    print()

    example_code = '''
# Setup rapido per server web
web_config = [
    {"name": "www", "size": "50G", "filesystem": "ext4"},
    {"name": "logs", "size": "20G", "filesystem": "ext4"},
    {"name": "cache", "size": "10G", "filesystem": "ext4"},
    {"name": "uploads", "size": "30G", "filesystem": "ext4"}
]

# Setup automatico
success = quick_setup("/dev/sdb", "vg_web", web_config)

if success:
    print("Server web configurato con successo!")

    # Monta i volumi
    mount_commands = [
        "mkdir -p /var/www /var/log/web /var/cache/web /var/uploads",
        "mount /dev/vg_web/www /var/www",
        "mount /dev/vg_web/logs /var/log/web",
        "mount /dev/vg_web/cache /var/cache/web",
        "mount /dev/vg_web/uploads /var/uploads"
    ]

    for cmd in mount_commands:
        print(f"Esegui: {cmd}")
'''
    print(example_code)

def example_expansion():
    """Esempio: Espansione sistema esistente"""
    print("=== ESEMPIO: Espansione Sistema ===")
    print("Come espandere un sistema LVM esistente aggiungendo storage")
    print()

    example_code = '''
lvm = LVMManager()
lvm.set_dry_run(False)

# 1. Aggiungi nuovo disco al sistema
new_disk = "/dev/sdd"
lvm.create_physical_volume(new_disk, force=True)

# 2. Estendi Volume Group esistente
existing_vg = "vg_data"
lvm.extend_volume_group(existing_vg, [new_disk])

# 3. Espandi Logical Volume che necessita più spazio
lvm.extend_logical_volume(existing_vg, "lv_home", "200G", resize_fs=True)

# 4. Verifica risultato
utils = LVMUtils(lvm)
analysis = utils.analyze_performance(existing_vg)
print(f"Analisi prestazioni: {analysis['recommendations']}")
'''
    print(example_code)

def example_backup_strategy():
    """Esempio: Strategia di backup con snapshot"""
    print("=== ESEMPIO: Backup con Snapshot ===")
    print("Strategia di backup sicura utilizzando snapshot LVM")
    print()

    example_code = '''
import time
from datetime import datetime

def backup_with_snapshot(vg_name, lv_name, backup_dir):
    """Backup sicuro con snapshot"""
    lvm = LVMManager()

    # 1. Crea snapshot
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    snapshot_name = f"{lv_name}_backup_{timestamp}"

    try:
        # Snapshot del 20% della dimensione LV originale
        lvm.create_snapshot(vg_name, lv_name, snapshot_name, "10G")

        # 2. Monta snapshot per backup
        snapshot_path = f"/dev/{vg_name}/{snapshot_name}"
        mount_point = f"/mnt/backup_{timestamp}"

        # Comandi per il backup
        backup_commands = [
            f"mkdir -p {mount_point}",
            f"mount {snapshot_path} {mount_point}",
            f"rsync -av {mount_point}/ {backup_dir}/",
            f"umount {mount_point}",
            f"rmdir {mount_point}"
        ]

        for cmd in backup_commands:
            print(f"Eseguendo: {cmd}")
            # subprocess.run(cmd.split())

        # 3. Rimuovi snapshot dopo backup
        lvm.remove_logical_volume(vg_name, snapshot_name)
        print(f"Backup completato: {backup_dir}")

    except Exception as e:
        print(f"Errore nel backup: {e}")
        # Cleanup snapshot in caso di errore
        try:
            lvm.remove_logical_volume(vg_name, snapshot_name)
        except:
            pass

# Esempio d'uso
backup_with_snapshot("vg_data", "lv_database", "/backup/database")
'''
    print(example_code)

def example_monitoring():
    """Esempio: Monitoraggio e manutenzione"""
    print("=== ESEMPIO: Monitoraggio Sistema ===")
    print("Come monitorare e mantenere un sistema LVM in produzione")
    print()

    example_code = '''
def daily_maintenance():
    """Manutenzione quotidiana del sistema LVM"""
    lvm = LVMManager()
    utils = LVMUtils(lvm)

    print("=== Manutenzione LVM ===")

    # 1. Validazione configurazione
    validation = utils.validate_configuration()
    print(f"Status sistema: {validation['status']}")

    if validation['issues']:
        print("⚠️  Problemi trovati:")
        for issue in validation['issues']:
            print(f"  - {issue}")

    # 2. Controllo spazio
    warnings = utils.monitor_space_usage(threshold_percent=85)
    if warnings:
        print("⚠️  Spazio quasi esaurito:")
        for warning in warnings:
            print(f"  - {warning['name']}: {warning['usage_percent']}%")

    # 3. Analisi prestazioni
    vgs = lvm.list_volume_groups()
    for vg in vgs:
        analysis = utils.analyze_performance(vg['vg_name'])
        if analysis['recommendations']:
            print(f"📊 Raccomandazioni per {vg['vg_name']}:")
            for rec in analysis['recommendations']:
                print(f"  - {rec}")

    # 4. Backup metadati
    backup_file = utils.backup_metadata("/var/backups/lvm-manager")
    print(f"✅ Backup metadati: {backup_file}")

    # 5. Report completo
    report = utils.generate_report(f"/var/log/lvm-report-{datetime.now().strftime('%Y%m%d')}.txt")
    print("✅ Report generato")

# Esegui manutenzione
daily_maintenance()
'''
    print(example_code)

def example_templates():
    """Esempio: Template per casi d'uso comuni"""
    print("=== ESEMPIO: Template Configurazioni ===")
    print("Template pre-configurati per diversi scenari")
    print()

    templates = {
        "workstation": {
            "description": "Configurazione per workstation sviluppatore",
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
            "description": "Server di posta elettronica",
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
            "description": "Server di file condivisi",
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
    """Applica un template predefinito"""
    templates = {...}  # Come sopra

    if template_name not in templates:
        print(f"Template {template_name} non trovato")
        return False

    template = templates[template_name]
    print(f"Applicando template: {template['description']}")

    # Setup automatico
    success = quick_setup(
        template['disks'][0],  # Disco principale
        template['vg_name'],
        template['layout']
    )

    if success and len(template['disks']) > 1:
        # Aggiungi dischi aggiuntivi
        lvm = LVMManager()
        lvm.set_dry_run(False)

        for disk in template['disks'][1:]:
            lvm.create_physical_volume(disk, force=True)
            lvm.extend_volume_group(template['vg_name'], [disk])

    return success

# Esempi d'uso
apply_template("workstation")
apply_template("mail_server")
apply_template("file_server")
'''
    print(example_code)

def example_troubleshooting():
    """Esempio: Risoluzione problemi comuni"""
    print("=== ESEMPIO: Troubleshooting ===")
    print("Come diagnosticare e risolvere problemi comuni")
    print()

    example_code = '''
def troubleshoot_lvm():
    """Diagnostica problemi LVM comuni"""

    print("🔍 Diagnostica Sistema LVM")

    # 1. Verifica servizi LVM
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

    # 2. Problemi comuni e soluzioni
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

    print("\\n🛠️  Soluzioni Problemi Comuni:")
    for problem, steps in solutions.items():
        print(f"\\n{problem}:")
        for step in steps:
            print(f"  - {step}")

troubleshoot_lvm()
'''
    print(example_code)

def main():
    """Esegue tutti gli esempi"""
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
            input("\nPremi ENTER per il prossimo esempio...")
            print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()