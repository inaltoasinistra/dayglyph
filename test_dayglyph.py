import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
import unittest
from datetime import date, datetime, timedelta, timezone
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import MagicMock, patch

# Load the extensionless executable as a module so patches target its globals.
spec = spec_from_loader("dayglyph", SourceFileLoader("dayglyph", str(Path(__file__).with_name("dayglyph"))))
assert spec is not None and spec.loader is not None
dayglyph = module_from_spec(spec)
sys.modules[spec.name] = dayglyph
spec.loader.exec_module(dayglyph)

ALPHABET = dayglyph.ALPHABET
CYCLE_DAYS = dayglyph.CYCLE_DAYS
SHUFFLED_ALPHABET = dayglyph.SHUFFLED_ALPHABET
decode_date = dayglyph.decode_date
decode_timestamp = dayglyph.decode_timestamp
encode_date = dayglyph.encode_date
encode_timestamp = dayglyph.encode_timestamp
main = dayglyph.main
shift_years = dayglyph.shift_years
shuffle_alphabet = dayglyph.shuffle_alphabet


REFERENCE = date(2026, 11, 11)


class TestData(unittest.TestCase):
    executable = str(Path(__file__).with_name("dayglyph"))

    def test_wire_vectors(self) -> None:
        vectors = json.loads((Path(__file__).parent / "tests/data_vectors.json").read_text())
        for vector in vectors:
            with self.subTest(seed=vector["seed"]):
                payload = bytes.fromhex(vector["payload_hex"])
                token = vector["token"]
                self.assertEqual(dayglyph.encode_data(payload, vector["seed"]), token)
                command = [self.executable, "encode", "--seed", str(vector["seed"])]
                self.assertEqual(subprocess.check_output(command, input=payload).decode(), token + "\n")
                self.assertEqual(dayglyph.decode_data(token), payload)
                self.assertEqual(dayglyph.decode_data(token + "ignored"), payload)

    def test_all_seed_bytes(self) -> None:
        data = bytes(range(256)) + bytes(6 * len(ALPHABET))
        for seed in range(256):
            token = dayglyph.encode_data(data, seed)
            self.assertEqual(dayglyph.decode_data(token), data)

    def test_seed_shifts_payload(self) -> None:
        blocks = bytes(12)
        first = dayglyph.encode_data(blocks, 0)
        shifted = dayglyph.encode_data(blocks, 1)
        alias = dayglyph.encode_data(blocks, len(ALPHABET) + 1)
        self.assertNotEqual(first[9:16], shifted[9:16])
        self.assertEqual(first[16:], shifted[9:16])
        self.assertNotEqual(shifted[:9], alias[:9])
        self.assertEqual(shifted[9:], alias[9:])

    @patch("dayglyph.secrets.randbelow")
    def test_seed_distribution(self, random_below: MagicMock) -> None:
        seeds = set()
        for remainder in range(165):
            for coin in (0, 1):
                random_below.reset_mock()
                random_below.side_effect = [remainder, coin]
                seed = dayglyph.generate_data_seed()
                seeds.add(seed)
                self.assertEqual(seed % 165, remainder)
                bounds = [call.args[0] for call in random_below.call_args_list]
                self.assertEqual(bounds, [165, 2] if remainder <= 90 else [165])
        self.assertEqual(seeds, set(range(256)))

    def test_invalid_frames(self) -> None:
        frame = dayglyph.encode_data(b"\xff", 255)
        bad_padding = dayglyph.encode_data(b"\xff\x01", 255)[9:]
        for token in (
            "", frame[:8], frame[:-1], frame[:9] + "!!!!!!!", frame[:9] + bad_padding,
            "∠†" + frame[2:],
            "n⌗" + dayglyph.encode_integer(2 << 40, 7),
            "n⌗" + dayglyph.encode_integer(1 << 48, 7),
            frame[:9] + dayglyph.encode_integer(1 << 49, 7),
        ):
            with self.subTest(token=token), self.assertRaises(ValueError):
                dayglyph.decode_data(token)

    def test_cli_header(self) -> None:
        expected = b"protocol: 1\nseed: 42\nlength_bytes: 5\n"
        encode = [self.executable, "encode", "--seed", "42", "--header"]
        self.assertEqual(subprocess.check_output([*encode, "café"]), expected)
        self.assertEqual(subprocess.check_output(encode, input=b"\xff" * 5), expected)
        token = dayglyph.encode_data(b"hello", 42)
        decode = [self.executable, "decode", "--header"]
        self.assertEqual(subprocess.check_output([*decode, token]), expected)
        self.assertEqual(subprocess.check_output(decode, input=token[:9].encode()), expected)

    def test_cli_invalid_options(self) -> None:
        for args in (
            ["encode", "--seed", "-1"], ["encode", "--seed", "256"], ["encode", "--seed", "x"],
            ["decode", "--seed", "1"], ["decode", "--header", "η∠"],
            ["decode", "--header", "n⌗"], ["decode", "--header", "n⌗" + dayglyph.encode_integer(2 << 40, 7)],
        ):
            with self.subTest(args=args):
                result = subprocess.run([self.executable, *args], input=b"", capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")

    def test_cli(self) -> None:
        for length in (0, 1, 5, 6, 7, 255):
            data = bytes(range(length))
            token = subprocess.check_output([self.executable, "encode"], input=data).decode().rstrip("\n")
            self.assertEqual(len(token), 9 + 7 * ((length + 5) // 6))
            self.assertEqual(subprocess.check_output([self.executable, "decode"], input=(token + "\n").encode()), data)
            self.assertEqual(subprocess.check_output([self.executable, "--decode", token]), data)


class TestAlphabet(unittest.TestCase):
    def test_membership(self) -> None:
        expected = (
            "abcdefghjklmnopqrstuvwxyz+@_ΓΛΞΠΣΦΨΩαβγδεζηθλμξπφψω←↑→↓∞√∫≈≠∩∀∂∃∈∉∋∠∴∵"
            "⊕⊖⊗⊘⊙⊥⊤⊢⊣■□▲△▼▽◀▶●○★☆☂♠♣♥♪♫≡≢≤≥∮⌘⌥⌗⌂⏏↖↗↘↙♭♮♯◇◆◐◑◒◓"
            ".,:/%·•…‽¡¿«»¬⌐⁜§¶†‡¤¥€£æœ₯₮₲‼÷₵þ±¼½¾²³°¹ĳū‰^"
        )
        self.assertCountEqual(ALPHABET, expected)
        self.assertEqual(len(set(ALPHABET)), 165)
        self.assertNotIn("i", ALPHABET)
        self.assertNotIn("=", ALPHABET)
        self.assertEqual(CYCLE_DAYS, 27225)
        for character in ALPHABET:
            with self.subTest(character=character):
                self.assertTrue(character.isprintable())
                self.assertNotIn(unicodedata.category(character)[0], "CMZ")
                self.assertNotIn(unicodedata.east_asian_width(character), "WF")

    def test_shuffle(self) -> None:
        self.assertCountEqual(SHUFFLED_ALPHABET, ALPHABET)
        hashes = [
            hashlib.sha256(f"dayglyph-coprime:{character}".encode("utf-8")).digest() for character in SHUFFLED_ALPHABET
        ]
        self.assertEqual(hashes, sorted(hashes))
        self.assertEqual(shuffle_alphabet(ALPHABET[::-1]), SHUFFLED_ALPHABET)
        self.assertNotEqual(ALPHABET, SHUFFLED_ALPHABET)

    def test_names(self) -> None:
        source = Path(__file__).with_name("dayglyph").read_text()
        annotations = dict(re.findall(r'^    "(.)"  # (.+)$', source, re.MULTILINE))
        special = set(ALPHABET) - set("abcdefghjklmnopqrstuvwxyz")
        self.assertEqual(set(annotations), special)
        for character in special:
            with self.subTest(character=character):
                self.assertEqual(annotations[character], unicodedata.name(character))

    def test_shell_arguments(self) -> None:
        tokens = [character * 2 for character in ALPHABET]
        result = subprocess.run(
            ["bash", "--noprofile", "--norc", "-c", "printf '%s\\n' " + " ".join(tokens)],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout.splitlines(), tokens)


class TestDayglyphId(unittest.TestCase):
    def test_example_sequence(self) -> None:
        previous = None
        for instant, expected in [
            ("2026-11-24T08:38:36", "η∠"),
            ("2026-11-24T08:39:37", "Φ⊤g⌗"),
            ("2026-11-24T08:40:10", "vζ_⏏"),
            ("2026-11-24T08:40:39", "∩♥▼¿j"),
            ("2026-11-25T08:40:39", "♥⌗"),
        ]:
            previous = dayglyph.next_id(previous, datetime.fromisoformat(instant).replace(tzinfo=timezone.utc))
            self.assertEqual(previous, expected)

    def test_stalled_clock(self) -> None:
        now = datetime(2026, 11, 24, 8, 40, 39, 123456, timezone.utc)
        previous = "∩♥▼¿j"
        for precision in ("millisecond", "microsecond"):
            previous = dayglyph.next_id(previous, now)
            self.assertEqual(previous, encode_timestamp(now, precision))
        for reference in (now, now - timedelta(hours=1)):
            expected = encode_timestamp(now + timedelta(microseconds=1), "microsecond")
            self.assertEqual(dayglyph.next_id(previous, reference), expected)

    def test_midnight_rollback(self) -> None:
        now = datetime(2026, 11, 24, 23, 59, 59, 999999, timezone.utc)
        self.assertEqual(dayglyph.next_id(encode_timestamp(now, "microsecond"), now), "♥⌗")

    def test_command(self) -> None:
        command = [str(Path(__file__).resolve().with_name("dayglyph")), "id"]
        first = subprocess.check_output(command, text=True).strip()
        self.assertEqual(len(first), 2)
        second = subprocess.check_output([*command, first], text=True).strip()
        self.assertNotEqual(first, second)
        self.assertIn("dayglyph id [", subprocess.check_output([*command, "--help"], text=True))
        for invalid in (["abc"], ["ii"], [first, second]):
            result = subprocess.run([*command, *invalid], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn("error:", result.stderr)


class TestDates(unittest.TestCase):
    def test_encode(self) -> None:
        for value, expected in [
            ("0001-01-01", "↖↖"),
            ("0001-01-02", ".."),
            ("0009-06-28", "¥€"),
            ("0009-03-08", "↖ω"),
            ("2026-11-11", "≠♭"),
            ("0067-07-31", "‼÷"),
            ("0075-07-16", "↖«"),
            ("0075-07-17", "↖↖"),
        ]:
            with self.subTest(value=value):
                self.assertEqual(encode_date(date.fromisoformat(value)), expected)

    def test_cycles(self) -> None:
        for cycles in [-3, -1, 0, 1, 3]:
            with self.subTest(cycles=cycles):
                value = REFERENCE + timedelta(days=CYCLE_DAYS * cycles)
                self.assertEqual(encode_date(value), "≠♭")
                self.assertEqual(decode_date("≠♭", value), value)

    def test_decode(self) -> None:
        self.assertEqual(decode_date("↖ω", date.min), date(9, 3, 8))
        for token, expected in [
            ("↖↖", "2013-07-27"),
            ("↖ω", "2021-10-01"),
            ("t,", "2019-10-03"),
            ("a∂", "2045-10-27"),
        ]:
            with self.subTest(token=token):
                self.assertEqual(decode_date(token, REFERENCE), date.fromisoformat(expected))

    def test_all_day_codes(self) -> None:
        # Check every modular residue against an independent day-by-day calendar.
        epoch = date(1, 1, 1)
        for day in range(CYCLE_DAYS):
            value = epoch + timedelta(days=day)
            token = encode_date(value)
            self.assertEqual(len(token), 2)
            high, right = divmod(day, len(ALPHABET))
            self.assertEqual(token, SHUFFLED_ALPHABET[(right - high) % len(ALPHABET)] + SHUFFLED_ALPHABET[right])
            self.assertEqual(decode_date(token, value), value)

    def test_midpoint(self) -> None:
        lower = date(1, 1, 1)
        upper = lower + timedelta(days=CYCLE_DAYS)
        for days, expected in [(13612, lower), (13613, upper)]:
            with self.subTest(days=days):
                self.assertEqual(decode_date("↖↖", lower + timedelta(days=days)), expected)

    def test_reference_window(self) -> None:
        for value, expected in [
            (date(1989, 8, 4), date(2064, 2, 17)),
            (date(1989, 8, 5), date(1989, 8, 5)),
            (date(2064, 2, 17), date(2064, 2, 17)),
            (date(2064, 2, 18), date(1989, 8, 5)),
        ]:
            with self.subTest(value=value):
                self.assertEqual(decode_date(encode_date(value), REFERENCE), expected)

    @patch("dayglyph.CYCLE_DAYS", 10)
    def test_tie(self) -> None:
        self.assertEqual(decode_date("↖↖", date(1, 1, 6)), date(1, 1, 11))

    def test_date_limits(self) -> None:
        for value in [date.min, date.max]:
            with self.subTest(value=value):
                self.assertEqual(decode_date(encode_date(value), value), value)

    def test_invalid(self) -> None:
        for token in [
            "", "e", "eee", "ee090909", "ee09:09:09", "ee\n", "0e", "e ", "∝e", "ee·090909",
            "「e", "」e", "【e", "】e", "※e", "≪e", "e≫",
            "∇e", "∧e", "∨e", "♦e", "Δe", "Θe", "♟e",
        ]:
            with self.subTest(token=token), self.assertRaises(ValueError):
                decode_date(token, REFERENCE)

    def test_leap_day(self) -> None:
        leap = date(2024, 2, 29)
        for years, expected in [(1, "2025-02-28"), (-1, "2023-02-28"), (100, "2124-02-29")]:
            with self.subTest(years=years):
                self.assertEqual(shift_years(leap, years), date.fromisoformat(expected))


class TestTimestamps(unittest.TestCase):
    def test_digit_steps(self) -> None:
        # Across an aligned block, every position must visit every glyph at its own pace.
        epoch = datetime.min.replace(tzinfo=timezone.utc)
        coprime = [step for step in range(1, len(ALPHABET)) if math.gcd(step, len(ALPHABET)) == 1]
        self.assertEqual(dayglyph.DIGIT_STEPS, tuple(coprime[:6]))
        steps = (13, 8, 7, 4, 2, 1, 1)
        for right in range(len(ALPHABET)):
            token = encode_timestamp(epoch + timedelta(microseconds=right), "microsecond")
            self.assertEqual(token, "".join(SHUFFLED_ALPHABET[step * right % len(ALPHABET)] for step in steps))

    def test_precision(self) -> None:
        value = datetime(2026, 11, 11, 9, 40, 23, 123456, tzinfo=timezone.utc)
        for precision, token, expected in [
            ("minute", "⊙%t♭", "2026-11-11T09:40Z"),
            ("second", "◀bvy∈", "2026-11-11T09:40:23Z"),
            ("millisecond", "w⊥u★⊕β", "2026-11-11T09:40:23.123Z"),
            ("microsecond", "◑€⊕☂λ◒t", "2026-11-11T09:40:23.123456Z"),
        ]:
            with self.subTest(precision=precision):
                self.assertEqual(encode_timestamp(value, precision), token)
                local = value.astimezone().isoformat(timespec=dayglyph.TIME_PRECISIONS[precision][2])
                self.assertEqual(dayglyph.decode_token(token, value.date().isoformat()), f"{expected}\n{local}")

    def test_offset_and_midnight(self) -> None:
        value = datetime(2026, 11, 12, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(dayglyph.parse_encoding_timestamp("2026-11-11T19:00:00-05:00"), value)
        self.assertEqual(
            encode_timestamp(datetime.fromisoformat("2026-11-11T19:00:00-05:00"), "second"),
            encode_timestamp(value, "second"),
        )
        self.assertEqual(decode_timestamp(encode_timestamp(value, "second"), value), value)

    def test_nearest(self) -> None:
        value = datetime.min.replace(tzinfo=timezone.utc)
        token = encode_timestamp(value, "minute")
        cycle = timedelta(microseconds=len(ALPHABET) ** 4 * 60_000_000)
        midpoint = value + cycle / 2
        self.assertEqual(decode_timestamp(token, midpoint - timedelta(microseconds=1)), value)
        self.assertEqual(decode_timestamp(token, midpoint), value + cycle)
        self.assertEqual(decode_timestamp(token, midpoint + timedelta(microseconds=1)), value + cycle)

    def test_wraparound(self) -> None:
        value = datetime(2026, 11, 11, 9, 40, 23, 123456, tzinfo=timezone.utc)
        for precision, (length, unit, _) in dayglyph.TIME_PRECISIONS.items():
            with self.subTest(precision=precision):
                cycle = timedelta(microseconds=len(ALPHABET) ** length * unit)
                token = encode_timestamp(value, precision)
                self.assertEqual(encode_timestamp(value + cycle, precision), token)
                self.assertEqual(decode_timestamp(token, value + cycle),
                                 value + cycle - timedelta(microseconds=dayglyph.timestamp_microseconds(value) % unit))

    def test_limits(self) -> None:
        for value in [
            datetime.min.replace(tzinfo=timezone.utc),
            datetime.max.replace(tzinfo=timezone.utc),
        ]:
            for precision, (_, unit, _) in dayglyph.TIME_PRECISIONS.items():
                with self.subTest(value=value, precision=precision):
                    expected = value - timedelta(microseconds=dayglyph.timestamp_microseconds(value) % unit)
                    self.assertEqual(decode_timestamp(encode_timestamp(value, precision), value), expected)

    def test_invalid(self) -> None:
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            encode_timestamp(datetime(2026, 11, 11, 9, 40), "minute")
        for token in ["e", "eee", "eeeeeeee", "0000"]:
            with self.subTest(token=token), self.assertRaises(ValueError):
                dayglyph.decode_token(token, None)


class TestCli(unittest.TestCase):
    def test_format_hash(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        result = subprocess.run([str(executable), "hash"], capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "n⌗\n")
        self.assertEqual(result.stderr, "")

    @patch("sys.argv", ["dayglyph", "hash"])
    @patch("sys.stderr", new_callable=io.StringIO)
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.encode_date")
    def test_format_hash_mismatch(self, encode: MagicMock, output: io.StringIO, error: io.StringIO) -> None:
        encode.return_value = "xx"
        with self.assertRaises(SystemExit) as exit_status:
            main()
        self.assertEqual(exit_status.exception.code, 1)
        encode.assert_called_once_with(date(1010, 1, 1))
        self.assertEqual(output.getvalue(), "xx\n")
        self.assertIn("n⌗", error.getvalue())
        self.assertIn("xx", error.getvalue())

    def test_executable(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        result = subprocess.run([str(executable), "2026-11-11"], capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "≠♭\n")

    def test_timestamp(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        for precision, expected, utc, local in [
            ("minute", "⊙%t♭", "2026-11-11T09:40Z", "2026-11-11T04:40-05:00"),
            ("second", "◀bvy∈", "2026-11-11T09:40:23Z", "2026-11-11T04:40:23-05:00"),
            ("millisecond", "w⊥u★⊕β", "2026-11-11T09:40:23.123Z", "2026-11-11T04:40:23.123-05:00"),
            ("microsecond", "◑€⊕☂λ◒t", "2026-11-11T09:40:23.123456Z", "2026-11-11T04:40:23.123456-05:00"),
        ]:
            with self.subTest(precision=precision):
                encoded = subprocess.run(
                    [str(executable), "--precision", precision, "2026-11-11T09:40:23.123456Z"],
                    capture_output=True, text=True, check=True,
                )
                self.assertEqual(encoded.stdout.strip(), expected)
                result = subprocess.run(
                    [str(executable), "--decode", expected, "--reference-date", "2026-11-11"],
                    capture_output=True, text=True, check=True,
                    env={**os.environ, "TZ": "EST5EDT,M3.2.0,M11.1.0"},
                )
                self.assertEqual(result.stdout, f"{utc}\n{local}\n")

    def test_decode_timezone(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        for token, zone, expected in [
            ("w⊥u★⊕β", "utc", "2026-11-11T09:40:23.123Z"),
            ("w⊥u★⊕β", "local", "2026-11-11T04:40:23.123-05:00"),
            ("≠♭", "local", "2026-11-11"),
            ("≠♭", "utc", "2026-11-11"),
        ]:
            with self.subTest(token=token, zone=zone):
                output = subprocess.check_output(
                    [executable, "--decode", token, "--timezone", zone, "--reference-date", "2026-11-11"],
                    text=True, env={**os.environ, "TZ": "EST5"},
                )
                self.assertEqual(output, expected + "\n")

    def test_precision_aliases(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        for alias, full_name, expected in [
            ("milli", "millisecond", "w⊥u★⊕β"),
            ("micro", "microsecond", "◑€⊕☂λ◒t"),
        ]:
            with self.subTest(alias=alias):
                value = "2026-11-11T09:40:23.123456Z"
                result = subprocess.run(
                    [str(executable), "--precision", alias, value],
                    capture_output=True, text=True, check=True,
                )
                self.assertEqual(result.stdout.strip(), expected)
                self.assertEqual(dayglyph.encode_value(value, alias), dayglyph.encode_value(value, full_name))

    def test_timestamp_input(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        for arguments, expected in [
            (["2026-11-11T23:40:23Z"], encode_date(date(2026, 11, 11))),
            (["2026-11-11T19:40:23-05:00"], encode_date(date(2026, 11, 12))),
            (["2026-11-11T23:40:23"], encode_date(date(2026, 11, 12))),
            (["--precision", "minute", "2026-11-11T23:40:23"], dayglyph.encode_value(
                "2026-11-12T04:40:23Z", "minute")),
        ]:
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [str(executable), *arguments],
                    capture_output=True, text=True, check=True,
                    env={**os.environ, "TZ": "EST5EDT,M3.2.0,M11.1.0"},
                )
                self.assertEqual(result.stdout, f"{expected}\n")

    def test_input_help(self) -> None:
        executable = Path(__file__).with_name("dayglyph").resolve()
        result = subprocess.run([str(executable), "--help"], capture_output=True, text=True, check=True)
        self.assertIn("YYYY-MM-DDTHH:MM[:SS[.ffffff]]Z", result.stdout)
        self.assertIn("YYYY-MM-DDTHH:MM[:SS[.ffffff]]±HH:MM", result.stdout)
        self.assertIn("local: YYYY-MM-DDTHH:MM[:SS[.ffffff]] (no offset)", result.stdout)
        self.assertIn("no input: current time", result.stdout)
        self.assertIn("encode [--seed N] [--header] [TEXT]", result.stdout)
        self.assertIn("decode [--header] [TOKEN]", result.stdout)
        self.assertIn("timestamps are converted to UTC before encoding", result.stdout)

    @patch("sys.argv", ["dayglyph", "--precision", "second"])
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.datetime", wraps=datetime)
    def test_timestamp_now(self, clock: MagicMock, output: io.StringIO) -> None:
        clock.now.return_value = datetime(2026, 11, 11, 9, 40, 23, tzinfo=timezone.utc)
        main()
        self.assertEqual(output.getvalue(), "◀bvy∈\n")
        clock.now.assert_called_once_with(timezone.utc)

    @patch("sys.argv", new_callable=list)
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.datetime", wraps=datetime)
    def test_encode(self, clock: MagicMock, output: io.StringIO, argv: list[str]) -> None:
        clock.now.return_value = datetime(2026, 11, 11, 23, 59, 59, tzinfo=timezone.utc)
        for arguments, expected in [
            ([], "≠♭"),
            (["0001-01-01"], "↖↖"),
        ]:
            with self.subTest(arguments=arguments):
                output.seek(0)
                output.truncate()
                argv[:] = ["dayglyph", *arguments]
                main()
                self.assertEqual(output.getvalue(), expected + "\n")
        clock.now.assert_called_once_with(timezone.utc)

    @patch("sys.argv", new_callable=list)
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.datetime", wraps=datetime)
    def test_decode(self, clock: MagicMock, output: io.StringIO, argv: list[str]) -> None:
        clock.now.return_value = datetime(2026, 11, 11, 23, 59, 59, tzinfo=timezone.utc)
        for token, expected in [("↖↖", "2013-07-27"), ("t,", "2019-10-03"), ("a∂", "2045-10-27")]:
            with self.subTest(token=token):
                output.seek(0)
                output.truncate()
                argv[:] = ["dayglyph", "--decode", token]
                main()
                self.assertEqual(output.getvalue(), expected + "\n")
        clock.now.assert_called_with(timezone.utc)

    @patch("sys.argv", ["dayglyph", "--decode", "↖↖", "--reference-date", "0001-01-01"])
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.datetime", wraps=datetime)
    def test_decode_reference_date(self, clock: MagicMock, output: io.StringIO) -> None:
        main()
        self.assertEqual(output.getvalue(), "0001-01-01\n")
        clock.now.assert_not_called()

    @patch("sys.argv", ["dayglyph", "--alphabet"])
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_alphabet(self, output: io.StringIO) -> None:
        main()
        self.assertEqual(output.getvalue(), f"Indexed: {SHUFFLED_ALPHABET}\nSource: {ALPHABET}\nLength: 165\n")

    @patch("sys.argv", ["dayglyph", "--test"])
    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("dayglyph.datetime", wraps=datetime)
    def test_examples(self, clock: MagicMock, output: io.StringIO) -> None:
        clock.now.return_value = datetime(2026, 11, 11, 9, 40, 23, tzinfo=timezone.utc)
        main()
        text = output.getvalue()
        self.assertIn("Epoch (day 0): 0001-01-01; offset from today: -739930 days", text)
        self.assertIn("Today      2026-11-11  ≠♭\n", text)
        self.assertIn("+1 year    2027-11-11  +◀\n", text)
        self.assertIn("-1 year    2025-11-11  †☂\n", text)
        self.assertIn("+10 years  2036-11-11  ¬Ψ\n", text)
        self.assertIn("+100 years 2126-11-11  ū‽ -> nearest: 2052-04-27\n", text)
        self.assertIn("Cycle: 27225 days (~74.5 years)", text)
        self.assertIn("Past wraparound:   1989-08-04  ≠Ξ -> 2064-02-17\n", text)
        self.assertIn("Future wraparound: 2064-02-18  ¬⊗ -> 1989-08-05\n", text)
        self.assertNotIn("Special-character tokens:", text)
        clock.now.assert_called_once_with(timezone.utc)

    @patch("sys.stderr", new_callable=io.StringIO)
    @patch("sys.argv", new_callable=list)
    def test_invalid_arguments(self, argv: list[str], output: io.StringIO) -> None:
        for arguments in [
            ["--test", "2026-01-01"], ["--test", "--decode", "↖↖"], ["--alphabet", "--test"],
            ["--time-separators"], ["--base", "64"], ["--decode", "ee090909"], ["not-a-date"],
            ["--reference-date", "2026-11-11"],
            ["--timezone", "utc"], ["--decode", "≠♭", "--timezone", "both"],
            ["2026-11-11", "--reference-date", "2026-11-11"], ["--test", "--reference-date", "2026-11-11"],
            ["--alphabet", "--reference-date", "2026-11-11"],
            ["--decode", "ee", "--reference-date", "not-a-date"],
            ["--precision", "minute", "2026-11-11"],
            ["--precision", "minute", "hash"],
            ["--decode", "eee"],
            ["--decode", "eeee", "--reference-date", "2026-11-11T09:40"],
            ["--decode", "≠♭", "--reference-date", "2026-11-11T09:40Z"],
            ["--decode", "eeee", "--precision", "minute"],
            ["--test", "--precision", "second"],
        ]:
            with self.subTest(arguments=arguments):
                argv[:] = ["dayglyph", *arguments]
                with self.assertRaises(SystemExit) as error:
                    main()
                self.assertEqual(error.exception.code, 2)
        self.assertNotIn("Traceback", output.getvalue())


if __name__ == "__main__":
    unittest.main()
