"""Afriva infrastructure & monitoring layer.

Integration (3 lines in app/main.py) is described in INFRA_README.md::

    from app.infra import setup_infra
    setup_infra(app)            # add BEFORE CORSMiddleware so 429s carry CORS headers
"""
from app.infra.setup import setup_infra

__all__ = ["setup_infra"]
