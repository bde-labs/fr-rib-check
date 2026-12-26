import contextlib
import importlib
import hashlib
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

from fr_rib_check import cli

CLEAN = b"20041010050500013M02606"
PASS = "fr-rib-check " + CLEAN.decode() + "\n"
ZEROS = "fr-rib-check " + "0" * 23 + "\n"


class CommandTests(unittest.TestCase):
    def run_cli(self, args, data=b"", reader=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = cli.main(args, reader or (lambda path: data))
        return status, out.getvalue(), err.getvalue()

    def check_data(self, data, output, status=1):
        self.assertEqual(self.run_cli(["input"], data), (status, output, ""))

    def check_usage(self, args):
        self.assertEqual(self.run_cli(args, reader=lambda path: self.fail("read")),
                         (2, "", cli.USAGE))

    def test_no_args(self): self.check_usage([])
    def test_extra_arg(self): self.check_usage(["a", "b"])
    def test_unknown_option(self): self.check_usage(["--verbose"])
    def test_option_like_path(self): self.check_usage(["--clean.txt"])
    def test_newline_argument(self): self.check_usage(["a\nb"])
    def test_help_short(self): self.assertEqual(self.run_cli(["-h"]), (0, cli.HELP, ""))
    def test_help_long(self): self.assertEqual(self.run_cli(["--help"]), (0, cli.HELP, ""))
    def test_help_columns(self):
        with mock.patch.object(os, "environ", {"COLUMNS": "40"}):
            a = self.run_cli(["-h"])
        with mock.patch.object(os, "environ", {"COLUMNS": "80"}):
            b = self.run_cli(["-h"])
        self.assertEqual(a, b)
        self.assertEqual(len(a[1].encode()), 243)
        self.assertEqual(hashlib.md5(a[1].encode()).hexdigest(), "78ea1124eec9cb857733ae52d8b92504")
    def test_help_does_not_read(self):
        self.assertEqual(self.run_cli(["-h"], reader=lambda path: self.fail("read")), (0, cli.HELP, ""))
    def test_help_with_path(self): self.check_usage(["-h", "a"])
    def test_stdin_dash(self):
        p = subprocess.run([sys.executable, "-B", "-m", "fr_rib_check", "-"], input=CLEAN + b"\n", capture_output=True)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, PASS.encode(), b""))
    def test_missing_unreadable(self):
        self.assertEqual(self.run_cli(["missing"], reader=cli.read_path), (1, "error unreadable\n", ""))
    def test_directory_unreadable(self):
        self.assertEqual(self.run_cli(["."], reader=cli.read_path), (1, "error unreadable\n", ""))
    def test_column_remainders(self):
        for letter, remainder in zip("BCEFGH", (14, 7, 90, 83, 76, 69)):
            data = CLEAN.replace(b"M", letter.encode())
            self.assertEqual(int("".join(cli.COLUMNS.get(c, c) for c in data.decode())) % 97, remainder)
            self.check_data(data, "error bad-check\n")
    def test_same_column_D_and_U_pass(self):
        for letter in b"DU":
            data = CLEAN.replace(b"M", bytes([letter]))
            self.check_data(data, "fr-rib-check " + data.decode() + "\n", 0)
    def test_Z_matches_I(self):
        for letter in b"ZI":
            data = CLEAN.replace(b"M", bytes([letter]))
            self.assertEqual(int("".join(cli.COLUMNS.get(c, c) for c in data.decode())) % 97, 62)
            self.check_data(data, "error bad-check\n")
    def test_stderr_empty_on_reject(self):
        for data in (b"!", b"", b"...", b"0" * 65, b"A0041010050500013M0260A", CLEAN[:-1] + b"7"):
            self.assertEqual(self.run_cli(["input"], data)[2], "")
    def test_module_fr_rib_check(self): self.check_module("fr_rib_check")
    def test_module_cli(self): self.check_module("fr_rib_check.cli")
    def check_module(self, module):
        p = subprocess.run([sys.executable, "-B", "-m", module, "samples/clean.txt"], capture_output=True)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, PASS.encode(), b""))
    def test_samples_traditional_and_bad(self):
        for path, status, output in (("samples/traditional.txt", 0, PASS), ("samples/bad-check.txt", 1, "error bad-check\n")):
            self.assertEqual(self.run_cli([path], reader=cli.read_path), (status, output, ""))
    def test_main_guard(self):
        with mock.patch.object(cli, "main", side_effect=AssertionError("called")):
            importlib.import_module("fr_rib_check.__main__")
        with mock.patch.object(sys, "argv", ["cli", "-h"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                importlib.reload(cli)
            self.assertEqual(out.getvalue(), "")
        self.check_module("fr_rib_check.cli")
    def test_shape_before_over_width(self):
        for data in (b"200411 01005 0500013M026 06 ", b" 200411 01005 0500013M026 06", b"200411 01005 0500013 M026 06"):
            self.check_data(data, "error bad-shape\n")


CASES = {
    "too_large_65_zeros": (b"0" * 65, "too-large"),
    "too_large_before_bad_char": (b"!" + b"0" * 64, "too-large"),
    "sixty_four_zeros": (b"0" * 64, "bad-length"),
    "trailing_lf": (CLEAN + b"\n", PASS),
    "second_lf": (CLEAN + b"\n\n", "bad-char"),
    "crlf": (CLEAN + b"\r\n", "bad-char"),
    "empty": (b"", "bad-length"), "lone_lf": (b"\n", "bad-length"),
    "lowercase": (CLEAN.replace(b"M", b"m"), "bad-char"),
    "non_ascii": (CLEAN[:-1] + b"\xc3", "bad-char"),
    "slash": (b"/", "bad-char"), "nul": (b"\0", "bad-char"),
    "bang_before_length": (b"!", "bad-char"),
    "electronic_pass": (CLEAN, PASS),
    "spaced_pass": (b"20041 01005 0500013M026 06", PASS),
    "traditional_pass": (b"20041 1005 0500013M026 06", PASS),
    "dots_pass": (b"20041.01005.0500013M026.06", PASS),
    "dashes_pass": (b"20041-01005-0500013M026-06", PASS),
    "mixed_separators_pass": (b"20041 01005.0500013M026-06", PASS),
    "repeated_spaces_pass": (b"20041  01005   0500013M026  06", PASS),
    "mixed_separator_run_pass": (b"20041 . 01005 . 0500013M026 . 06", PASS),
    "short_key_pads": (b"20041 01005 0500013M026 6", PASS),
    "zeros_separated_pass": (b"0 0 0 0", ZEROS), "zeros_compact_pass": (b"0" * 23, ZEROS),
    "bad_key_07": (CLEAN[:-1] + b"7", "bad-check"),
    "letter_A_remainder_21": (CLEAN.replace(b"M", b"A"), "bad-check"),
    "J_matches_A": (CLEAN.replace(b"M", b"J"), "bad-check"),
    "S_matches_B": (CLEAN.replace(b"M", b"S"), "bad-check"),
    "key_97_remainder_91": (CLEAN[:-2] + b"97", "bad-check"),
    "iban_bad_length": (b"FR1420041010050500013M02606", "bad-length"),
    "account_only_bad_length": (b"0500013M026", "bad-length"),
    "compact_22": (CLEAN[:-1], "bad-length"), "compact_24": (CLEAN + b"0", "bad-length"),
    "three_fields": (b"20041 01005 0500013M026", "bad-shape"),
    "five_fields": (b"20041 01005 0500013 M026 06", "bad-shape"),
    "leading_separator": (b" 20041 01005 0500013M026 06", "bad-shape"),
    "trailing_separator": (b"20041 01005 0500013M026 06 ", "bad-shape"),
    "only_separators": (b"...", "bad-shape"),
    "bank_over_width_before_letter": (b"2004A1 01005 0500013M026 06", "bad-length"),
    "branch_over_width": (b"20041 010055 0500013M026 06", "bad-length"),
    "account_over_width": (b"20041 01005 0500013M0266 06", "bad-length"),
    "key_over_width": (b"20041 01005 0500013M026 066", "bad-length"),
    "letter_bank": (b"2004A010050500013M02606", "bad-bank"),
    "letter_branch": (b"20041A10050500013M02606", "bad-branch"),
    "letter_key": (b"20041010050500013M0260A", "bad-key"),
    "bank_wins_over_key": (b"A0041010050500013M0260A", "bad-bank"),
}


def make_test(data, expected):
    def test(self):
        if expected in (PASS, ZEROS):
            self.check_data(data, expected, 0)
        else:
            self.check_data(data, "error " + expected + "\n")
            if data == b"0" * 64:
                self.check_data(b"\0" * 64, "error bad-char\n")
            remainders = {"letter_A_remainder_21": 21, "J_matches_A": 21, "S_matches_B": 14, "key_97_remainder_91": 91}
            for name, remainder in remainders.items():
                if CASES[name][0] == data:
                    digits = "".join(cli.COLUMNS.get(c, c) for c in data.decode())
                    self.assertEqual(int(digits) % 97, remainder)
    return test


for name, (data, expected) in CASES.items():
    setattr(CommandTests, "test_" + name, make_test(data, expected))
