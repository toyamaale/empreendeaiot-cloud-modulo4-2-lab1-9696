
from flask import Flask, jsonify, request

from persistencia import (
    inicializar_banco,
    obter_resumo,
    listar_eventos,
    salvar_item
)


app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "aluno_id": "aluno-9696"
    }), 200


@app.route("/itens/<item_id>", methods=["PUT"])
def upsert_item(item_id):
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "corpo da requisicao deve ser um objeto JSON"
        }), 400

    if "nome" not in dados:
        return jsonify({
            "erro": "campo 'nome' obrigatorio"
        }), 400

    nome = dados["nome"]

    if not isinstance(nome, str) or not nome.strip():
        return jsonify({
            "erro": "campo 'nome' deve ser uma string nao vazia"
        }), 400

    inicializar_banco()

    item = salvar_item(item_id, nome.strip())

    return jsonify(item), 200


@app.route("/resumo", methods=["GET"])
def resumo():
    inicializar_banco()
    return jsonify(obter_resumo()), 200



@app.route("/anomalias", methods=["GET"])
def anomalias():
    from analise_ia import analisar_eventos

    inicializar_banco()

    eventos = listar_eventos()

    return jsonify(analisar_eventos(eventos)), 200


if __name__ == "__main__":
    inicializar_banco()
    app.run(host="0.0.0.0", port=8080)
