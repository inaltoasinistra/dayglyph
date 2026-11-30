# Dayglyph protocol versions

Identify protocol versions only with sequential Git tags of the form `p<n>`. Do not hard-code numbered
protocol labels in source, documentation, or the UI.
Leave the active protocol version untagged. When a commit introduces the next protocol, tag its parent on the
protocol's development line with the outgoing version: this is the last commit implementing that version.
Keep existing protocol tags fixed so they can be compared.
When pushing code that introduces a new protocol, push the outgoing protocol tag to the same remote in the
same push as the branch.

Bump the protocol version whenever a change affects which token an input produces or how an existing token is
interpreted. This includes changes to the alphabet order or the reversible digit transformation, even if token
lengths and cycle lengths stay the same. Refactors that preserve the mapping do not require a new protocol tag.
