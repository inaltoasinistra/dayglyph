# Dayglyph protocol versions

Maintain the protocol history in `protocol.md`. Record the format hash and the inclusive first and last verified
commits for each protocol. Extend the existing row when a new decoder still reads every previously valid token
with the same meaning under the same decoding conditions. This includes adding token lengths, token types, or CLI
commands such as `encode` and `decode`. Note significant extensions in the prose below the table.
Start a new row only if an existing token becomes invalid or changes meaning, even if the date fingerprint stays
the same. Do not assign numbered protocol labels or Git tags.
