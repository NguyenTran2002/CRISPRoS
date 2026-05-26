"""ML scorer implementations.

Stage 2+ will add CRISPR-M, DeepBE, PRIDICT2.0, ESM-2 wrappers running on
CPU-only PyTorch. Models are loaded lazily on first request — never on import
or healthz — to keep cold start fast.
"""
