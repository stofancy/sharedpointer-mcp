"""Recreate a validated mouse recording in a new white Paint document. No model."""

import argparse
from pathlib import Path

from sharedpointer.paint.journal import UnexpectedInk, check, repeat


def replay(source, original_timing=False, film=False, strict=False, offer_retry=False):
    try:
        return repeat(source, original_timing, film, strict)
    except UnexpectedInk as err:
        if not offer_retry:
            raise
        print(err, flush=True)
        print(
            "The previous document is preserved. Switch back to this console to retry.", flush=True
        )
        if (
            input(
                "Type R and press Enter to draw once in a fresh window with every checkpoint, or Enter to stop: "
            )
            .strip()
            .upper()
            != "R"
        ):
            raise
    return repeat(source, original_timing, film, True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--verify-only", action="store_true", help="check the recording offline, no GUI"
    )
    parser.add_argument(
        "--original-timing",
        action="store_true",
        help="preserve the original start times when possible",
    )
    parser.add_argument(
        "--strict", action="store_true", help="wait for all visual checkpoints even during playback"
    )
    parser.add_argument(
        "--film", action="store_true", help="save intermediate screenshots of Paint"
    )
    parser.add_argument(
        "--offer-retry",
        action="store_true",
        help="on a pixel discrepancy, offer one fresh strict replay",
    )
    args = parser.parse_args()
    if args.verify_only:
        print(check(args.source)[0])
    else:
        replay(
            args.source.resolve(), args.original_timing, args.film, args.strict, args.offer_retry
        )
