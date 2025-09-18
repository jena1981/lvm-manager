#!/usr/bin/env python3
"""
LVM Manager CLI - Interfaccia utente interattiva per la gestione LVM
Interfaccia semplice e guidata per operazioni LVM sicure
"""

import sys
import os
import json
from typing import List, Dict, Any, Optional
import argparse
from datetime import datetime

# Importa il manager LVM
from lvm_manager import LVMManager, LVMError, LVMSafetyError

class LVMCli:
    """Interfaccia a riga di comando per LVM Manager"""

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
        """Aggiunge colori al testo se il terminale li supporta"""
        if os.isatty(sys.stdout.fileno()):
            return f"{self.colors.get(color, '')}{text}{self.colors['end']}"
        return text

    def print_header(self, title: str) -> None:
        """Stampa un header colorato"""
        print(f"\n{self.colorize('=' * 60, 'cyan')}")
        print(f"{self.colorize(title.center(60), 'bold')}")
        print(f"{self.colorize('=' * 60, 'cyan')}")

    def print_warning(self, message: str) -> None:
        """Stampa un messaggio di warning"""
        print(f"{self.colorize('⚠️  WARNING:', 'yellow')} {message}")

    def print_error(self, message: str) -> None:
        """Stampa un messaggio di errore"""
        print(f"{self.colorize('❌ ERROR:', 'red')} {message}")

    def print_success(self, message: str) -> None:
        """Stampa un messaggio di successo"""
        print(f"{self.colorize('✅ SUCCESS:', 'green')} {message}")

    def print_info(self, message: str) -> None:
        """Stampa un messaggio informativo"""
        print(f"{self.colorize('ℹ️  INFO:', 'blue')} {message}")

    def confirm_action(self, message: str, default: bool = False) -> bool:
        """Richiede conferma dall'utente"""
        default_text = "Y/n" if default else "y/N"
        response = input(f"{self.colorize('❓', 'yellow')} {message} [{default_text}]: ").strip().lower()

        if not response:
            return default

        return response in ['y', 'yes', 'si', 's']

    def select_from_list(self, items: List[Dict], title: str, display_key: str, return_key: str = None) -> Optional[Any]:
        """Permette all'utente di selezionare da una lista"""
        if not items:
            self.print_info("Nessun elemento disponibile")
            return None

        print(f"\n{self.colorize(title, 'bold')}")
        for i, item in enumerate(items):
            print(f"{i + 1}. {item[display_key]}")

        try:
            choice = int(input(f"\nSeleziona (1-{len(items)}) o 0 per annullare: "))
            if choice == 0:
                return None
            if 1 <= choice <= len(items):
                return items[choice - 1].get(return_key or display_key)
            else:
                self.print_error("Selezione non valida")
                return None
        except ValueError:
            self.print_error("Inserisci un numero valido")
            return None

    def get_size_input(self, prompt: str) -> str:
        """Ottiene input per le dimensioni con validazione"""
        while True:
            size = input(f"{prompt} (es: 10G, 500M, 2T): ").strip()
            if not size:
                continue

            # Validazione formato
            import re
            if re.match(r'^\d+(\.\d+)?[kmgtKMGT]?[bB]?$', size):
                return size
            else:
                self.print_error("Formato non valido. Usa: 10G, 500M, 2T, etc.")

    def show_system_overview(self) -> None:
        """Mostra una panoramica del sistema"""
        self.print_header("PANORAMICA SISTEMA LVM")

        try:
            overview = self.lvm.get_system_overview()

            # Dischi disponibili
            print(f"\n{self.colorize('📀 DISCHI DISPONIBILI:', 'bold')}")
            disks = overview['available_disks']
            if disks:
                for disk in disks:
                    status = "✅ Disponibile" if disk['is_available'] else "❌ In uso"
                    print(f"  {disk['name']} ({disk['size']}) - {status}")
            else:
                print("  Nessun disco trovato")

            # Physical Volumes
            print(f"\n{self.colorize('🔧 PHYSICAL VOLUMES:', 'bold')}")
            pvs = overview['physical_volumes']
            if pvs:
                for pv in pvs:
                    vg = pv.get('vg_name', 'Non assegnato')
                    print(f"  {pv['pv_name']} -> VG: {vg} ({pv.get('pv_size', 'N/A')})")
            else:
                print("  Nessun Physical Volume trovato")

            # Volume Groups
            print(f"\n{self.colorize('📦 VOLUME GROUPS:', 'bold')}")
            vgs = overview['volume_groups']
            if vgs:
                for vg in vgs:
                    free = vg.get('vg_free', '0')
                    size = vg.get('vg_size', 'N/A')
                    print(f"  {vg['vg_name']}: {size} totale, {free} libero")
            else:
                print("  Nessun Volume Group trovato")

            # Logical Volumes
            print(f"\n{self.colorize('💾 LOGICAL VOLUMES:', 'bold')}")
            lvs = overview['logical_volumes']
            if lvs:
                for lv in lvs:
                    print(f"  {lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})")
            else:
                print("  Nessun Logical Volume trovato")

        except Exception as e:
            self.print_error(f"Errore nel recuperare la panoramica: {e}")

    def wizard_create_pv(self) -> None:
        """Wizard per la creazione di Physical Volumes"""
        self.print_header("CREAZIONE PHYSICAL VOLUME")

        try:
            # Mostra dischi disponibili
            disks = self.lvm.discover_available_disks()
            available_disks = [d for d in disks if d['is_available']]

            if not available_disks:
                self.print_info("Nessun disco disponibile per la creazione di PV")
                return

            print(f"\n{self.colorize('Dischi disponibili:', 'bold')}")
            for i, disk in enumerate(available_disks):
                print(f"{i + 1}. {disk['name']} ({disk['size']})")

            choice = self.select_from_list(available_disks, "Seleziona disco per PV:", 'name', 'name')
            if not choice:
                return

            # Conferma
            if not self.confirm_action(f"Creare PV su {choice}? Tutti i dati saranno persi!"):
                self.print_info("Operazione annullata")
                return

            # Creazione
            self.lvm.create_physical_volume(choice, force=True)
            self.print_success(f"Physical Volume creato su {choice}")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_vg(self) -> None:
        """Wizard per la creazione di Volume Groups"""
        self.print_header("CREAZIONE VOLUME GROUP")

        try:
            # Lista PV disponibili (non in uso)
            all_pvs = self.lvm.list_physical_volumes()
            available_pvs = [pv for pv in all_pvs if not pv.get('vg_name')]

            if not available_pvs:
                self.print_info("Nessun Physical Volume disponibile")
                return

            # Nome VG
            vg_name = input("Nome del Volume Group: ").strip()
            if not vg_name:
                self.print_error("Nome richiesto")
                return

            # Selezione PV
            print(f"\n{self.colorize('Physical Volumes disponibili:', 'bold')}")
            selected_pvs = []

            for pv in available_pvs:
                if self.confirm_action(f"Includere {pv['pv_name']} ({pv.get('pv_size', 'N/A')})?"):
                    selected_pvs.append(pv['pv_name'])

            if not selected_pvs:
                self.print_error("Almeno un PV deve essere selezionato")
                return

            # PE Size
            pe_size = input("Physical Extent size (default: 4m): ").strip() or "4m"

            # Conferma
            print(f"\n{self.colorize('Configurazione VG:', 'bold')}")
            print(f"Nome: {vg_name}")
            print(f"PV: {', '.join(selected_pvs)}")
            print(f"PE Size: {pe_size}")

            if not self.confirm_action("Confermi la creazione?"):
                self.print_info("Operazione annullata")
                return

            # Creazione
            self.lvm.create_volume_group(vg_name, selected_pvs, pe_size)
            self.print_success(f"Volume Group {vg_name} creato")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_extend_vg(self) -> None:
        """Wizard per l'estensione di Volume Groups"""
        self.print_header("ESTENSIONE VOLUME GROUP")

        try:
            # Seleziona VG esistente
            vgs = self.lvm.list_volume_groups()
            if not vgs:
                self.print_info("Nessun Volume Group trovato")
                return

            vg_name = self.select_from_list(vgs, "Seleziona Volume Group da estendere:", 'vg_name', 'vg_name')
            if not vg_name:
                return

            # PV disponibili
            all_pvs = self.lvm.list_physical_volumes()
            available_pvs = [pv for pv in all_pvs if not pv.get('vg_name')]

            if not available_pvs:
                self.print_info("Nessun Physical Volume disponibile per l'estensione")
                return

            # Selezione PV
            selected_pvs = []
            for pv in available_pvs:
                if self.confirm_action(f"Aggiungere {pv['pv_name']} ({pv.get('pv_size', 'N/A')})?"):
                    selected_pvs.append(pv['pv_name'])

            if not selected_pvs:
                self.print_error("Almeno un PV deve essere selezionato")
                return

            # Conferma
            if not self.confirm_action(f"Estendere VG {vg_name} con {', '.join(selected_pvs)}?"):
                self.print_info("Operazione annullata")
                return

            # Estensione
            self.lvm.extend_volume_group(vg_name, selected_pvs)
            self.print_success(f"Volume Group {vg_name} esteso")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_lv(self) -> None:
        """Wizard per la creazione di Logical Volumes"""
        self.print_header("CREAZIONE LOGICAL VOLUME")

        try:
            # Seleziona VG
            vgs = self.lvm.list_volume_groups()
            if not vgs:
                self.print_info("Nessun Volume Group trovato")
                return

            vg_name = self.select_from_list(vgs, "Seleziona Volume Group:", 'vg_name', 'vg_name')
            if not vg_name:
                return

            # Nome LV
            lv_name = input("Nome del Logical Volume: ").strip()
            if not lv_name:
                self.print_error("Nome richiesto")
                return

            # Dimensione
            size = self.get_size_input("Dimensione LV")

            # Filesystem
            filesystems = ['ext4', 'ext3', 'xfs', 'btrfs', 'none']
            print(f"\n{self.colorize('Filesystem:', 'bold')}")
            for i, fs in enumerate(filesystems):
                print(f"{i + 1}. {fs}")

            try:
                fs_choice = int(input("Seleziona filesystem (default: ext4): ") or "1")
                filesystem = filesystems[fs_choice - 1] if 1 <= fs_choice <= len(filesystems) else 'ext4'
            except (ValueError, IndexError):
                filesystem = 'ext4'

            if filesystem == 'none':
                filesystem = None

            # Conferma
            print(f"\n{self.colorize('Configurazione LV:', 'bold')}")
            print(f"VG: {vg_name}")
            print(f"Nome: {lv_name}")
            print(f"Dimensione: {size}")
            print(f"Filesystem: {filesystem or 'Nessuno'}")

            if not self.confirm_action("Confermi la creazione?"):
                self.print_info("Operazione annullata")
                return

            # Creazione
            self.lvm.create_logical_volume(vg_name, lv_name, size, filesystem)
            self.print_success(f"Logical Volume {vg_name}/{lv_name} creato")

            if filesystem:
                mount_point = f"/mnt/{lv_name}"
                self.print_info(f"Puoi montare il volume con:")
                self.print_info(f"mkdir -p {mount_point}")
                self.print_info(f"mount /dev/{vg_name}/{lv_name} {mount_point}")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_extend_lv(self) -> None:
        """Wizard per l'estensione di Logical Volumes"""
        self.print_header("ESTENSIONE LOGICAL VOLUME")

        try:
            # Seleziona LV
            lvs = self.lvm.list_logical_volumes()
            if not lvs:
                self.print_info("Nessun Logical Volume trovato")
                return

            # Crea lista di display per LV
            lv_display = []
            for lv in lvs:
                display_name = f"{lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})"
                lv_display.append({
                    'display': display_name,
                    'vg_name': lv['vg_name'],
                    'lv_name': lv['lv_name']
                })

            selected = self.select_from_list(lv_display, "Seleziona Logical Volume:", 'display')
            if not selected:
                return

            vg_name = selected['vg_name']
            lv_name = selected['lv_name']

            # Nuova dimensione
            new_size = self.get_size_input("Nuova dimensione totale")

            # Resize filesystem
            resize_fs = self.confirm_action("Ridimensionare automaticamente il filesystem?", default=True)

            # Conferma
            print(f"\n{self.colorize('Configurazione estensione:', 'bold')}")
            print(f"LV: {vg_name}/{lv_name}")
            print(f"Nuova dimensione: {new_size}")
            print(f"Resize filesystem: {'Sì' if resize_fs else 'No'}")

            if not self.confirm_action("Confermi l'estensione?"):
                self.print_info("Operazione annullata")
                return

            # Estensione
            self.lvm.extend_logical_volume(vg_name, lv_name, new_size, resize_fs)
            self.print_success(f"Logical Volume {vg_name}/{lv_name} esteso")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def wizard_create_snapshot(self) -> None:
        """Wizard per la creazione di snapshot"""
        self.print_header("CREAZIONE SNAPSHOT")

        try:
            # Seleziona LV per snapshot
            lvs = self.lvm.list_logical_volumes()
            if not lvs:
                self.print_info("Nessun Logical Volume trovato")
                return

            lv_display = []
            for lv in lvs:
                display_name = f"{lv['vg_name']}/{lv['lv_name']} ({lv.get('lv_size', 'N/A')})"
                lv_display.append({
                    'display': display_name,
                    'vg_name': lv['vg_name'],
                    'lv_name': lv['lv_name']
                })

            selected = self.select_from_list(lv_display, "Seleziona LV per snapshot:", 'display')
            if not selected:
                return

            vg_name = selected['vg_name']
            lv_name = selected['lv_name']

            # Nome snapshot
            snapshot_name = input(f"Nome snapshot (default: {lv_name}_snap): ").strip()
            if not snapshot_name:
                snapshot_name = f"{lv_name}_snap"

            # Dimensione snapshot
            size = self.get_size_input("Dimensione snapshot (suggerito: 20% del LV originale)")

            # Conferma
            print(f"\n{self.colorize('Configurazione snapshot:', 'bold')}")
            print(f"LV originale: {vg_name}/{lv_name}")
            print(f"Nome snapshot: {snapshot_name}")
            print(f"Dimensione: {size}")

            if not self.confirm_action("Confermi la creazione dello snapshot?"):
                self.print_info("Operazione annullata")
                return

            # Creazione
            self.lvm.create_snapshot(vg_name, lv_name, snapshot_name, size)
            self.print_success(f"Snapshot {snapshot_name} creato")

        except (LVMError, LVMSafetyError) as e:
            self.print_error(str(e))

    def toggle_dry_run(self) -> None:
        """Toggle modalità dry run"""
        current = self.lvm.dry_run
        self.lvm.set_dry_run(not current)
        status = "ABILITATA" if not current else "DISABILITATA"
        self.print_info(f"Modalità Dry Run: {status}")

    def show_menu(self) -> None:
        """Mostra il menu principale"""
        self.print_header("LVM MANAGER - MENU PRINCIPALE")

        dry_run_status = self.colorize("🔒 DRY RUN", "yellow") if self.lvm.dry_run else self.colorize("🚨 LIVE", "red")
        print(f"Modalità: {dry_run_status}")

        menu_options = [
            ("1", "Panoramica sistema", self.show_system_overview),
            ("2", "Crea Physical Volume", self.wizard_create_pv),
            ("3", "Crea Volume Group", self.wizard_create_vg),
            ("4", "Estendi Volume Group", self.wizard_extend_vg),
            ("5", "Crea Logical Volume", self.wizard_create_lv),
            ("6", "Estendi Logical Volume", self.wizard_extend_lv),
            ("7", "Crea Snapshot", self.wizard_create_snapshot),
            ("8", "Toggle Dry Run", self.toggle_dry_run),
            ("0", "Esci", None)
        ]

        print()
        for key, description, _ in menu_options:
            print(f"{self.colorize(key, 'cyan')}. {description}")

        return menu_options

    def run(self) -> None:
        """Esegue l'interfaccia interattiva"""
        try:
            while True:
                menu_options = self.show_menu()

                choice = input(f"\n{self.colorize('Seleziona opzione:', 'bold')} ").strip()

                if choice == "0":
                    self.print_info("Arrivederci!")
                    break

                # Trova e esegui l'opzione
                option_found = False
                for key, _, function in menu_options:
                    if choice == key and function:
                        print()
                        function()
                        input(f"\n{self.colorize('Premi INVIO per continuare...', 'cyan')}")
                        option_found = True
                        break

                if not option_found and choice != "0":
                    self.print_error("Opzione non valida")

        except KeyboardInterrupt:
            print(f"\n{self.colorize('Operazione interrotta dall\'utente', 'yellow')}")
        except Exception as e:
            self.print_error(f"Errore inaspettato: {e}")


def main():
    """Funzione principale"""
    parser = argparse.ArgumentParser(description="LVM Manager - Gestione sicura delle partizioni LVM")
    parser.add_argument("--no-dry-run", action="store_true", help="Disabilita modalità dry run")
    parser.add_argument("--overview", action="store_true", help="Mostra solo panoramica sistema")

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
        print("\nOperazione interrotta")
        sys.exit(1)
    except Exception as e:
        print(f"Errore: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()