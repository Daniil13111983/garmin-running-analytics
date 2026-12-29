"""Small binary fixtures generated in memory. No exported user data."""
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fitdecode.utils import compute_crc

from analytics_core import comparable
from fit_source import load_directory


def fixture(start=1100000000, *, sport=1, pause=False, gap=False, missing_alt=False):
    # FIT record (20), session (18) and event (21) definitions, little endian.
    def definition(local, global_id, fields):
        return struct.pack("<BBBHB", 0x40 + local, 0, 0, global_id, len(fields)) + bytes(
            value for field in fields for value in field
        )

    stamp = (253, 4, 0x86)
    body = bytearray(definition(0, 20, [stamp, (3, 1, 2), (6, 2, 0x84), (2, 2, 0x84)]))
    body += definition(1, 18, [(5, 1, 0)])
    body += definition(2, 21, [stamp, (0, 1, 0), (1, 1, 0)])
    for seconds in range(0, 16 * 60 + 1, 6):
        if gap and seconds == 690:
            continue
        if pause and seconds in (612, 624):
            body += struct.pack("<BIBB", 2, start + seconds, 0, int(seconds == 612))
        body += struct.pack("<BIBHH", 0, start + seconds, 135, 3000,
                            65535 if missing_alt else 3000)
    body += bytes([1, sport])
    raw = struct.pack("<BBHI4s", 12, 16, 2000, len(body), b".FIT") + body
    return raw + struct.pack("<H", compute_crc(raw))


class BinaryFIT(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_import_and_duplicate(self):
        for name in ("run.fit", "copy.FIT"):
            (self.folder / name).write_bytes(fixture())
        (self.folder / "ride.fit").write_bytes(fixture(sport=2))
        (self.folder / "bad.fit").write_bytes(b"bad")
        batch = load_directory(self.folder)
        self.assertEqual(batch.skipped, 3)
        rows = comparable(batch.data, "hr", 135, 1)
        self.assertEqual(rows.minute.tolist(), [10, 11, 12])
        self.assertAlmostEqual(rows.pace.mean(), 1000 / 3)

    def test_pause_and_gap(self):
        (self.folder / "run.fit").write_bytes(fixture(pause=True, gap=True))
        rows = comparable(load_directory(self.folder).data, "hr", 135, 1)
        self.assertEqual(rows.minute.tolist(), [12])

    def test_unknown_altitude(self):
        (self.folder / "run.fit").write_bytes(fixture(missing_alt=True))
        self.assertTrue(comparable(load_directory(self.folder).data, "hr", 135, 1).empty)

    def test_no_fallback_to_simulated_data(self):
        with self.assertRaises(ValueError):
            load_directory(self.folder)
