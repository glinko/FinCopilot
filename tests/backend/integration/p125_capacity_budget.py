"""Test-only capacity models and fixed geometry; no product/runtime policy."""

MIB = 1024 * 1024
REFERENCE_PAGE_ROWS = 50
SETUP_BATCH_ROWS = 10
CHECKPOINT_MAX_WAL_MIB = 64
CHECKPOINT_MIN_WAL_MIB = 32
CHECKPOINT_RESERVE_MIB = 192
MODELS = frozenset({"conservative", "checkpoint-bounded"})


def minimum_volume_bytes(capacity, model):
    if model not in MODELS:
        raise ValueError("Unknown test capacity model")
    if type(capacity) is not dict:
        raise ValueError("Measured capacity required")
    fields = (
        "baseline_database_bytes",
        "database_bytes",
        "projected_relation_growth_bytes",
        "conservative_planning_bytes",
    )
    if any(type(capacity.get(key)) is not int or capacity[key] <= 0 for key in fields):
        raise ValueError("Invalid measured capacity sizes")
    baseline = capacity["baseline_database_bytes"]
    observed = capacity["database_bytes"]
    projected = capacity["projected_relation_growth_bytes"]
    conservative = capacity["conservative_planning_bytes"]
    if observed < baseline or conservative < baseline + projected or conservative <= observed:
        raise ValueError("Capacity estimate is below measured data")
    if model == "conservative":
        return conservative  # Preserve the original all-WAL-unrecycled floor.
    minimum = baseline + projected + (projected + 9) // 10 + CHECKPOINT_RESERVE_MIB * MIB
    if minimum <= observed:
        raise ValueError("Checkpoint planning estimate is below measured data")
    return minimum


def expected_postgres_settings(model):
    if model not in MODELS:
        raise ValueError("Unknown test capacity model")
    values = {
        "fsync": "on",
        "full_page_writes": "on",
        "shared_buffers": "32MB",
        "max_connections": "20",
    }
    if model == "checkpoint-bounded":
        values.update(
            max_wal_size=f"{CHECKPOINT_MAX_WAL_MIB}MB",
            min_wal_size=f"{CHECKPOINT_MIN_WAL_MIB}MB",
            archive_mode="off",
            replication_slots=0,
        )
    return values


def owned_postgres_command(profile, model):
    if model not in MODELS or model != "conservative" and profile != "aggregate":
        raise ValueError("Checkpoint model requires the explicit aggregate profile")
    if model == "conservative":
        return None  # Every existing profile keeps its source-owned PG command.
    return [
        "postgres",
        "-c",
        "shared_buffers=32MB",
        "-c",
        "max_connections=20",
        "-c",
        "fsync=on",
        "-c",
        "full_page_writes=on",
        "-c",
        f"max_wal_size={CHECKPOINT_MAX_WAL_MIB}MB",
        "-c",
        f"min_wal_size={CHECKPOINT_MIN_WAL_MIB}MB",
    ]
