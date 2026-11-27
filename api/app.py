from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.predict import load_model, predict_one

pipe, metadata = load_model()
app = FastAPI(title="N3 – Propensão de adesão ao depósito a prazo")


class Cliente(BaseModel):
    idade: int = Field(ge=18, le=100)
    profissao: str
    estado_civil: str
    escolaridade: str
    inadimplente: str
    saldo_medio_anual: int
    financiamento_imobiliario: str
    emprestimo_pessoal: str
    tipo_contato: str
    dia_contato: int = Field(ge=1, le=31)
    mes_contato: str
    contatos_campanha: int = Field(ge=1)
    dias_desde_contato_anterior: int = Field(ge=-1, description="-1 = nunca contatado")
    contatos_anteriores: int = Field(ge=0)
    resultado_campanha_anterior: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "modelo": metadata["model_name"],
        "gold_version": metadata["gold_version"],
    }


@app.post("/predict")
def predict(cliente: Cliente):
    return predict_one(pipe, metadata, cliente.model_dump())
