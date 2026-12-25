# Dayglyph protocol versions

Update `protocol.md` on `master` only after a feature branch has been merged. Record the final merged format and
omit intermediate formats developed on the branch. Record the format hash and the inclusive first and last verified
commits for each protocol. Extend the existing row when a new decoder still reads every previously valid token
with the same meaning under the same decoding conditions. This includes adding token lengths, token types, or CLI
commands such as `encode` and `decode`. Note significant extensions in the prose below the table.
Start a new row only if an existing token becomes invalid or changes meaning, even if the date fingerprint stays
the same. Do not assign numbered protocol labels or Git tags.

## Alphabet size and mixing steps

When the encoding alphabet size changes, add a new protocol row after the merge. Recalculate the mixing steps in both
`dayglyph` and `docs/dayglyph.js`. Use the first six positive integers coprime to the new alphabet size, in
ascending order starting immediately left of the rightmost digit. Verify that `gcd(step, alphabet_size) == 1`
for every step so each mixed position visits every glyph as the rightmost digit cycles through the alphabet.
Update the documented steps and test vectors, and verify that both implementations produce identical tokens.
