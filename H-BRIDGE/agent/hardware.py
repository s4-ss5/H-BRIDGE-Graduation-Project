"""
hardware.py
H-BRIDGE Windows Agent Static Hardware Identity Extractor (Gate 1).

Extracts the 8 standard physical indicators from the host Windows workstation:
1. System UUID
2. Motherboard Serial
3. BIOS Serial / Version
4. CPU Processor ID
5. TPM 2.0 Identifier
6. Physical Disk Serial Numbers
7. Video Controller (GPU) Names
8. Physical Network Adapter MAC Addresses

HONESTY POLICY (ADR-08 extended to static identity - anti-fabrication):
- An indicator is reported EXACTLY as the host reports it, or as the
  sentinel AGENT_UNMEASURED when its WMI/psutil source is unavailable.
- The agent NEVER substitutes placeholder or baseline values. A machine
  whose SMBIOS carries "To be filled by O.E.M." is reported verbatim so the
  backend spoof blacklist (RULE-02) can reject it.
- Multi-value indicators (disks / GPUs / MACs) report the FULL list, never
  truncated to a single entry.
- collect_with_status() returns a per-indicator MEASURED / UNMEASURED report
  so the console output can show which sensors were actually read.
"""

import json
import subprocess
import sys
import psutil
from typing import Dict, Any, List, Tuple

UNMEASURED = "AGENT_UNMEASURED"

def _run_cmd(cmd: List[str]) -> str:
    """Runs a command and returns its trimmed stdout (empty string on failure)."""
    try:
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if res.returncode == 0 and res.stdout:
            return res.stdout.strip()
        return ""
    except Exception:
        return ""

def _scalar_from_output(out: str) -> str:
    """First non-empty value line; wmic prints a header line first, skip it."""
    lines = [l.strip() for l in (out or "").splitlines() if l.strip()]
    if not lines:
        return ""
    if len(lines) == 1:
        return lines[0]
    # Multiple lines: wmic-style output has the column header first
    # (header is alphabetic, value usually contains digits/hex).
    candidate = lines[1] if len(lines) > 1 else lines[0]
    return candidate

def _list_from_output(out: str) -> List[str]:
    """All value lines, in order, header removed if present (wmic style)."""
    lines = [l.strip() for l in (out or "").splitlines() if l.strip()]
    if len(lines) > 1 and lines[0] and not any(ch.isdigit() for ch in lines[0]):
        # Heuristic: a pure-alphabetic first line above multiple rows is a header
        lines = lines[1:]
    return lines

def _ps() -> List[str]:
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command"]

