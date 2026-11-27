"""Atalhos para a apresentação.

uv run demo.py        -> prevê o cliente de exemplo (exemplos/novo_registro.json)
uv run demo.py api    -> sobe a API; depois abra http://127.0.0.1:8000/docs
"""

import json
import sys
from pathlib import Path

import uvicorn

from src.predict import load_model, predict_one


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "api":
        uvicorn.run("api.app:app", reload=True)
        return
    pipe, metadata = load_model()
    record = json.loads(Path("exemplos/novo_registro.json").read_text(encoding="utf-8"))
    print(json.dumps(predict_one(pipe, metadata, record), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
