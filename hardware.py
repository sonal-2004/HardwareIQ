
"""Safe, read-only hardware inspection tools for HardwareIQ."""

import json
import platform
import re
import shutil
import subprocess
import shlex

from types import MappingProxyType


# Approved commands with fixed arguments
COMMANDS = MappingProxyType({
    "get_cpu_info": (
        "lscpu", "-J"
    ),
    "get_memory_summary": (
        "free", "-b"
    ),
    "get_block_devices": (
        "lsblk", "-J", "-b", "-o",
        "NAME,SIZE,TYPE,MODEL,ROTA,TRAN"
    ),
    "get_gpu_info": (
        "lspci", "-mm"
    ),
    "get_memory_topology": (
        "dmidecode", "-t", "memory"
    ),
    "get_storage_usage": (
        "df", "-B1", "-P", "/"
    ),
})


PATH = "/usr/bin:/bin:/usr/sbin:/sbin"

WSL = "microsoft" in platform.release().lower()

GIB = 1073741824


# Tool descriptions for the LLM
DESCRIPTIONS = {
    "get_cpu_info":
        "Processor model, architecture, physical cores, "
        "logical CPUs and threads per core",

    "get_memory_summary":
        "Total, used, free and available RAM and swap",

    "get_block_devices":
        "Storage device models, capacity and transport "
        "such as SATA or NVMe",

    "get_gpu_info":
        "Visible PCI graphics controllers and GPU details",

    "get_memory_topology":
        "Physical RAM slots, installed modules and "
        "firmware maximum memory capacity",

    "get_storage_usage":
        "Remaining, used and total disk space on the "
        "Linux root filesystem",
}


def to_gib(value):
    """Convert bytes into GiB."""

    return round(value / GIB, 2)


def safe_int(value):
    """Safely convert a value into an integer."""

    try:
        return int(value)

    except (TypeError, ValueError):
        return None


def parse(name, raw):
    """Convert raw command output into structured data."""

    # CPU information
    if name == "get_cpu_info":

        raw_data = {
            item["field"].rstrip(":"): item["data"]
            for item in json.loads(raw)["lscpu"]
        }

        cores = safe_int(
            raw_data.get("Core(s) per socket")
        )

        sockets = safe_int(
            raw_data.get("Socket(s)")
        )

        logical_cpus = safe_int(
            raw_data.get("CPU(s)")
        )

        threads = safe_int(
            raw_data.get("Thread(s) per core")
        )

        physical_cores = (
            cores * sockets
            if cores is not None and sockets is not None
            else None
        )

        return {
            "processor_model": raw_data.get("Model name"),
            "architecture": raw_data.get("Architecture"),
            "physical_cores_visible": physical_cores,
            "logical_cpus": logical_cpus,
            "threads_per_core": threads,
            "sockets": sockets,
            "hypervisor": raw_data.get("Hypervisor vendor"),

            # Compatibility with the existing frontend
            "Model name": raw_data.get("Model name"),
            "CPU(s)": raw_data.get("CPU(s)"),
        }

    # RAM and swap information
    if name == "get_memory_summary":

        rows = {}

        for line in raw.splitlines():

            parts = line.split()

            if not parts:
                continue

            if parts[0] == "Mem:":

                keys = [
                    "total_bytes",
                    "used_bytes",
                    "free_bytes",
                    "shared_bytes",
                    "cache_bytes",
                    "available_bytes",
                ]

                values = list(map(int, parts[1:]))

                rows["Mem"] = dict(zip(keys, values))

            elif parts[0] == "Swap:":

                keys = [
                    "total_bytes",
                    "used_bytes",
                    "free_bytes",
                ]

                values = list(map(int, parts[1:]))

                rows["Swap"] = dict(zip(keys, values))

        if "Mem" not in rows:
            raise ValueError("Missing memory information")

        for category in rows.values():

            for key, value in list(category.items()):

                if key.endswith("_bytes"):

                    gib_key = key.replace("_bytes", "_gib")

                    category[gib_key] = to_gib(value)

        return rows

    # Storage device information
    if name == "get_block_devices":

        data = json.loads(raw)

        def normalize(devices):

            for device in devices:

                size = safe_int(device.get("size"))

                device["size_gib"] = (
                    to_gib(size)
                    if size is not None
                    else None
                )

                if device.get("children"):
                    normalize(device["children"])

        normalize(data.get("blockdevices", []))

        return data

    # GPU information
    if name == "get_gpu_info":

        controllers = []

        for line in raw.splitlines():

            if any(
                keyword in line.lower()
                for keyword in (
                    "vga compatible controller",
                    "3d controller",
                    "display controller",
                )
            ):

                fields = shlex.split(line)

                if len(fields) >= 4:

                    controllers.append({
                        "pci_address": fields[0],
                        "controller_type": fields[1],
                        "vendor": fields[2],
                        "model": fields[3],
                    })

        return {
            "controllers": controllers,
            "detected": bool(controllers),
            "note": (
                "No visible PCI graphics controller detected. "
                "This does not prove that the machine has no GPU."
                if not controllers
                else "Visible PCI graphics controllers."
            ),
        }

    # Physical RAM slots and upgrade information
    if name == "get_memory_topology":

        arrays = []
        devices = []

        for block in re.split(r"(?m)^Handle ", raw):

            fields = dict(
                re.findall(
                    r"(?m)^\s+([^:\n]+):\s*([^\n]+)",
                    block,
                )
            )

            if "\nPhysical Memory Array\n" in block:

                arrays.append({
                    key: fields.get(key)
                    for key in (
                        "Maximum Capacity",
                        "Number Of Devices",
                        "Use",
                    )
                })

            if "\nMemory Device\n" in block:

                devices.append({
                    key: fields.get(key)
                    for key in (
                        "Size",
                        "Locator",
                        "Speed",
                        "Type",
                    )
                })

        if not arrays and not devices:

            raise ValueError("No DMI memory records")

        empty_slots = 0
        occupied_slots = 0
        unknown_slots = 0

        for device in devices:

            size = device.get("Size")

            if size == "No Module Installed":

                empty_slots += 1

            elif size and re.fullmatch(
                r"\d+\s+(?:MB|GB|TB|kB)", size
            ):

                occupied_slots += 1

            else:

                unknown_slots += 1

        return {
            "arrays": arrays,
            "devices": devices,
            "reported_slots": len(devices),
            "empty_slots": empty_slots,
            "occupied_slots": occupied_slots,
            "unknown_slots": unknown_slots,
            "note": (
                "Firmware maximum capacity does not establish "
                "the maximum supported capacity per slot."
            ),
        }

    # Remaining disk space
    if name == "get_storage_usage":

        lines = raw.strip().splitlines()

        if len(lines) < 2:

            raise ValueError("Missing filesystem information")

        fields = lines[-1].split()

        if len(fields) < 6:

            raise ValueError("Invalid filesystem information")

        total = int(fields[1])
        used = int(fields[2])
        available_space = int(fields[3])

        return {
            "filesystem": fields[0],
            "total_bytes": total,
            "used_bytes": used,
            "available_bytes": available_space,
            "total_gib": to_gib(total),
            "used_gib": to_gib(used),
            "available_gib": to_gib(available_space),
            "usage_percent": fields[4],
            "mount_point": fields[5],
        }

    raise ValueError("Unknown parser")


