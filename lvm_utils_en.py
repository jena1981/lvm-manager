#!/usr/bin/env python3
"""
LVM Utils - Advanced utilities for LVM management
Support functions for complex operations and automation
"""

import json
import subprocess
import re
from typing import Dict, List, Tuple, Any, Optional
from pathlib import Path
import time

from lvm_manager_en import LVMManager, LVMError, LVMSafetyError

class LVMUtils:
    """Advanced LVM utilities"""

    def __init__(self, lvm_manager: LVMManager):
        self.lvm = lvm_manager

    def calculate_optimal_pe_size(self, total_size_gb: float) -> str:
        """Calculate optimal Physical Extent size"""
        if total_size_gb < 100:
            return "4m"
        elif total_size_gb < 1000:
            return "8m"
        elif total_size_gb < 10000:
            return "16m"
        else:
            return "32m"

    def suggest_lv_layout(self, vg_name: str, use_case: str = "general") -> List[Dict[str, Any]]:
        """Suggest optimal layout for Logical Volumes"""
        vgs = self.lvm.list_volume_groups()
        vg = next((v for v in vgs if v['vg_name'] == vg_name), None)

        if not vg:
            raise LVMError(f"Volume Group {vg_name} not found")

        free_size = vg.get('vg_free', '0B')
        total_size = vg.get('vg_size', '0B')

        # Convert to GB for calculations
        free_gb = self._parse_size_to_gb(free_size)
        total_gb = self._parse_size_to_gb(total_size)

        layouts = {
            "general": [
                {"name": "root", "size_percent": 30, "filesystem": "ext4", "description": "Operating system"},
                {"name": "home", "size_percent": 40, "filesystem": "ext4", "description": "User directories"},
                {"name": "var", "size_percent": 20, "filesystem": "ext4", "description": "Logs and variable data"},
                {"name": "swap", "size_percent": 10, "filesystem": "swap", "description": "Swap memory"}
            ],
            "database": [
                {"name": "data", "size_percent": 70, "filesystem": "ext4", "description": "Database data"},
                {"name": "logs", "size_percent": 20, "filesystem": "ext4", "description": "Database logs"},
                {"name": "backup", "size_percent": 10, "filesystem": "ext4", "description": "Temporary backups"}
            ],
            "web": [
                {"name": "www", "size_percent": 60, "filesystem": "ext4", "description": "Web content"},
                {"name": "logs", "size_percent": 25, "filesystem": "ext4", "description": "Web server logs"},
                {"name": "cache", "size_percent": 15, "filesystem": "ext4", "description": "Application cache"}
            ]
        }

        layout = layouts.get(use_case, layouts["general"])
        suggested_lvs = []

        for lv_config in layout:
            size_gb = (free_gb * lv_config["size_percent"]) / 100
            size_str = f"{size_gb:.1f}G"

            suggested_lvs.append({
                "name": lv_config["name"],
                "size": size_str,
                "filesystem": lv_config["filesystem"],
                "description": lv_config["description"],
                "vg_name": vg_name
            })

        return suggested_lvs

    def _parse_size_to_gb(self, size_str: str) -> float:
        """Convert size string to GB"""
        size_str = size_str.upper().replace('B', '').strip()

        if not size_str or size_str == '0':
            return 0.0

        multipliers = {
            'K': 1024**1,
            'M': 1024**2,
            'G': 1024**3,
            'T': 1024**4
        }

        if size_str[-1] in multipliers:
            value = float(size_str[:-1])
            multiplier = multipliers[size_str[-1]]
            return (value * multiplier) / (1024**3)  # Convert to GB
        else:
            return float(size_str) / (1024**3)

    def analyze_performance(self, vg_name: str) -> Dict[str, Any]:
        """Analyze Volume Group performance"""
        try:
            # Get PV information for the VG
            cmd = ['pvs', '--units', 'b', '--noheadings', '-o', 'pv_name,pv_size,pv_free,vg_name']
            success, output, error = self.lvm._run_command(cmd, False)

            if not success:
                raise LVMError(f"Analysis error: {error}")

            pvs_in_vg = []
            for line in output.strip().split('\n'):
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 4 and parts[3] == vg_name:
                        pv_info = {
                            'name': parts[0],
                            'size': int(parts[1].replace('B', '')),
                            'free': int(parts[2].replace('B', '')),
                            'used_percent': 0
                        }
                        pv_info['used_percent'] = ((pv_info['size'] - pv_info['free']) / pv_info['size']) * 100
                        pvs_in_vg.append(pv_info)

            # Analysis
            analysis = {
                'vg_name': vg_name,
                'pv_count': len(pvs_in_vg),
                'total_size': sum(pv['size'] for pv in pvs_in_vg),
                'total_free': sum(pv['free'] for pv in pvs_in_vg),
                'pvs': pvs_in_vg,
                'recommendations': []
            }

            # Generate recommendations
            if analysis['pv_count'] == 1:
                analysis['recommendations'].append("Consider adding another PV to improve performance")

            avg_usage = sum(pv['used_percent'] for pv in pvs_in_vg) / len(pvs_in_vg)
            if avg_usage > 80:
                analysis['recommendations'].append("High usage: consider expanding the VG")

            # Check balance
            usage_values = [pv['used_percent'] for pv in pvs_in_vg]
            if max(usage_values) - min(usage_values) > 20:
                analysis['recommendations'].append("Unbalanced PVs: consider pvmove to rebalance")

            return analysis

        except Exception as e:
            raise LVMError(f"Performance analysis error: {e}")

    def create_maintenance_script(self, output_file: str) -> bool:
        """Create automatic maintenance script"""
        script_content = """#!/bin/bash
# Automatically generated LVM maintenance script
# Run this script regularly for monitoring

echo "=== LVM Maintenance Report $(date) ==="
echo

echo "Physical Volumes:"
pvs
echo

echo "Volume Groups:"
vgs
echo

echo "Logical Volumes:"
lvs
echo

echo "Checking for errors..."
vgck 2>/dev/null || echo "No volume groups to check"

echo "Disk usage of mounted LVs:"
df -h | grep -E "mapper|dev.*lv"
echo

echo "=== End Report ==="
"""

        try:
            with open(output_file, 'w') as f:
                f.write(script_content)

            # Make executable
            Path(output_file).chmod(0o755)
            return True

        except Exception as e:
            raise LVMError(f"Error creating script: {e}")

    def backup_metadata(self, backup_dir: str) -> str:
        """Backup LVM metadata"""
        from datetime import datetime
        import tarfile

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = f"{backup_dir}/lvm_metadata_backup_{timestamp}.tar.gz"

        try:
            Path(backup_dir).mkdir(parents=True, exist_ok=True)

            # Create metadata backup
            with tarfile.open(backup_file, 'w:gz') as tar:
                # Backup current configuration
                config = self.lvm.get_system_overview()
                config_file = f"{backup_dir}/lvm_config_{timestamp}.json"

                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)

                tar.add(config_file, arcname=f"lvm_config_{timestamp}.json")

                # Backup physical LVM metadata
                metadata_dirs = ['/etc/lvm', '/var/lib/lvm']
                for metadata_dir in metadata_dirs:
                    if Path(metadata_dir).exists():
                        tar.add(metadata_dir, arcname=Path(metadata_dir).name)

                # Remove temporary file
                Path(config_file).unlink()

            return backup_file

        except Exception as e:
            raise LVMError(f"Metadata backup error: {e}")

    def monitor_space_usage(self, threshold_percent: int = 80) -> List[Dict[str, Any]]:
        """Monitor space usage and report nearly full volumes"""
        warnings = []

        try:
            # Check VGs
            vgs = self.lvm.list_volume_groups()
            for vg in vgs:
                total_size = self._parse_size_to_gb(vg.get('vg_size', '0'))
                free_size = self._parse_size_to_gb(vg.get('vg_free', '0'))

                if total_size > 0:
                    usage_percent = ((total_size - free_size) / total_size) * 100
                    if usage_percent > threshold_percent:
                        warnings.append({
                            'type': 'vg',
                            'name': vg['vg_name'],
                            'usage_percent': round(usage_percent, 1),
                            'free_space': vg.get('vg_free', '0'),
                            'recommendation': 'Extend VG or clean space'
                        })

            # Check mounted filesystems
            success, output, error = self.lvm._run_command(['df', '-h'], False)
            if success:
                for line in output.split('\n')[1:]:  # Skip header
                    if '/dev/mapper/' in line or '/dev/' in line and 'lv' in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            usage_str = parts[4].replace('%', '')
                            try:
                                usage_percent = int(usage_str)
                                if usage_percent > threshold_percent:
                                    warnings.append({
                                        'type': 'filesystem',
                                        'name': parts[0],
                                        'usage_percent': usage_percent,
                                        'available': parts[3],
                                        'mountpoint': parts[5] if len(parts) > 5 else 'Unknown',
                                        'recommendation': 'Extend LV or clean files'
                                    })
                            except ValueError:
                                continue

            return warnings

        except Exception as e:
            self.lvm._log(f"Space monitoring error: {e}", "ERROR")
            return []

    def optimize_layout(self, vg_name: str, dry_run: bool = True) -> List[str]:
        """Optimize Volume Group layout"""
        recommendations = []

        try:
            # Analyze performance
            analysis = self.analyze_performance(vg_name)

            # Recommendations based on analysis
            if analysis['pv_count'] > 1:
                # Check balance
                pvs = analysis['pvs']
                usage_values = [pv['used_percent'] for pv in pvs]
                max_usage = max(usage_values)
                min_usage = min(usage_values)

                if max_usage - min_usage > 15:
                    most_used_pv = max(pvs, key=lambda x: x['used_percent'])
                    least_used_pv = min(pvs, key=lambda x: x['used_percent'])

                    recommendations.append(
                        f"Balance PVs: move data from {most_used_pv['name']} "
                        f"({most_used_pv['used_percent']:.1f}%) to {least_used_pv['name']} "
                        f"({least_used_pv['used_percent']:.1f}%)"
                    )

                    if not dry_run:
                        # Implement pvmove for balancing
                        self.lvm._log("Starting PV balancing operation", "INFO")
                        # Note: pvmove is complex operation, implement with caution

            # Check fragmentation
            lvs = self.lvm.list_logical_volumes()
            vg_lvs = [lv for lv in lvs if lv.get('vg_name') == vg_name]

            if len(vg_lvs) > 10:
                recommendations.append(
                    "High number of LVs: consider consolidation to reduce fragmentation"
                )

            return recommendations

        except Exception as e:
            raise LVMError(f"Optimization error: {e}")

    def validate_configuration(self) -> Dict[str, Any]:
        """Validate current LVM configuration"""
        issues = []
        warnings = []
        info = []

        try:
            # Check metadata consistency
            success, output, error = self.lvm._run_command(['vgck'], False)
            if not success and "No volume groups found" not in error:
                issues.append(f"VG verification error: {error}")

            # Check orphan PVs
            pvs = self.lvm.list_physical_volumes()
            orphan_pvs = [pv for pv in pvs if not pv.get('vg_name')]
            if orphan_pvs:
                warnings.append(f"Orphan PVs found: {[pv['pv_name'] for pv in orphan_pvs]}")

            # Check old snapshots
            lvs = self.lvm.list_logical_volumes()
            snapshots = [lv for lv in lvs if 'snap' in lv.get('lv_name', '').lower()]
            if snapshots:
                snapshot_names = [f"{lv['vg_name']}/{lv['lv_name']}" for lv in snapshots]
                info.append(f"Snapshots found: {snapshot_names}")

            # Check available space
            space_warnings = self.monitor_space_usage(85)
            if space_warnings:
                warnings.extend([f"Space nearly exhausted: {w['name']}" for w in space_warnings])

            return {
                'status': 'healthy' if not issues else 'issues_found',
                'issues': issues,
                'warnings': warnings,
                'info': info,
                'timestamp': time.time()
            }

        except Exception as e:
            return {
                'status': 'error',
                'issues': [f"Validation error: {e}"],
                'warnings': [],
                'info': [],
                'timestamp': time.time()
            }

    def generate_report(self, output_file: str = None) -> str:
        """Generate comprehensive LVM system report"""
        from datetime import datetime

        try:
            overview = self.lvm.get_system_overview()
            validation = self.validate_configuration()

            report = f"""
# LVM System Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## System Overview
- Available Disks: {len(overview['available_disks'])}
- Physical Volumes: {len(overview['physical_volumes'])}
- Volume Groups: {len(overview['volume_groups'])}
- Logical Volumes: {len(overview['logical_volumes'])}

## Validation Status: {validation['status'].upper()}

### Issues
{chr(10).join(['- ' + issue for issue in validation['issues']]) if validation['issues'] else 'None found'}

### Warnings
{chr(10).join(['- ' + warning for warning in validation['warnings']]) if validation['warnings'] else 'None found'}

## Physical Volumes Detail
"""
            for pv in overview['physical_volumes']:
                vg = pv.get('vg_name', 'Unassigned')
                report += f"- {pv['pv_name']}: {pv.get('pv_size', 'N/A')} -> VG: {vg}\n"

            report += "\n## Volume Groups Detail\n"
            for vg in overview['volume_groups']:
                report += f"- {vg['vg_name']}: {vg.get('vg_size', 'N/A')} total, {vg.get('vg_free', 'N/A')} free\n"

            report += "\n## Logical Volumes Detail\n"
            for lv in overview['logical_volumes']:
                report += f"- {lv['vg_name']}/{lv['lv_name']}: {lv.get('lv_size', 'N/A')}\n"

            if output_file:
                with open(output_file, 'w') as f:
                    f.write(report)

            return report

        except Exception as e:
            raise LVMError(f"Report generation error: {e}")

# Standalone utility functions
def quick_setup(disk_path: str, vg_name: str, lv_configs: List[Dict]) -> bool:
    """Quick setup: PV + VG + LVs in one operation"""
    try:
        lvm = LVMManager()
        lvm.set_dry_run(False)  # For quick setup, execute for real

        # Create PV
        lvm.create_physical_volume(disk_path, force=True)

        # Create VG
        lvm.create_volume_group(vg_name, [disk_path])

        # Create LVs
        for lv_config in lv_configs:
            lvm.create_logical_volume(
                vg_name,
                lv_config['name'],
                lv_config['size'],
                lv_config.get('filesystem', 'ext4')
            )

        return True

    except Exception as e:
        print(f"Quick setup error: {e}")
        return False


if __name__ == "__main__":
    # Utilities test
    try:
        lvm = LVMManager()
        utils = LVMUtils(lvm)

        print("=== LVM Utils Test ===")
        validation = utils.validate_configuration()
        print(f"Validation Status: {validation['status']}")

        if validation['issues']:
            print("Issues found:", validation['issues'])

    except Exception as e:
        print(f"Error in utils test: {e}")