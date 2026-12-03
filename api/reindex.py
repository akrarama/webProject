"""python reindex.py - пересчёт эмбеддингов курсов (AI-05). Идемпотентен: актуальные пропускает."""
from config import get_settings
from db import SessionLocal  # из лабораторной 9
from embeddings import config_from_settings, reindex_all
from hardening import configure_logging

if __name__ == "__main__":
    configure_logging()
    cfg = config_from_settings(get_settings())
    with SessionLocal() as db:
        updated, total = reindex_all(db, cfg)
    print(f"reindex: пересчитано {updated} из {total} курсов (режим {cfg.mode}, модель {cfg.model_name})")