def available():
    """Check which approved utilities are installed."""

    return {
        name: bool(shutil.which(command[0], path=PATH))
        for name, command in COMMANDS.items()
    }


def execute(name, args):
    """Execute only approved read-only hardware tools."""

    result = {
        "tool": name if isinstance(name, str) else "invalid",
        "scope": (
            "WSL2 guest; physical hardware may be hidden"
            if WSL
            else "Linux-visible hardware"
        ),
    }

    # Reject unknown tools and custom arguments
    if (
        not isinstance(name, str)
        or name not in COMMANDS
        or not isinstance(args, dict)
        or args
    ):

        return {
            **result,
            "status": "rejected",
            "error": (
                "Only registered tools with empty "
                "arguments are permitted."
            ),
        }

    # WSL cannot reliably expose physical RAM slots
    if name == "get_memory_topology" and WSL:

        return {
            **result,
            "status": "unavailable",
            "error": (
                "WSL cannot reliably expose physical "
                "RAM slots or motherboard upgrade limits."
            ),
        }

    command = COMMANDS[name]

    binary = shutil.which(command[0], path=PATH)

    if not binary:

        return {
            **result,
            "status": "unavailable",
            "error": "Required utility is not installed.",
        }

    try:

        process = subprocess.run(
            [binary, *command[1:]],
            shell=False,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
            stdin=subprocess.DEVNULL,
            env={
                "PATH": PATH,
                "LC_ALL": "C",
            },
            cwd="/",
        )

        data = parse(name, process.stdout)

        return {
            **result,
            "status": "ok",
            "data": data,
        }

    except subprocess.TimeoutExpired:

        return {
            **result,
            "status": "unavailable",
            "error": "Hardware inspection timed out.",
        }

    except subprocess.CalledProcessError as error:

        message = (error.stderr or "").lower()

        if any(
            word in message
            for word in (
                "permission",
                "root",
                "access denied",
                "operation not permitted",
            )
        ):

            reason = (
                "Permission denied. "
                "No automatic privilege elevation attempted."
            )

        else:

            reason = (
                "Hardware utility failed. "
                "Requested information is unavailable."
            )

        return {
            **result,
            "status": "unavailable",
            "error": reason,
        }

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
    ):

        return {
            **result,
            "status": "unavailable",
            "error": (
                "Could not inspect or parse hardware data."
            ),
        }
