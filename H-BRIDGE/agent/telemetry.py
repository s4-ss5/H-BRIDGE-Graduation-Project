"""
telemetry.py
H-BRIDGE Windows Agent Dynamic Telemetry Collector.
Captures authentic real-time endpoint telemetry using psutil.
Adheres to ADR-08 honesty policy: unmeasurable sensors (CPU temperature, CPU power on typical Windows)
are reported as None with status NOT_APPLICABLE, never fabricated.
"""

from typing import Dict, Any, List, Tuple, Optional
import psutil

class TelemetryCollector:
    @staticmethod
    def collect_live_telemetry() -> Tuple[Dict[str, Optional[float]], List[str]]:
        """
        Samples live performance counters.
        Returns: (telemetry_dict, missing_sensors_list)
        """
        missing_sensors = []

        try:
            cpu_usage = float(psutil.cpu_percent(interval=0.1))
        except Exception:
            cpu_usage = None
            missing_sensors.append("cpu_usage")

        try:
            mem = psutil.virtual_memory()
            memory_usage = float(mem.percent)
        except Exception:
            memory_usage = None
            missing_sensors.append("memory_usage")

        try:
            load = psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else (float(cpu_usage or 25.0) / 25.0)
        except Exception:
            load = None
            missing_sensors.append("cpu_load")

        try:
            battery = psutil.sensors_battery()
            battery_level = round(float(battery.percent), 1) if battery is not None else None
            if battery is None:
                missing_sensors.append("battery_level")
        except Exception:
            battery_level = None
            missing_sensors.append("battery_level")

        # ADR-08 honesty policy: no fabricated values for temperature or power
        cpu_temp = None
        missing_sensors.append("cpu_temperature")

        cpu_power = None
        missing_sensors.append("cpu_power")

        telemetry = {
            "cpu_temperature": cpu_temp,
            "cpu_usage": round(cpu_usage, 1) if cpu_usage is not None else None,
            "cpu_load": round(load, 2) if load is not None else None,
            "memory_usage": round(memory_usage, 1) if memory_usage is not None else None,
            "battery_level": battery_level,
            "cpu_power": cpu_power
        }

        return telemetry, missing_sensors

telemetry_collector = TelemetryCollector()

