# Dayglyph protocol history

The format hash is the token for `1010-01-01`. Each row covers an inclusive range of commits using the same token
format. The last row ends at the latest verified commit. For revisions predating `./dayglyph hash`, the fingerprint
was obtained with `./dayglyph 1010-01-01`.

| Format hash | First commit         | Last commit          |
|:------------|:---------------------|:---------------------|
| `om`        | [`3d77536`][3d77536] | [`20b032d`][20b032d] |
| `om`        | [`db1d6ad`][db1d6ad] | [`015d12d`][015d12d] |
| `◑y`        | [`3e03022`][3e03022] | [`7ad3bc6`][7ad3bc6] |
| `♮⌘`        | [`ac2ff7b`][ac2ff7b] | [`5145bfe`][5145bfe] |
| `t⌘`        | [`934d48a`][934d48a] | [`91f4488`][91f4488] |
| `⏏†`        | [`5832f0a`][5832f0a] | [`39ee494`][39ee494] |

The first two rows share `om` because [`db1d6ad`][db1d6ad] introduced timestamp tokens while preserving date tokens.
The change from `t⌘` to `⏏†` reordered the alphabet for all tokens and introduced coprime steps for timestamp digits.

[3d77536]: https://github.com/inaltoasinistra/dayglyph/commit/3d77536283d91460abb28aecca08cec00e5cf35f
[20b032d]: https://github.com/inaltoasinistra/dayglyph/commit/20b032db6dcead81d42a222c111c1f6e119f0d20
[db1d6ad]: https://github.com/inaltoasinistra/dayglyph/commit/db1d6add7c525074d9988982b890ffdf39e12612
[015d12d]: https://github.com/inaltoasinistra/dayglyph/commit/015d12d97412be1c1221ccd57392aa5e17a4f8b2
[3e03022]: https://github.com/inaltoasinistra/dayglyph/commit/3e03022cd855505b4d14e06e2dca0158b140064d
[7ad3bc6]: https://github.com/inaltoasinistra/dayglyph/commit/7ad3bc680da1be64b32c27424b638a74a02c9f02
[ac2ff7b]: https://github.com/inaltoasinistra/dayglyph/commit/ac2ff7bb8ada11d2cf76165b97b0c37304abdd2b
[5145bfe]: https://github.com/inaltoasinistra/dayglyph/commit/5145bfe074bb7b40646cec231eb2447f98d60701
[934d48a]: https://github.com/inaltoasinistra/dayglyph/commit/934d48a445e97864688b31b6664844967669d0db
[91f4488]: https://github.com/inaltoasinistra/dayglyph/commit/91f448821acee7cd84f8b66dcd72d78403190840
[5832f0a]: https://github.com/inaltoasinistra/dayglyph/commit/5832f0a270f2271047e7328de73cb1dc36447ff0
[39ee494]: https://github.com/inaltoasinistra/dayglyph/commit/39ee4946816d6b529ed17726a36d455440fbe81e
