# Send screening memo (tier: send)

## Gate
This is the pack's only send-tier skill, and it is gated: the memo leaves only
after a named human approves the exact final text. The approval, the SHA-256 of
the approved text, and the recipient are written to the send log before the send
is attempted; a text changed after approval must be approved again.

Without a logged approval this skill does nothing.
