
import argparse
import ctypes
import json
import os
import random
import subprocess
import sys

libc = ctypes.CDLL("libc.so.6")

libc.malloc.argtypes = [ctypes.c_size_t]
libc.malloc.restype = ctypes.c_void_p

libc.free.argtypes = [ctypes.c_void_p]
libc.free.restype = None

libc.malloc_usable_size.argtypes = [ctypes.c_void_p]
libc.malloc_usable_size.restype = ctypes.c_size_t


def get_maps():
    mappings = []

    with open("/proc/self/maps", "r") as f:
        for line in f:
            parts = line.strip().split(maxsplit=5)

            address_range = parts[0]
            permissions = parts[1]
            offset = parts[2]
            device = parts[3]
            inode = parts[4]
            pathname = parts[5] if len(parts) > 5 else ""

            start, end = address_range.split("-")

            mappings.append({
                "start": int(start, 16),
                "end": int(end, 16),
                "permissions": permissions,
                "offset": offset,
                "device": device,
                "inode": inode,
                "pathname": pathname
            })

    return mappings


def find_mapping(address, mappings):
    for mapping in mappings:
        if mapping["start"] <= address < mapping["end"]:
            return mapping

    return None


def allocate(size):
    ptr = libc.malloc(size)

    if not ptr:
        raise MemoryError(f"malloc failed for {size} bytes")

    address = ctypes.cast(ptr, ctypes.c_void_p).value

    # Touch every page so the allocation is actually used.
    page_size = os.sysconf("SC_PAGE_SIZE")

    for offset in range(0, size, page_size):
        ctypes.c_ubyte.from_address(address + offset).value = 123

    # Touch the last byte too.
    ctypes.c_ubyte.from_address(address + size - 1).value = 123

    usable = libc.malloc_usable_size(ptr)

    return {
        "ptr": ptr,
        "address": address,
        "requested": size,
        "usable": usable
    }


def describe_allocation(allocation, mappings):
    mapping = find_mapping(allocation["address"], mappings)

    if mapping is None:
        return {
            "requested": allocation["requested"],
            "address": hex(allocation["address"]),
            "error": "Mapping not found"
        }

    return {
        "requested_bytes": allocation["requested"],
        "requested_kib": round(allocation["requested"] / 1024, 2),
        "usable_bytes": allocation["usable"],
        "address": hex(allocation["address"]),
        "page_aligned": allocation["address"] % os.sysconf("SC_PAGE_SIZE") == 0,
        "mapping_start": hex(mapping["start"]),
        "mapping_end": hex(mapping["end"]),
        "mapping_size": mapping["end"] - mapping["start"],
        "mapping_permissions": mapping["permissions"],
        "mapping_path": mapping["pathname"] or "[anonymous]",
        "distance_from_mapping_start": allocation["address"] - mapping["start"]
    }


def single_test(size):
    allocation = allocate(size)
    mappings = get_maps()

    result = describe_allocation(allocation, mappings)

    print(json.dumps(result, indent=2))

    # Keep allocation alive until after maps have been inspected.
    libc.free(allocation["ptr"])


def batch_test(sizes):
    allocations = []

    try:
        for size in sizes:
            allocations.append(allocate(size))

        mappings = get_maps()

        print("\nBATCH ALLOCATION RESULTS\n")

        mapping_groups = {}

        for index, allocation in enumerate(allocations):
            result = describe_allocation(allocation, mappings)

            mapping_key = (
                result.get("mapping_start"),
                result.get("mapping_end")
            )

            mapping_groups.setdefault(mapping_key, []).append(index)

            print(f"\nAllocation #{index + 1}")
            print(json.dumps(result, indent=2))

        print("\nMAPPING SHARING SUMMARY\n")

        for mapping, indexes in mapping_groups.items():
            print(
                f"Mapping {mapping[0]} - {mapping[1]}: "
                f"allocations {[i + 1 for i in indexes]}"
            )

    finally:
        for allocation in allocations:
            libc.free(allocation["ptr"])


def run_isolated(size):
    command = [
        sys.executable,
        os.path.abspath(__file__),
        "--single",
        str(size)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"FAILED for {size} bytes:")
        print(result.stderr)
        return

    data = json.loads(result.stdout)

    print(
        f"{data['requested_kib']:>8} KiB | "
        f"usable={data['usable_bytes']:>9} | "
        f"address={data['address']} | "
        f"mapping={data['mapping_start']} - {data['mapping_end']} | "
        f"mapping_size={data['mapping_size']} | "
        f"offset={data['distance_from_mapping_start']} | "
        f"{data['mapping_permissions']}"
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--single", type=int)
    parser.add_argument("--batch", action="store_true")
    parser.add_argument("--random", type=int, default=20)

    args = parser.parse_args()

    if args.single is not None:
        single_test(args.single)
        return

    fixed_kib = [x for x in range(120, 141)]

    sizes = [x * 1024 for x in fixed_kib]

    rng = random.Random(42)

    random_sizes = [
        rng.randint(100 * 1024, 1024 * 1024)
        for _ in range(args.random)
    ]

    all_sizes = sorted(set(sizes + random_sizes))

    print(f"Page size: {os.sysconf('SC_PAGE_SIZE')} bytes")
    print(f"Testing {len(all_sizes)} allocation sizes\n")

    if args.batch:
        batch_test(all_sizes)
        return

    print(
        " SIZE KiB | USABLE BYTES | ADDRESS | MAPPING | "
        "MAPPING SIZE | OFFSET | PERMISSIONS"
    )
    print("-" * 130)

    for size in all_sizes:
        run_isolated(size)


if __name__ == "__main__":
    main()
