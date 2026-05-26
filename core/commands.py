"""Player commands (input-agnostic)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlayerCommand:
    """Direction intent applied to a snake on a single frame.

    At most one flag should be ``True`` per command. Mutually exclusive
    flags are resolved by the input layer.
    """

    turn_up: bool = False
    turn_down: bool = False
    turn_left: bool = False
    turn_right: bool = False
