#!/usr/bin/env python3
"""Verify 60-upower-battery.hwdb matches both DMI and non-DMI batteries."""

import os
import shutil
import subprocess
import sys
import tempfile


def query_hwdb(systemd_hwdb: str, root: str, modalias: str) -> str:
    res = subprocess.run(
        [systemd_hwdb, f"--root={root}", "query", modalias],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


def update_hwdb(systemd_hwdb: str, root: str) -> None:
    subprocess.run(
        [systemd_hwdb, f"--root={root}", "update"],
        check=True,
        capture_output=True,
        text=True,
    )


def expect_query(
    systemd_hwdb: str, root: str, modalias: str, expected: str, label: str
) -> None:
    got = query_hwdb(systemd_hwdb, root, modalias)
    if got != expected:
        raise AssertionError(
            f"{label} ({modalias}): expected {expected!r}, got {got!r}"
        )


def main() -> int:
    if len(sys.argv) != 3:
        print(
            f"Usage: {sys.argv[0]} <systemd-hwdb> <path-to-60-upower-battery.hwdb>",
            file=sys.stderr,
        )
        return 2

    systemd_hwdb, hwdb_src = sys.argv[1], sys.argv[2]
    with tempfile.TemporaryDirectory(prefix="upower-hwdb-test-") as root:
        hwdb_dir = os.path.join(root, "etc", "udev", "hwdb.d")
        os.makedirs(hwdb_dir, exist_ok=True)
        shutil.copyfile(hwdb_src, os.path.join(hwdb_dir, "60-upower-battery.hwdb"))
        update_hwdb(systemd_hwdb, root)

        expected = "CHARGE_LIMIT=75,80"
        for modalias in (
            "battery:macsmc-battery:bq40z651:",
            "battery:macsmc-battery::",
            "battery:BAT0:L20C4PC0:dmi:bvnLENOVO:pnThinkPad:",
            "battery:macsmc-battery:bq20z451:dmi:bvnAuroraSilicon:",
        ):
            expect_query(systemd_hwdb, root, modalias, expected, "default")

        # Local overrides in 61-battery-local.hwdb must still take precedence
        # for both non-DMI and DMI-qualified entries.
        override_path = os.path.join(hwdb_dir, "61-battery-local.hwdb")
        with open(override_path, "w", encoding="utf-8") as fp:
            fp.write(
                "battery:macsmc-battery:*\n"
                " CHARGE_LIMIT=_,90\n\n"
                "battery:*:*:dmi:*bvnLENOVO*\n"
                " CHARGE_LIMIT=60,85\n"
            )
        update_hwdb(systemd_hwdb, root)

        for modalias in (
            "battery:macsmc-battery:bq40z651:",
            "battery:macsmc-battery:bq20z451:dmi:bvnAuroraSilicon:",
        ):
            expect_query(systemd_hwdb, root, modalias, "CHARGE_LIMIT=_,90", "override")

        expect_query(
            systemd_hwdb,
            root,
            "battery:BAT0:L20C4PC0:dmi:bvnLENOVO:pnThinkPad:",
            "CHARGE_LIMIT=60,85",
            "DMI override",
        )
        expect_query(
            systemd_hwdb,
            root,
            "battery:BAT0:OTHER:dmi:bvnDELL:pnXPS:",
            expected,
            "non-overridden BAT0",
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
