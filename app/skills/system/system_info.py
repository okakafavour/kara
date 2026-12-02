
import psutil


class SystemInfo:
    """
    Provides live system information.
    """

    def battery(self):

        battery = psutil.sensors_battery()

        if battery is None:
            return None

        return {
            "percent": round(battery.percent),
            "charging": battery.power_plugged,
            "seconds_left": battery.secsleft,
        }

    def cpu(self):

        return {
            "usage": psutil.cpu_percent(interval=1),
        }

    def cpu_sample(self):
        """
        Returns a non-blocking CPU usage measurement.
        """

        return {
            "usage": psutil.cpu_percent(interval=None),
        }

    def memory(self):

        memory = psutil.virtual_memory()

        return {
            "percent": memory.percent,
            "used": round(memory.used / (1024 ** 3), 2),
            "total": round(memory.total / (1024 ** 3), 2),
        }

    def disk(self):

        disk = psutil.disk_usage("/")

        return {
            "percent": disk.percent,
            "used": round(disk.used / (1024 ** 3), 2),
            "total": round(disk.total / (1024 ** 3), 2),
        }

    def temperature(self):
        """
        Returns available hardware temperature readings.
        """

        sensors = psutil.sensors_temperatures()

        readings = []

        for sensor_name, entries in sensors.items():

            for entry in entries:

                readings.append({
                    "sensor": sensor_name,
                    "label": entry.label or "Unnamed",
                    "temperature": entry.current,
                })

        return {
            "sensors": readings,
        }

    def swap(self):
        """
        Returns swap memory usage.
        """

        swap = psutil.swap_memory()

        return {
            "used": round(swap.used / (1024 ** 3), 2),
            "total": round(swap.total / (1024 ** 3), 2),
            "percent": swap.percent,
        }

    def processes(self):
        """
        Returns the top five processes by CPU and memory usage.

        Each process includes its creation time so that
        system-care actions can verify process identity
        before attempting an operation.
        """

        process_list = []

        for process in psutil.process_iter(
            [
                "pid",
                "name",
                "cpu_percent",
                "memory_percent",
                "create_time",
            ]
        ):

            try:
                info = process.info

                process_list.append({
                    "pid": info["pid"],
                    "name": info["name"] or "Unknown",
                    "create_time": info.get("create_time"),
                    "cpu_percent": info["cpu_percent"] or 0.0,
                    "memory_percent": round(
                        info["memory_percent"] or 0.0,
                        2,
                    ),
                })

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):
                continue

        top_cpu = sorted(
            process_list,
            key=lambda item: item["cpu_percent"],
            reverse=True,
        )[:5]

        top_memory = sorted(
            process_list,
            key=lambda item: item["memory_percent"],
            reverse=True,
        )[:5]

        return {
            "top_cpu": top_cpu,
            "top_memory": top_memory,
        }
