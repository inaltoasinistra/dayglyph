# Dayglyph

<img src="docs/favicon.svg" alt="Dayglyph logo" width="64" height="64">

Dayglyph was designed for terminal prompts and logs, where output is usually read in real time and the date
is almost never useful. Instead of spending ten characters on `YYYY-MM-DD`, it represents the date with just
two Unicode characters. If you later need to know whether a command ran two days or two weeks ago, you can
decode those characters; otherwise, they take up only two characters on screen.

Dayglyph also encodes UTC timestamps at finer precision in 4–7 characters. Decoding selects the matching date
or timestamp nearest to now in UTC, or to a reference date you provide.

[Try Dayglyph in your browser](https://inaltoasinistra.github.io/dayglyph/) to convert dates, timestamps, or text.

## Usage

Requires Python 3.10+; no dependencies.

```sh
./dayglyph                      # Today in UTC
./dayglyph 2026-11-11            # ∞∴
./dayglyph --decode '∞∴'         # Nearest matching date
./dayglyph --decode '∞∴' --reference-date 2026-11-11  # Use a reference date instead of today
./dayglyph --precision minute 2026-11-11T09:40:23Z    # þ‼s∴
./dayglyph --precision second 2026-11-11T09:40:23Z    # :§/△Ψ
./dayglyph --precision millisecond 2026-11-11T09:40:23.123Z  # ○φ⌂αgl
./dayglyph --precision microsecond 2026-11-11T09:40:23.123456Z  # ●≈▲∫+œα
./dayglyph --decode '●≈▲∫+œα' --reference-date 2026-11-11
./dayglyph encode 'hello'        # Example: ∠†∃♭d₯vΞ◇¤≤μ¡§◇s (output varies with the random seed)
./dayglyph decode '∠†∃♭d₯vΞ◇¤≤μ¡§◇s'  # hello
./dayglyph hash                  # ∠† (format fingerprint)
./dayglyph --alphabet            # Indexed and source alphabet orders, and length
./dayglyph --test                # Date examples and decoding boundaries around today
```

To install the command on your PATH:

```sh
mkdir -p ~/.local/bin
install -m 755 dayglyph ~/.local/bin/dayglyph
```

## Monotonic IDs

```sh
id=$(./dayglyph id)        # Start with today's two-glyph UTC date
id=$(./dayglyph id "$id")  # Pass the last ID on each subsequent call
```

`dayglyph id` chooses the shortest precision that represents a UTC time strictly later than the last ID:
date (midnight), minute, second, millisecond, then microsecond. A new minute can use four glyphs again;
a new day can use two. If the clock stalls or moves backward, the command uses the previous ID's time plus
one microsecond. IDs are ordered by **decoded time**, not by sorting the glyph strings.

The command stores no state: callers must pass the latest ID in sequence. Tokens repeat, so the previous ID
is interpreted relative to the current UTC clock using the decoding ranges below.

## Arbitrary data (CLI)

```sh
./dayglyph encode < input.bin > token.txt
./dayglyph decode < token.txt > output.bin
token=$(./dayglyph encode 'hello')
./dayglyph decode "$token"      # writes the original UTF-8 bytes, without adding a newline
```

`encode` takes raw bytes from stdin or a UTF-8 text argument. `decode` reads one data token from stdin,
or accepts a token argument like `--decode`. The decoder stops at the declared length and ignores any following
characters, including the newline printed by `encode`. The CLI holds the payload in memory.

Use `encode --seed N` (0–255) to generate reproducible tokens; omitting it chooses a random seed.
`encode --header` prints the header it would encode. `decode --header` prints the declared header
without reading or validating the payload. Both print the same YAML fields. For example,
`./dayglyph encode --header --seed 42 'café'` prints:

```yaml
protocol: 1
seed: 42
length_bytes: 5
```

- A data token starts with literal `∠†`. Its seven-glyph header encodes six bytes: `01` (protocol byte),
  one seed byte, and a four-byte unsigned big-endian payload length. The header uses the ordinary digit mixer.
- Split the payload into six-byte blocks, zero-padding the last block on the right. Encode each block as a
  big-endian integer in seven base-154 digits. Before mixing, add `seed + block_number` to the rightmost digit
  modulo 154, without carrying. Blocks are numbered from one. Decoding unmixes first, then subtracts the offset.
- The encoder chooses a uniform remainder from 0 through 153. For remainders 0 through 101, it chooses equally
  between that value and that value plus 154. All 256 seed bytes are valid; each starting counter is equally likely.
- An empty payload has only the prefix and header. In general the token uses `9 + 7 × ceil(bytes / 6)` glyphs.
  The bare `∠†` is still a date token. A decoder rejects unsupported protocol bytes, truncated or out-of-range
  blocks, and nonzero padding.

## Web preview

The **Data** box tries to decode input starting with `∠†` and encodes everything else as text. Click **Encode** to
encode the literal input with a fresh seed, or **Decode** to check it as a token. Editing the input resumes automatic
detection. **Copy output** copies the displayed result. Binary previews use `·` for invalid UTF-8 bytes and
non-printable characters. To recover exact binary data, use the CLI.

Run `./docs-scripts/serve.sh` and open <http://localhost:9000/>. Refresh the page after editing files in `docs/`. Press Ctrl+C to stop the server.

## Format

Date and timestamp tokens do not contain a version marker. Decode them with the same protocol used to encode them.

- The alphabet contains 154 characters. Its readable groups and Unicode names are in the source.
- Preserve tokens exactly. Unicode compatibility normalization (NFKC or NFKD) changes `‼` into two ASCII `!` characters.
- Encoding order is determined by sorting the SHA-256 digests of `dayglyph-coprime:` followed by each character,
  encoded as UTF-8. This seed is part of the format.
- `--alphabet` prints the indexed encoding order and the order in which the characters appear in the source.
- Day zero is `0001-01-01` in the proleptic Gregorian calendar.
- For dates, reduce the number of days since day zero modulo **23,716** (`154²`).
- Write the value in base 154, padding with zero indices to the token length (two for dates).
- For every precision, keep the rightmost index `r` and replace every preceding index `x` with
  `(step × r − x) mod 154`. Starting immediately left of `r` and moving left, the steps are
  `1, 3, 5, 9, 13, 15`. Each is coprime to 154, so each position visits every glyph as `r` runs from 0 to 153.
  Look up the resulting indices in the shuffled alphabet. To decode, apply the same
  subtraction again before reading the base-154 value.
- Decoding chooses the nearest matching date within years 1–9999, preferring the future on an exact tie.

`dayglyph hash` encodes the fixed date `1010-01-01` and prints its token. The expected token is pinned to `∠†`;
if the computed token differs, the command still prints it, reports the mismatch on stderr, and exits with status 1.
This is a quick format check, not a collision-proof identifier: different encoding rules could produce the same token.

Tokens repeat about every **64.9 years**, so decoding normally resolves dates within about 32.5 years of today.
A token is not a permanent, globally unique date identifier.
`--test` shows date examples, the exact cycle length in days, and the closest past and future dates whose tokens
decode to a different cycle when today is the reference. Each boundary shows its date, token, and decoded date.
On an exact halfway tie, decoding favors the future; no special-character list is shown.
Use `--reference-date YYYY-MM-DD` with `--decode` when you know roughly when the glyph was created; it selects the
matching date nearest that date instead of today. This does not change the format's fixed day zero.

For timestamps, `--precision` chooses the encoded resolution; the default remains `date`.
The positional input accepts `YYYY-MM-DD`, timestamps with `Z` or a UTC offset, and timestamps without an offset
(interpreted in the machine's local timezone). Timestamps are converted to UTC before encoding; with the default
`date` precision, they encode their UTC date. With no positional input, the current time is used.
`milli` and `micro` are aliases for `millisecond` and `microsecond`, respectively.

| Precision   | Characters | Approximate cycle |
|:------------|-----------:|------------------:|
| Date        | 2          | 64.9 years        |
| Minute      | 4          | 1,069.4 years     |
| Second      | 5          | 2,744.8 years     |
| Millisecond | 6          | 422.7 years       |
| Microsecond | 7          | 65.1 years        |

Timestamp input must include a UTC offset or `Z`; offsets are converted to UTC. Without an input, the current UTC
time is used. Lower precision truncates the timestamp rather than rounding it. Timestamp tokens encode the number
of units since `0001-01-01T00:00:00Z` modulo `154^characters`, so their cycles are not necessarily whole days.
Decoding infers precision from token length and prints two unlabeled lines: UTC with `Z`, then local time with its UTC
offset. Use `--timezone utc` or `--timezone local` with `--decode` to print only the selected line.
Date-only tokens always print one date. `--reference-date YYYY-MM-DD` uses midnight UTC on that date.
The closest matching timestamp is selected within years 1–9999,
preferring the future on an exact tie. Microsecond precision describes the representation, not the accuracy of the
machine's clock.

Character counts mean Unicode code points, not bytes. Glyph rendering and double-click selection depend
on your terminal and font.

## Tests

```sh
python3 -m unittest -v
```

The tests cover every day code, timestamp precisions, wraparound, date boundaries, deterministic alphabet ordering,
and CLI behavior.
