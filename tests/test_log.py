from pathlib import Path
import tempfile
import unittest

from bus_client.log import append_row, read_rows, search, status, tail


class TestAppendRead(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "log.tsv"

    def test_round_trip(self):
        append_row(self.path, "a", "b", "STATUS", "hello world", timestamp="2026-01-01T00:00:00Z")
        rows = read_rows(self.path)
        self.assertEqual(rows, [("2026-01-01T00:00:00Z", "a", "b", "STATUS", "hello world")])

    def test_message_escaping(self):
        msg = "line1\nline2\twith tab"
        append_row(self.path, "a", "b", "STATUS", msg, timestamp="2026-01-01T00:00:00Z")
        self.assertEqual(read_rows(self.path)[0][4], msg)

    def test_metadata_must_fit_one_field_before_creating_log(self):
        path = self.path.parent / "new" / "log.tsv"
        fields = dict(sender="a", recipient="b", type_="STATUS", timestamp="2026-01-01T00:00:00Z")
        for name in fields:
            for delimiter in ("\t", "\r", "\n"):
                with self.subTest(field=name, delimiter=delimiter):
                    args = {**fields, name: fields[name] + delimiter}
                    with self.assertRaisesRegex(ValueError, name):
                        append_row(path, message="hello", **args)
                    self.assertFalse(path.parent.exists())

    def test_rejected_append_keeps_existing_bytes(self):
        append_row(self.path, "a", "b", "STATUS", "first")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            append_row(self.path, "a", "b", "STATUS\n", "second")
        self.assertEqual(self.path.read_bytes(), before)

    def test_one_record_per_message_round_trip(self):
        messages = [
            r"C:\temp\notes\report",
            'She said "ready".\r\nNext\tstep',
            "\\\t\\\n\\\r\\",
            "café ☕",
            "",
        ]
        expected = []
        for message in messages:
            ts = append_row(self.path, 'team "A"', "all", "STATUS", message)
            expected.append((ts, 'team "A"', "all", "STATUS", message))
        data = self.path.read_bytes()
        self.assertEqual(data.count(b"\n"), len(messages))
        self.assertNotIn(b"\r", data)
        self.assertTrue(all(line.count(b"\t") == 4 for line in data.splitlines()))
        self.assertEqual(read_rows(self.path), expected)

    def test_read_preexisting_writer_format(self):
        self.path.write_bytes(
            b'2026-01-01T00:00:00Z\ta\tb\tSTATUS\t"say ""hello""\\nnext"\r\n'
        )
        self.assertEqual(read_rows(self.path)[0][4], 'say "hello"\nnext')

    def test_append_preserves_existing_bytes_and_writer_format(self):
        previous = b"2026-01-01T00:00:00Z\ta\tb\tSTATUS\tfirst\r\n"
        self.path.write_bytes(previous)
        append_row(self.path, "a", "b", "STATUS", 'say "hi"\r\n\tC:\\notes',
                   timestamp="2026-01-01T00:00:01Z")
        expected = b'2026-01-01T00:00:01Z\ta\tb\tSTATUS\t"say ""hi""\\r\\n\\tC:\\\\notes"\n'
        self.assertEqual(self.path.read_bytes(), previous + expected)

    def test_plain_tsv_and_long_messages(self):
        self.path.write_bytes(b'ts\ta\tb\tSTATUS\t"plain"\n')
        message = 'start "' + "x" * 150_000 + '"'
        append_row(self.path, "a", "b", "STATUS", message)
        self.assertEqual([row[4] for row in read_rows(self.path)], ['"plain"', message])

    def test_tail(self):
        for i in range(10):
            append_row(self.path, "a", "b", "STATUS", f"m{i}", timestamp=f"2026-01-01T00:00:{i:02d}Z")
        self.assertEqual(len(tail(self.path, 3)), 3)
        self.assertEqual(tail(self.path, 3)[-1][4], "m9")

    def test_search_case_insensitive(self):
        append_row(self.path, "a", "b", "STATUS", "Hello World", timestamp="2026-01-01T00:00:00Z")
        self.assertEqual(len(search(self.path, "hello")), 1)
        self.assertEqual(len(search(self.path, "missing")), 0)

    def test_status(self):
        append_row(self.path, "a", "b", "STATUS", "x", timestamp="2026-01-01T00:00:00Z")
        s = status(self.path)
        self.assertEqual(s["lines"], 1)
        self.assertEqual(s["last_timestamp"], "2026-01-01T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
