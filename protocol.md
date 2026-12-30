# Dayglyph protocol history

Dayglyph's protocol defines what each valid token means. A new token format **extends the same protocol** if the
new decoder still reads every previously valid token and gives it the same meaning under the same decoding conditions
(for example, the same reference date). Older decoders need not understand the new tokens. A change that rejects or
reinterprets a previously valid token breaks compatibility.

Each row records the inclusive range of verified commits for one protocol, including its compatible extensions.
A new row marks a breaking change. The format hash is the token for the single
date `1010-01-01`; matching hashes alone do not establish compatibility. For revisions predating `./dayglyph hash`,
the fingerprint was obtained with `./dayglyph 1010-01-01`.

The row number `n` identifies the installed command `dayglyph<n>`, copied from that row's last verified commit.
For example, `dayglyph6` runs the `∠†` decoder. Use `./dayglyph` in the checkout to run the development version.

| # | Format hash | First commit         | Last commit          |
|--:|:------------|:---------------------|:---------------------|
| 1 | `om`        | [`3d77536`][3d77536] | [`015d12d`][015d12d] |
| 2 | `◑y`        | [`3e03022`][3e03022] | [`7ad3bc6`][7ad3bc6] |
| 3 | `♮⌘`        | [`ac2ff7b`][ac2ff7b] | [`5145bfe`][5145bfe] |
| 4 | `t⌘`        | [`934d48a`][934d48a] | [`91f4488`][91f4488] |
| 5 | `⏏†`        | [`5832f0a`][5832f0a] | [`7a273df`][7a273df] |
| 6 | `∠†`        | [`c30c5f5`][c30c5f5] | [`0b1895d`][0b1895d] |
| 7 | `n⌗`        | [`f22c9e9`][f22c9e9] | [`f22c9e9`][f22c9e9] |

Within `om`, [`db1d6ad`][db1d6ad] introduced timestamp tokens while preserving date tokens.
The change from `t⌘` to `⏏†` reordered the alphabet for all tokens and introduced coprime steps for timestamp digits.
Within `⏏†`, [`68e3c48`][68e3c48] added binary data tokens while preserving all date and timestamp tokens.

The change from `⏏†` to `∠†` replaces `≪` and `≫` with `¥` and `€` to avoid confusion with `«` and `»`.
It also replaces `☃☄♚♛♜♝♞⌁⬡⬢☀` with `£æœ₯₮₲‼÷₵þ±` for readability in the Xteink X3 clock font.
The alphabet still has 154 characters. The shuffled indices changed, so even tokens without the removed characters
can decode differently. Use the original decoder for old tokens.

The change from `∠†` to `n⌗` adds `¼½¾²³°¹ĳū‰^`, expanding the alphabet from 154 to 165 characters.
The date cycle increases to 27,225 days, and the mixing steps change to `1, 2, 4, 7, 8, 13`.

[3d77536]: https://github.com/inaltoasinistra/dayglyph/commit/3d77536283d91460abb28aecca08cec00e5cf35f
[db1d6ad]: https://github.com/inaltoasinistra/dayglyph/commit/db1d6add7c525074d9988982b890ffdf39e12612
[015d12d]: https://github.com/inaltoasinistra/dayglyph/commit/015d12d97412be1c1221ccd57392aa5e17a4f8b2
[3e03022]: https://github.com/inaltoasinistra/dayglyph/commit/3e03022cd855505b4d14e06e2dca0158b140064d
[7ad3bc6]: https://github.com/inaltoasinistra/dayglyph/commit/7ad3bc680da1be64b32c27424b638a74a02c9f02
[ac2ff7b]: https://github.com/inaltoasinistra/dayglyph/commit/ac2ff7bb8ada11d2cf76165b97b0c37304abdd2b
[5145bfe]: https://github.com/inaltoasinistra/dayglyph/commit/5145bfe074bb7b40646cec231eb2447f98d60701
[934d48a]: https://github.com/inaltoasinistra/dayglyph/commit/934d48a445e97864688b31b6664844967669d0db
[91f4488]: https://github.com/inaltoasinistra/dayglyph/commit/91f448821acee7cd84f8b66dcd72d78403190840
[5832f0a]: https://github.com/inaltoasinistra/dayglyph/commit/5832f0a270f2271047e7328de73cb1dc36447ff0
[68e3c48]: https://github.com/inaltoasinistra/dayglyph/commit/68e3c4858b6116361d1e4e4c68b76f260a5de015
[7a273df]: https://github.com/inaltoasinistra/dayglyph/commit/7a273df234620f337ce90441f585f1ce517a68b2
[c30c5f5]: https://github.com/inaltoasinistra/dayglyph/commit/c30c5f508e2148bea8ffe38cf45f2907205d0bbb
[0b1895d]: https://github.com/inaltoasinistra/dayglyph/commit/0b1895d25ac0a0983cc3492f5fbd03ccb0919270
[f22c9e9]: https://github.com/inaltoasinistra/dayglyph/commit/f22c9e9391a042765ace6897b9494ab83ea9700f
