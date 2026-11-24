"""skill-pack-gate: a gate for vertical skill packs.

Every skill in a pack declares a permission tier (read / draft / send) in the
pack manifest. Send-tier skills must physically pass a declared gate before
they may act. This package validates packs against SPEC.md.
"""

__version__ = "0.1.0"
