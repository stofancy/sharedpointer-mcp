"""Checks that stay enabled in optimized Python builds."""


def require(ok, message):
    if not ok:
        raise RuntimeError(message)
