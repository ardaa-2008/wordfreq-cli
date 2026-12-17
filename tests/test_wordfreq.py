"""Tests for the counter, the sqlite store and the command line."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from wordfreq.cli import build_parser, format_table, main
from wordfreq.counter import count_files, count_text, iter_words, rank, summarize
from wordfreq.store import RunStore


class TokeniseTest(unittest.TestCase):
    def test_lowercases_tokens(self):
        self.assertEqual(list(iter_words("SSH Host")), ["ssh", "host"])

    def test_keeps_inner_apostrophe(self):
        self.assertEqual(list(iter_words("don't stop")), ["don't", "stop"])

    def test_drops_punctuation(self):
        self.assertEqual(list(iter_words("port: 22, host;")), ["port", "22", "host"])


class CountTextTest(unittest.TestCase):
    def test_counts_repeats(self):
        counts = count_text("port port host")
        self.assertEqual(counts["port"], 2)
        self.assertEqual(counts["host"], 1)

    def test_empty_text(self):
        self.assertEqual(count_text("").most_common(), [])


class CountFilesTest(unittest.TestCase):
    def test_reads_several_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp, "a.txt")
            second = Path(tmp, "b.txt")
            first.write_text("ssh host", encoding="utf-8")
            second.write_text("ssh port", encoding="utf-8")
            counts = count_files([first, second])
        self.assertEqual(counts["ssh"], 2)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            count_files([Path("no-such-file.txt")])


class RankTest(unittest.TestCase):
    def test_ties_break_alphabetically(self):
        rows = rank(count_text("beta alpha beta alpha gamma"), 2)
        self.assertEqual(rows, [("alpha", 2), ("beta", 2)])

    def test_top_zero_is_empty(self):
        self.assertEqual(rank(count_text("ssh host"), 0), [])

    def test_negative_top_rejected(self):
        with self.assertRaises(ValueError):
            rank(count_text("ssh"), -1)

    def test_summarize_empty(self):
        self.assertEqual(
            summarize(count_text("")),
            {"unique": 0, "total": 0, "average": 0.0},
        )

    def test_summarize_average(self):
        stats = summarize(count_text("ssh ssh host port"))
        self.assertEqual(stats["unique"], 3)
        self.assertEqual(stats["total"], 4)
        self.assertEqual(stats["average"], 1.33)


class RunStoreTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with RunStore(Path(tmp, "runs.sqlite3")) as store:
                run_id = store.save_run("notes", [("ssh", 3), ("host", 1)])
                self.assertEqual(store.load_run(run_id), [("ssh", 3), ("host", 1)])
                self.assertEqual(store.latest_run_id(), run_id)
                self.assertEqual(store.list_runs()[0]["words"], 2)

    def test_empty_label_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with RunStore(Path(tmp, "runs.sqlite3")) as store:
                with self.assertRaises(ValueError):
                    store.save_run("", [])

    def test_drop_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            with RunStore(Path(tmp, "runs.sqlite3")) as store:
                run_id = store.save_run("notes", [("ssh", 1)])
                self.assertEqual(store.drop_run(run_id), 1)
                self.assertEqual(store.load_run(run_id), [])


class FormatTableTest(unittest.TestCase):
    def test_aligns_counts(self):
        self.assertEqual(format_table([("ssh", 12), ("port", 3)]), "12  ssh\n 3  port")

    def test_empty(self):
        self.assertEqual(format_table([]), "")


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "notes.txt")
            path.write_text("ssh ssh host", encoding="utf-8")
            code, out, _ = self.run_cli([str(path), "--top", "2", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["words"][0], {"word": "ssh", "count": 2})
        self.assertEqual(payload["total"], 3)

    def test_missing_path_exits_two(self):
        code, out, err = self.run_cli(["definitely-missing.txt"])
        self.assertEqual(code, 2)
        self.assertIn("not a readable file", err)

    def test_db_flag_saves_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "notes.txt")
            db = Path(tmp, "runs.sqlite3")
            path.write_text("ssh host ssh", encoding="utf-8")
            code, _, err = self.run_cli([str(path), "--db", str(db), "--label", "notes"])
            self.assertEqual(code, 0)
            with RunStore(db) as store:
                rows = store.load_run(store.latest_run_id())
        self.assertEqual(rows, [("ssh", 2), ("host", 1)])
        self.assertIn("saved run", err)

    def test_top_zero_prints_no_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "notes.txt")
            path.write_text("ssh host", encoding="utf-8")
            code, out, _ = self.run_cli([str(path), "--top", "0"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_parser_defaults(self):
        args = build_parser().parse_args(["notes.txt"])
        self.assertEqual(args.top, 20)
        self.assertFalse(args.json)
