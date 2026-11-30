# Dayglyph protocol versions

Use Git tags of the form `p<n>` to identify Dayglyph protocol versions: `p1`, `p2`, `p3`, and so on.
Leave the active protocol version untagged. When a commit introduces the next protocol, tag its parent on the
protocol's development line with the outgoing version: this is the last commit implementing that version.
For example, create `p1` when `p2` is implemented, and create `p2` only when `p3` is implemented.
Keep existing protocol tags fixed so they can be compared.
When pushing code that introduces a new protocol, push the outgoing protocol tag to the same remote in the
same push as the branch.

Bump the protocol version whenever a change affects which token an input produces or how an existing token is
interpreted. This includes changes to the alphabet order or the reversible digit transformation, even if token
lengths and cycle lengths stay the same. Refactors that preserve the mapping do not require a new protocol tag.
