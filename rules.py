# ──────────────────────────────────────────────────────────────────────────────
#  Nomic Rules
#  This is the ONLY file that can be changed via proposals.
#  Submit changes as a unified diff (.patch) against this file.
#
#  TAGGING SYSTEM
#  Items tagged  # #immutable  cannot be modified, retagged, or removed by patch.
#  Items tagged  # #mutable    can be changed freely.
#  You can upgrade a tag from #mutable → #immutable, but never downgrade.
#  Untagged items are treated as freely patchable.
#
#  RESTRICTIONS (enforced by the engine, cannot be bypassed here):
#    - No file I/O  (open, pathlib, io, os, sys, ...)
#    - No network   (socket, urllib, requests, httpx, ...)
#    - No subprocesses, threads, or imports of restricted modules
#    - No eval / exec / compile / __import__
#
#  PLAYER LIST SHAPE
#  Functions that receive `players` get a list of dicts, ordered by join time
#  (oldest first):
#      [{"discord_id": "123", "name": "Alice", "points": 4}, ...]
# ──────────────────────────────────────────────────────────────────────────────

# ── Core voting structure (immutable) ─────────────────────────────────────────
#
# The *shape* of voting (quorum check, then threshold check) is immutable.
# The *values* are delegated to mutable functions below, so they can evolve.
#
# TRANSMUTATION
#   A patch that downgrades any #immutable tag to #mutable is a "transmutation
#   proposal". Transmutations use a separate, stricter rule: unanimous YES
#   from every player except the proposer. This guarantees no simple majority
#   can ever weaken an immutable rule. To change an immutable item's *body*,
#   you must transmute it first, then submit a follow-up amendment.

TRANSMUTATION_THRESHOLD = 1.0  # #immutable — fraction of YES votes (of total) required to transmute

# #immutable
def tally_vote(yes_count: int, no_count: int, players: list, is_transmutation: bool) -> bool:
    """Return True if the proposal passes.

    Regular proposals use compute_quorum / compute_passing_threshold (mutable).
    Transmutations require unanimous YES (TRANSMUTATION_THRESHOLD) AND full
    participation from every non-proposer player.
    """
    total = yes_count + no_count
    if is_transmutation:
        required = max(1, len(players) - 1)  # everyone except proposer
        if total < required:
            return False
        if yes_count == 0:
            return False
        return (yes_count / total) >= TRANSMUTATION_THRESHOLD
    quorum = compute_quorum(players)
    threshold = compute_passing_threshold(players)
    if total < quorum:
        return False
    return (yes_count / total) >= threshold

# ── Quorum & threshold (mutable) ──────────────────────────────────────────────