class HardwareExtractor:
    @staticmethod
    def get_system_uuid() -> str:
        val = _scalar_from_output(_run_cmd(_ps() + ["(Get-CimInstance Win32_ComputerSystemProduct).UUID"]))
        if not val:
            val = _scalar_from_output(_run_cmd(["wmic", "csproduct", "get", "uuid"]))
        return val if val else UNMEASURED

    @staticmethod
    def get_motherboard_serial() -> str:
        val = _scalar_from_output(_run_cmd(_ps() + ["(Get-CimInstance Win32_BaseBoard).SerialNumber"]))
        if not val:
            val = _scalar_from_output(_run_cmd(["wmic", "baseboard", "get", "serialnumber"]))
        return val if val else UNMEASURED

    @staticmethod
    def get_bios_serial() -> str:
        val = _scalar_from_output(_run_cmd(_ps() + ["(Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion"]))
        if not val:
            val = _scalar_from_output(_run_cmd(["wmic", "bios", "get", "smbiosbiosversion"]))
        return val if val else UNMEASURED

    @staticmethod
    def get_cpu_info() -> str:
        val = _scalar_from_output(_run_cmd(_ps() + ["(Get-CimInstance Win32_Processor).ProcessorId"]))
        if not val:
            val = _scalar_from_output(_run_cmd(["wmic", "cpu", "get", "processorid"]))
        return val if val else UNMEASURED

    @staticmethod
    def get_tpm_identity() -> str:
        # 1. Native Windows tpmtool (standard user permitted, no admin required)
        out = _run_cmd(["tpmtool", "getdeviceinformation"])
        if out:
            m_id, m_ver = "", ""
            for line in out.splitlines():
                line_str = line.strip()
                if line_str.startswith("-TPM Manufacturer ID:"):
                    m_id = line_str.split(":", 1)[1].strip()
                elif line_str.startswith("-TPM Manufacturer Version:"):
                    m_ver = line_str.split(":", 1)[1].strip()
            if m_id:
                ver_part = f"-{m_ver}" if m_ver else ""
                return f"TPM-2.0-{m_id}{ver_part}"

        # 2. Non-elevated Windows registry query (HKLM TPM service record)
        try:
            import winreg, struct
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\TPM\WMI") as k:
                mid, _ = winreg.QueryValueEx(k, "TaskManufacturerId")
                fw, _ = winreg.QueryValueEx(k, "TaskFirmwareVersion")
                mid_str = struct.pack("<I", mid).decode("latin1", errors="ignore").strip()
                if mid_str:
                    ver_part = f"-{fw}" if fw else ""
                    return f"TPM-2.0-{mid_str}{ver_part}"
        except Exception:
            pass

        # 3. Fallback: PowerShell Get-Tpm / CIM (accessible if elevated)
        val = _scalar_from_output(_run_cmd(_ps() + ["(Get-Tpm).ManufacturerIdTxt"]))
        if not val:
            val = _scalar_from_output(_run_cmd(_ps() + [
                "(Get-CimInstance -Namespace root/cimv2/Security/MicrosoftTpm -ClassName Win32_Tpm | Select-Object -ExpandProperty ManufacturerIdTxt)"
            ]))
        if val:
            return f"TPM-2.0-{val}"
        return UNMEASURED

    @staticmethod
    def get_disk_serials() -> List[str]:
        out = _run_cmd(_ps() + ["(Get-CimInstance Win32_DiskDrive).SerialNumber"])
        serials = _list_from_output(out)
        if not serials:
            serials = _list_from_output(_run_cmd(["wmic", "diskdrive", "get", "serialnumber"]))
        return [s for s in serials if s] if serials else [UNMEASURED]

    @staticmethod
    def get_gpu_names() -> List[str]:
        # 1. Ultra-fast direct registry enumeration (<2ms, non-elevated, immune to WMI timeouts)
        try:
            import winreg
            gpus: List[str] = []
            key_path = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as k:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, i)
                        i += 1
                        if sub.isdigit():
                            with winreg.OpenKey(k, sub) as sk:
                                try:
                                    desc, _ = winreg.QueryValueEx(sk, "DriverDesc")
                                    if desc and "Basic Display" not in desc and desc not in gpus:
                                        gpus.append(desc)
                                except Exception:
                                    pass
                    except OSError:
                        break
            if gpus:
                return gpus
        except Exception:
            pass

        # 2. Fallback: PowerShell CIM (with extended timeout)
        out = _run_cmd(_ps() + ["(Get-CimInstance Win32_VideoController).Name"])
        names = _list_from_output(out)
        return [n for n in names if n] if names else [UNMEASURED]

    @staticmethod
    def get_mac_addresses() -> List[str]:
        macs: List[str] = []
        try:
            for iface, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == psutil.AF_LINK and addr.address:
                        clean_mac = addr.address.replace("-", ":").upper()
                        if clean_mac and clean_mac != "00:00:00:00:00:00" and clean_mac not in macs:
                            macs.append(clean_mac)
        except Exception:
            pass
        return macs if macs else [UNMEASURED]

    @classmethod
    def collect_with_status(cls) -> Tuple[Dict[str, Any], Dict[str, str]]:
        """
        Collects the Gate 1 indicator dictionary together with a per-indicator
        honesty report: MEASURED when a real host value was read,
        UNMEASURED when the source was unavailable (sentinel value kept).
        """
        indicators = cls.collect_all()
        status_report: Dict[str, str] = {}
        for key, val in indicators.items():
            values = val if isinstance(val, list) else [val]
            ok = bool(values) and all(v and v != UNMEASURED for v in values)
            status_report[key] = "MEASURED" if ok else "UNMEASURED"
        return indicators, status_report

    @classmethod
    def _collect_wmi_batch(cls) -> Dict[str, Any]:
        """
        Fetches WMI scalar and disk identifiers in a single PowerShell invocation
        to avoid 5 sequential PowerShell cold-starts (~1.5-2.5s savings).
        Returns empty dict on error so callers fall back cleanly per field.
        """
        ps_script = (
            "$ErrorActionPreference='SilentlyContinue';"
            "$cs=Get-CimInstance Win32_ComputerSystemProduct|Select-Object -First 1;"
            "$bb=Get-CimInstance Win32_BaseBoard|Select-Object -First 1;"
            "$bi=Get-CimInstance Win32_BIOS|Select-Object -First 1;"
            "$cp=Get-CimInstance Win32_Processor|Select-Object -First 1;"
            "$dk=@(Get-CimInstance Win32_DiskDrive|%{$_.SerialNumber}|?{$_}|%{\"$_\".Trim()}|?{$_});"
            "[PSCustomObject]@{"
            "system_uuid=if($cs.UUID){\"$($cs.UUID)\".Trim()}else{\"\"};"
            "motherboard_serial=if($bb.SerialNumber){\"$($bb.SerialNumber)\".Trim()}else{\"\"};"
            "bios_serial=if($bi.SMBIOSBIOSVersion){\"$($bi.SMBIOSBIOSVersion)\".Trim()}else{\"\"};"
            "cpu_information=if($cp.ProcessorId){\"$($cp.ProcessorId)\".Trim()}else{\"\"};"
            "disk_serials=$dk"
            "}|ConvertTo-Json -Compress"
        )
        out = _run_cmd(_ps() + [ps_script])
        if not out:
            return {}
        try:
            parsed = json.loads(out)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    @classmethod
    def collect_all(cls) -> Dict[str, Any]:
        """
        Collects normalized indicator dictionary conforming to Gate 1 specification.
        Uses a single batched WMI call first, then falls back individually for any missing fields.
        """
        wmi = cls._collect_wmi_batch()
        raw_disks = wmi.get("disk_serials")
        if isinstance(raw_disks, list):
            disks = [str(s).strip() for s in raw_disks if str(s).strip()]
        elif isinstance(raw_disks, str) and raw_disks.strip():
            disks = [raw_disks.strip()]
        else:
            disks = []

        return {
            "system_uuid": wmi.get("system_uuid") or cls.get_system_uuid(),
            "motherboard_serial": wmi.get("motherboard_serial") or cls.get_motherboard_serial(),
            "bios_serial": wmi.get("bios_serial") or cls.get_bios_serial(),
            "cpu_information": wmi.get("cpu_information") or cls.get_cpu_info(),
            "tpm_identity": cls.get_tpm_identity(),
            "disk_serials": disks if disks else cls.get_disk_serials(),
            "gpu_names": cls.get_gpu_names(),
            "mac_addresses": cls.get_mac_addresses()
        }

hardware_extractor = HardwareExtractor()
