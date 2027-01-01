
import json
import os
import sqlite3

from contextlib import contextmanager


DB_PATH = os.getenv("DB_PATH", "iot_9696.db")


@contextmanager
def conectar():
    conexao = sqlite3.connect(DB_PATH, timeout=30)
    conexao.row_factory = sqlite3.Row

    try:
        with conexao:
            yield conexao
    finally:
        conexao.close()


def inicializar_banco():
    with conectar() as conexao:
        conexao.executescript("""
            CREATE TABLE IF NOT EXISTS itens (
                id TEXT PRIMARY KEY,
                nome TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS eventos (
                event_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                temperatura_c REAL NOT NULL,
                umidade_pct REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ocorrencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT,
                tipo TEXT NOT NULL,
                motivo TEXT NOT NULL,
                payload TEXT NOT NULL,
                registrado_em TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)


def registrar_ocorrencia(
    conexao, evento, tipo, motivo
):
    event_id = (
        evento.get("event_id")
        if isinstance(evento, dict)
        else None
    )

    conexao.execute("""
        INSERT INTO ocorrencias (
            event_id, tipo, motivo, payload
        )
        VALUES (?, ?, ?, ?)
    """, (
        str(event_id) if event_id is not None else None,
        tipo,
        motivo,
        json.dumps(evento, ensure_ascii=False)
    ))


def salvar_evento(evento):
    with conectar() as conexao:
        cursor = conexao.execute("""
            INSERT INTO eventos (
                event_id,
                device_id,
                timestamp,
                temperatura_c,
                umidade_pct
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(event_id) DO NOTHING
        """, (
            evento["event_id"],
            evento["device_id"],
            evento["timestamp"],
            evento["temperatura_c"],
            evento["umidade_pct"]
        ))

        if cursor.rowcount == 0:
            registrar_ocorrencia(
                conexao,
                evento,
                "DUPLICADO",
                "event_id ja processado"
            )
            return False

        return True


def salvar_invalido(evento, motivo):
    with conectar() as conexao:
        registrar_ocorrencia(
            conexao,
            evento,
            "INVALIDO",
            motivo
        )


def obter_resumo():
    with conectar() as conexao:
        dados = conexao.execute("""
            SELECT
                COUNT(*) AS total,
                ROUND(AVG(temperatura_c), 2)
                    AS temperatura_media_c,
                ROUND(MIN(temperatura_c), 2)
                    AS temperatura_minima_c,
                ROUND(MAX(temperatura_c), 2)
                    AS temperatura_maxima_c,
                ROUND(AVG(umidade_pct), 2)
                    AS umidade_media_pct
            FROM eventos
        """).fetchone()

        ocorrencias = conexao.execute("""
            SELECT tipo, COUNT(*) AS total
            FROM ocorrencias
            GROUP BY tipo
        """).fetchall()

        contagens = {
            linha["tipo"]: linha["total"]
            for linha in ocorrencias
        }

        validos = dados["total"]
        duplicados = contagens.get("DUPLICADO", 0)
        invalidos = contagens.get("INVALIDO", 0)

        return {
            "aluno_id": "aluno-9696",
            "total_recebidos": (
                validos + duplicados + invalidos
            ),
            "total_processados": validos,
            "total_duplicados": duplicados,
            "total_invalidos": invalidos,
            "temperatura_media_c":
                dados["temperatura_media_c"],
            "temperatura_minima_c":
                dados["temperatura_minima_c"],
            "temperatura_maxima_c":
                dados["temperatura_maxima_c"],
            "umidade_media_pct":
                dados["umidade_media_pct"]
        }


def salvar_item(item_id, nome):
    with conectar() as conexao:
        conexao.execute("""
            INSERT INTO itens (id, nome)
            VALUES (?, ?)
            ON CONFLICT(id) DO UPDATE SET
                nome = excluded.nome
        """, (item_id, nome))

    return {
        "id": item_id,
        "nome": nome
    }


def listar_eventos():
    """Consulta os eventos validos para analise de IA."""
    with conectar() as conexao:
        eventos = conexao.execute("""
            SELECT
                event_id,
                device_id,
                timestamp,
                temperatura_c,
                umidade_pct
            FROM eventos
            ORDER BY timestamp, event_id
        """).fetchall()

        return [dict(evento) for evento in eventos]
