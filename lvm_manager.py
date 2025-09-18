#!/usr/bin/env python3
"""
LVM Manager Tool - Gestione completa e sicura delle partizioni LVM
Creato per semplificare la gestione LVM con controlli di sicurezza avanzati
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
    """Eccezione personalizzata per errori LVM"""
    pass

class LVMSafetyError(Exception):
    """Eccezione per violazioni delle regole di sicurezza"""
    pass

class LVMManager:
    """Gestione completa e sicura delle operazioni LVM"""

    def __init__(self):
        self.dry_run = True
        self.backup_dir = "/var/backups/lvm-manager"
        self.log_file = "/var/log/lvm-manager.log"
        self.config_backup = f"{self.backup_dir}/lvm_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        # Controlli di sicurezza
        self._check_root_privileges()
        self._ensure_backup_directory()
        self._backup_current_config()

    def _check_root_privileges(self) -> None:
        """Verifica che il tool sia eseguito con privilegi di root"""
        if os.geteuid() != 0:
            raise LVMError("Il tool deve essere eseguito con privilegi di root")

    def _ensure_backup_directory(self) -> None:
        """Assicura che la directory di backup esista"""
        try:
            Path(self.backup_dir).mkdir(parents=True, exist_ok=True)
            Path(os.path.dirname(self.log_file)).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise LVMError(f"Impossibile creare directory di backup: {e}")

    def _log(self, message: str, level: str = "INFO") -> None:
        """Log delle operazioni con timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] [{level}] {message}\n"

        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry)
        except Exception:
            pass

        print(f"[{level}] {message}")

    def _run_command(self, command: List[str], dry_run_check: bool = True) -> Tuple[bool, str, str]:
        """Esegue un comando con controlli di sicurezza"""
        cmd_str = ' '.join(command)

        if dry_run_check and self.dry_run:
            self._log(f"DRY RUN: {cmd_str}", "DEBUG")
            return True, f"DRY RUN: {cmd_str}", ""

        self._log(f"Eseguendo: {cmd_str}")

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode == 0:
                self._log(f"Comando completato con successo")
                return True, result.stdout, result.stderr
            else:
                self._log(f"Comando fallito con codice {result.returncode}: {result.stderr}", "ERROR")
                return False, result.stdout, result.stderr

        except subprocess.TimeoutExpired:
            self._log(f"Timeout del comando: {cmd_str}", "ERROR")
            return False, "", "Timeout del comando"
        except Exception as e:
            self._log(f"Errore nell'esecuzione del comando: {e}", "ERROR")
            return False, "", str(e)

    def _backup_current_config(self) -> None:
        """Backup della configurazione LVM corrente"""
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

            self._log(f"Backup configurazione salvato in: {self.config_backup}")
        except Exception as e:
            self._log(f"Errore nel backup della configurazione: {e}", "WARNING")

    def discover_available_disks(self) -> List[Dict[str, Any]]:
        """Scoperta automatica dei dischi disponibili"""
        self._log("Scoperta dischi disponibili...")

        success, output, error = self._run_command(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE'], False)

        if not success:
            raise LVMError(f"Errore nella scoperta dei dischi: {error}")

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
            raise LVMError("Errore nel parsing dell'output di lsblk")

    def _is_disk_available_for_lvm(self, device: Dict) -> bool:
        """Verifica se un disco è disponibile per l'uso con LVM"""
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
        """Lista tutti i Physical Volumes"""
        success, output, error = self._run_command(['pvs', '--reportformat', 'json'], False)

        if not success:
            if "No physical volumes found" in error:
                return []
            raise LVMError(f"Errore nel listare i PV: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('pv', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def list_volume_groups(self) -> List[Dict[str, str]]:
        """Lista tutti i Volume Groups"""
        success, output, error = self._run_command(['vgs', '--reportformat', 'json'], False)

        if not success:
            if "No volume groups found" in error:
                return []
            raise LVMError(f"Errore nel listare i VG: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('vg', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def list_logical_volumes(self) -> List[Dict[str, str]]:
        """Lista tutti i Logical Volumes"""
        success, output, error = self._run_command(['lvs', '--reportformat', 'json'], False)

        if not success:
            if "No logical volumes found" in error:
                return []
            raise LVMError(f"Errore nel listare i LV: {error}")

        try:
            data = json.loads(output)
            return data.get('report', [{}])[0].get('lv', [])
        except (json.JSONDecodeError, KeyError, IndexError):
            return []

    def create_physical_volume(self, device: str, force: bool = False) -> bool:
        """Crea un Physical Volume con controlli di sicurezza"""
        self._log(f"Creazione PV su {device}")

        if not self._validate_device_path(device):
            raise LVMSafetyError(f"Percorso dispositivo non valido: {device}")

        if not self._device_exists(device):
            raise LVMSafetyError(f"Dispositivo non esistente: {device}")

        if not force and not self._confirm_device_safe(device):
            raise LVMSafetyError(f"Dispositivo {device} contiene dati. Usa force=True per sovrascrivere")

        command = ['pvcreate']
        if force:
            command.append('-ff')
        command.append(device)

        success, output, error = self._run_command(command)

        if success:
            self._log(f"PV creato con successo su {device}")
            return True
        else:
            raise LVMError(f"Errore nella creazione del PV: {error}")

    def create_volume_group(self, vg_name: str, devices: List[str], pe_size: str = "4m") -> bool:
        """Crea un Volume Group"""
        self._log(f"Creazione VG {vg_name} con dispositivi {devices}")

        if not self._validate_vg_name(vg_name):
            raise LVMSafetyError(f"Nome VG non valido: {vg_name}")

        if self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} già esistente")

        for device in devices:
            if not self._is_pv(device):
                raise LVMSafetyError(f"Dispositivo {device} non è un PV valido")

        command = ['vgcreate', '-s', pe_size, vg_name] + devices
        success, output, error = self._run_command(command)

        if success:
            self._log(f"VG {vg_name} creato con successo")
            return True
        else:
            raise LVMError(f"Errore nella creazione del VG: {error}")

    def extend_volume_group(self, vg_name: str, devices: List[str]) -> bool:
        """Estende un Volume Group aggiungendo PV"""
        self._log(f"Estensione VG {vg_name} con dispositivi {devices}")

        if not self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} non esistente")

        for device in devices:
            if not self._is_pv(device):
                raise LVMSafetyError(f"Dispositivo {device} non è un PV valido")
            if self._pv_in_use(device):
                raise LVMSafetyError(f"PV {device} già in uso")

        command = ['vgextend', vg_name] + devices
        success, output, error = self._run_command(command)

        if success:
            self._log(f"VG {vg_name} esteso con successo")
            return True
        else:
            raise LVMError(f"Errore nell'estensione del VG: {error}")

    def create_logical_volume(self, vg_name: str, lv_name: str, size: str, filesystem: str = "ext4") -> bool:
        """Crea un Logical Volume con filesystem"""
        self._log(f"Creazione LV {lv_name} di {size} nel VG {vg_name}")

        if not self._vg_exists(vg_name):
            raise LVMSafetyError(f"Volume Group {vg_name} non esistente")

        if not self._validate_lv_name(lv_name):
            raise LVMSafetyError(f"Nome LV non valido: {lv_name}")

        if self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {lv_name} già esistente nel VG {vg_name}")

        if not self._validate_size_format(size):
            raise LVMSafetyError(f"Formato dimensione non valido: {size}")

        command = ['lvcreate', '-L', size, '-n', lv_name, vg_name]
        success, output, error = self._run_command(command)

        if not success:
            raise LVMError(f"Errore nella creazione del LV: {error}")

        if filesystem and not self.dry_run:
            self._create_filesystem(f"/dev/{vg_name}/{lv_name}", filesystem)

        self._log(f"LV {lv_name} creato con successo")
        return True

    def extend_logical_volume(self, vg_name: str, lv_name: str, new_size: str, resize_fs: bool = True) -> bool:
        """Estende un Logical Volume e opzionalmente il filesystem"""
        self._log(f"Estensione LV {vg_name}/{lv_name} a {new_size}")

        if not self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {vg_name}/{lv_name} non esistente")

        if not self._validate_size_format(new_size):
            raise LVMSafetyError(f"Formato dimensione non valido: {new_size}")

        lv_path = f"/dev/{vg_name}/{lv_name}"

        if not self._check_vg_free_space(vg_name, new_size):
            raise LVMSafetyError(f"Spazio insufficiente nel VG {vg_name}")

        if resize_fs:
            command = ['lvextend', '-r', '-L', new_size, lv_path]
        else:
            command = ['lvextend', '-L', new_size, lv_path]

        success, output, error = self._run_command(command)

        if success:
            self._log(f"LV {vg_name}/{lv_name} esteso con successo")
            return True
        else:
            raise LVMError(f"Errore nell'estensione del LV: {error}")

    def create_snapshot(self, vg_name: str, lv_name: str, snapshot_name: str, size: str) -> bool:
        """Crea uno snapshot di un Logical Volume"""
        self._log(f"Creazione snapshot {snapshot_name} di {vg_name}/{lv_name}")

        if not self._lv_exists(vg_name, lv_name):
            raise LVMSafetyError(f"Logical Volume {vg_name}/{lv_name} non esistente")

        if self._lv_exists(vg_name, snapshot_name):
            raise LVMSafetyError(f"Snapshot {snapshot_name} già esistente")

        command = ['lvcreate', '-L', size, '-s', '-n', snapshot_name, f"/dev/{vg_name}/{lv_name}"]
        success, output, error = self._run_command(command)

        if success:
            self._log(f"Snapshot {snapshot_name} creato con successo")
            return True
        else:
            raise LVMError(f"Errore nella creazione dello snapshot: {error}")

    def _validate_device_path(self, device: str) -> bool:
        """Valida il percorso del dispositivo"""
        return re.match(r'^/dev/[a-zA-Z0-9_/]+$', device) is not None

    def _device_exists(self, device: str) -> bool:
        """Verifica se il dispositivo esiste"""
        return Path(device).exists()

    def _confirm_device_safe(self, device: str) -> bool:
        """Verifica se il dispositivo è sicuro da utilizzare"""
        success, output, error = self._run_command(['file', '-s', device], False)

        if success and 'data' in output.lower():
            return True

        success, output, error = self._run_command(['blkid', device], False)
        return not success

    def _validate_vg_name(self, name: str) -> bool:
        """Valida il nome del Volume Group"""
        return re.match(r'^[a-zA-Z0-9_.-]+$', name) is not None and len(name) <= 128

    def _validate_lv_name(self, name: str) -> bool:
        """Valida il nome del Logical Volume"""
        return re.match(r'^[a-zA-Z0-9_.-]+$', name) is not None and len(name) <= 128

    def _validate_size_format(self, size: str) -> bool:
        """Valida il formato della dimensione"""
        return re.match(r'^\d+(\.\d+)?[kmgtKMGT]?[bB]?$', size) is not None

    def _vg_exists(self, vg_name: str) -> bool:
        """Verifica se un Volume Group esiste"""
        success, output, error = self._run_command(['vgs', vg_name], False)
        return success

    def _lv_exists(self, vg_name: str, lv_name: str) -> bool:
        """Verifica se un Logical Volume esiste"""
        success, output, error = self._run_command(['lvs', f"{vg_name}/{lv_name}"], False)
        return success

    def _is_pv(self, device: str) -> bool:
        """Verifica se un dispositivo è un Physical Volume"""
        success, output, error = self._run_command(['pvs', device], False)
        return success

    def _pv_in_use(self, device: str) -> bool:
        """Verifica se un PV è già in uso"""
        pvs = self.list_physical_volumes()
        for pv in pvs:
            if pv.get('pv_name') == device and pv.get('vg_name'):
                return True
        return False

    def _check_vg_free_space(self, vg_name: str, required_size: str) -> bool:
        """Verifica lo spazio libero nel Volume Group"""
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
        """Converte una dimensione in bytes"""
        size = size.upper().replace('B', '')

        multipliers = {
            'K': 1024, 'M': 1024**2, 'G': 1024**3, 'T': 1024**4
        }

        if size[-1] in multipliers:
            return int(float(size[:-1]) * multipliers[size[-1]])
        else:
            return int(size)

    def _create_filesystem(self, device: str, fstype: str) -> bool:
        """Crea un filesystem sul dispositivo"""
        self._log(f"Creazione filesystem {fstype} su {device}")

        fs_commands = {
            'ext4': ['mkfs.ext4', '-F'],
            'ext3': ['mkfs.ext3', '-F'],
            'xfs': ['mkfs.xfs', '-f'],
            'btrfs': ['mkfs.btrfs', '-f']
        }

        if fstype not in fs_commands:
            raise LVMSafetyError(f"Filesystem {fstype} non supportato")

        command = fs_commands[fstype] + [device]
        success, output, error = self._run_command(command)

        if success:
            self._log(f"Filesystem {fstype} creato con successo")
            return True
        else:
            raise LVMError(f"Errore nella creazione del filesystem: {error}")

    def get_system_overview(self) -> Dict[str, Any]:
        """Panoramica completa del sistema LVM"""
        return {
            'available_disks': self.discover_available_disks(),
            'physical_volumes': self.list_physical_volumes(),
            'volume_groups': self.list_volume_groups(),
            'logical_volumes': self.list_logical_volumes(),
            'timestamp': datetime.now().isoformat()
        }

    def set_dry_run(self, enabled: bool) -> None:
        """Abilita/disabilita la modalità dry run"""
        self.dry_run = enabled
        self._log(f"Modalità dry run: {'ABILITATA' if enabled else 'DISABILITATA'}")


def main():
    """Funzione principale per test"""
    try:
        lvm = LVMManager()

        print("=== LVM Manager Tool ===")
        print(f"Modalità Dry Run: {lvm.dry_run}")
        print(f"Directory backup: {lvm.backup_dir}")
        print(f"File di log: {lvm.log_file}")

        overview = lvm.get_system_overview()

        print("\n=== Panoramica Sistema ===")
        print(f"Dischi disponibili: {len(overview['available_disks'])}")
        print(f"Physical Volumes: {len(overview['physical_volumes'])}")
        print(f"Volume Groups: {len(overview['volume_groups'])}")
        print(f"Logical Volumes: {len(overview['logical_volumes'])}")

    except Exception as e:
        print(f"Errore: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()