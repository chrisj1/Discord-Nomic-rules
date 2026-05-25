# ──────────────────────────────────────────────────────────────────────────────
#  Nomic Rules
#  This is the ONLY file that can be changed via proposals.
#  Submit changes as a unified diff (.patch) against this file.
#
#  RESTRICTIONS (enforced by the engine, cannot be bypassed here):
#    - No file I/O  (open, pathlib, io, os, sys, ...)
#    - No network   (socket, urllib, requests, httpx, ...)
#    - No subprocesses, threads, or imports of restricted modules
#    - No eval / exec / compile / __import__
# ──────────────────────────────────────────────────────────────────────────────

# ── Voting ────────────────────────────────────────────────────────────────────

QUORUM = 3                    # minimum total votes for a result to count
PASSING_THRESHOLD = 0.5       # fraction of YES votes needed to pass
PROPOSAL_DURATION_HOURS = 48  # how long Discord polls stay open

# ── Scoring ───────────────────────────────────────────────────────────────────

POINTS_PASSED = 10   # points awarded to proposer when proposal passes
POINTS_FAILED = 0    # points awarded to proposer when proposal fails


# ── Vote tallying ─────────────────────────────────────────────────────────────

def tally_vote(yes_count: int, no_count: int) -> bool:
    """Return True if the proposal passes."""
    total = yes_count + no_count
    if total < QUORUM:
        return False
    return (yes_count / total) >= PASSING_THRESHOLD


# ── Scoring ───────────────────────────────────────────────────────────────────

def award_points(passed: bool) -> int:
    """Points awarded to the proposer after the vote concludes."""
    return POINTS_PASSED if passed else POINTS_FAILED


# ── Poll appearance ───────────────────────────────────────────────────────────

def get_poll_question(proposer: str, proposal_id: int) -> str:
    """Text shown as the Discord poll question (max 300 chars)."""
    return f"Proposal #{proposal_id} by {proposer} — accept this rule change?"


def get_poll_answers() -> list:
    """
    Ordered list of poll answer labels.
    Convention: index 0 = YES, index 1 = NO.
    The engine always treats the first answer as YES and the second as NO.
    """
    return ["✅ Yes", "❌ No"]