# #mutable
def compute_quorum(players: list) -> int:
    """Minimum total votes needed for a proposal to count."""
    return max(1, (len(players) + 1) // 2)  # majority of roster, min 1

# #mutable
def compute_passing_threshold(players: list) -> float:
    """Fraction of YES votes (of total) needed to pass."""
    return 0.5

# ── Turn order (mutable) ──────────────────────────────────────────────────────

# #mutable
def next_player(current_player_id, players: list):
    """Return the discord_id of the next player to take a turn.

    `current_player_id` is the player who just finished a turn (or None
    when the game is starting). Default behaviour: round-robin by join order.
    """
    ids = [p["discord_id"] for p in players]
    if not ids:
        return current_player_id
    if current_player_id not in ids:
        return ids[0]
    idx = ids.index(current_player_id)
    return ids[(idx + 1) % len(ids)]

# #mutable
def can_propose(proposer_id: str, current_turn_player_id, players: list) -> bool:
    """Whether this player is allowed to submit a proposal right now."""
    return proposer_id == current_turn_player_id

# #mutable
def can_vote(voter_id: str, proposer_id: str, players: list) -> int:
    """How much this player's vote counts on a given proposal.

    Return values:
        0 (or False)  — excluded; no vote counted
        1 (or True)   — one normal vote (the default for eligible voters)
        N > 1         — weighted: this voter's click counts as N votes
    The engine sums weights per answer to produce the final yes/no totals.

    The engine cannot prevent Discord users from clicking the poll, but it
    filters/weights votes at tally time using this function. By default the
    proposer can't vote on their own proposal and only roster players count.

    Example a proposal could vote in (random weight 1–5):
        return 0 if voter_id == proposer_id or voter_id not in player_ids \\
               else random.randint(1, 5)
    """
    player_ids = {p["discord_id"] for p in players}
    if voter_id not in player_ids or voter_id == proposer_id:
        return 0
    return 1

# ── Game lifecycle (mutable) ──────────────────────────────────────────────────

MIN_PLAYERS_TO_START = 2  # #mutable
TARGET_SCORE = 100        # #mutable

# #mutable
def can_start_game(players: list) -> bool:
    """Whether the game has enough players to begin."""
    return len(players) >= MIN_PLAYERS_TO_START

# #mutable
def can_join_game(player_id: str, players: list, phase: str) -> bool:
    """Whether a player is allowed to join in the current phase."""
    return phase == "join"

# #mutable
def check_winner(players: list):
    """Return discord_id of winner if game is over, else None."""
    for p in players:
        if p["points"] >= TARGET_SCORE:
            return p["discord_id"]
    return None

# ── Proposal flow (mutable) ───────────────────────────────────────────────────

PROPOSAL_DURATION_HOURS = 48  # #mutable
ALLOW_CONCURRENT_PROPOSALS = False  # #mutable
ALLOW_AMEND = True  # #mutable — can a proposer replace their patch before votes close?

# #mutable
def can_amend(proposer_id: str, current_proposer_id: str) -> bool:
    """Whether the proposer can amend (replace the patch on) their open proposal."""
    return ALLOW_AMEND and proposer_id == current_proposer_id

# #mutable
def can_withdraw(proposer_id: str, current_proposer_id: str) -> bool:
    """Whether the proposer can withdraw their open proposal."""
    return proposer_id == current_proposer_id

# #mutable
def advance_turn_on_withdraw() -> bool:
    """If True, withdrawing your proposal still counts as taking your turn."""
    return False

# #mutable
def is_valid_patch(patch_text: str, description: str, proposer_id: str, players: list):
    """Player-extensible patch validation, run *after* the engine's mandatory
    safety / immutability / transmutation checks have already passed.

    Use this to add gameplay-level constraints — size limits, banned topics,
    description format requirements, per-player cooldowns, whatever you can
    agree on. The engine checks are non-negotiable; this is on top.

    Return values:
        True      — accept the patch
        a string  — reject the patch, with that string shown as the reason
        anything else falsy — reject with a generic message

    WARNING: if you make this function reject every proposal, the game is
    stuck — even a proposal that fixes is_valid_patch will be rejected. The
    only escape is editing rules.py directly on the bot's host. Test your
    rules carefully before transmuting this to #immutable.

    Examples a proposal could vote in:

        # No patch over 100 lines:
        if patch_text.count("\\n") > 100:
            return "Patch too long — max 100 lines."

        # Description must start with a category tag:
        if not description.startswith(("[scoring]", "[turn]", "[meta]")):
            return "Description must start with [scoring], [turn], or [meta]."
    """
    return True

# ── Scoring (mutable) ─────────────────────────────────────────────────────────

POINTS_PASSED = 10  # #mutable
POINTS_FAILED = 0   # #mutable

# #mutable
def award_points(passed: bool, proposer_id: str, players: list) -> dict:
    """Return a dict {discord_id: points_to_add} describing the score changes
    that should occur when a proposal resolves. Defaults: proposer gets
    POINTS_PASSED on success, POINTS_FAILED on failure.
    """
    delta = POINTS_PASSED if passed else POINTS_FAILED
    return {proposer_id: delta} if delta else {}

# ── Poll appearance (mutable) ─────────────────────────────────────────────────

# #mutable
def get_poll_question(proposer: str, proposal_id: int) -> str:
    """Text shown as the Discord poll question (max 300 chars)."""
    return f"Proposal #{proposal_id} by {proposer} — accept this rule change?"

# #mutable
def get_poll_answers() -> list:
    """Ordered list of poll answer labels. Index 0 = YES, index 1 = NO."""
    return ["✅ Yes", "❌ No"]
