"""Shared literal constants and model-id helpers for the OpenCode Go Model Optimizer."""

PROG = "opencode-go-model-optimizer"
PROVIDER_ID = "opencode-go"


def bare_model_id(model_id: str) -> str:
    """Strip the known provider prefix from a model id (``opencode-go/x`` -> ``x``).

    Only the exact ``PROVIDER_ID`` prefix is removed, so a genuinely nested id
    keeps its remaining path instead of losing its first segment.
    """
    return str(model_id).removeprefix(f"{PROVIDER_ID}/")
