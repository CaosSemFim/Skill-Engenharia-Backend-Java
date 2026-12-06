"""Ensaio local: SQLite como destino SQL e offset modelado no coordenador.

Executar com Python 3.10+ e SQLite 3.35+: python3 avaliacao/kafka_reentrega.py
Não requer serviços. A interrupção do processo e o armazenamento SQL são reais.
O grupo, o broker, Spring Kafka e PostgreSQL exigem o ensaio do guia.
"""

from contextlib import closing
from multiprocessing import get_context
from pathlib import Path
import os
import sqlite3
import sys
from tempfile import TemporaryDirectory


QUEDA = 71
ID_EVENTO = "e57"
PROJECAO = "credito"
OFFSET = 9


def consumir(arquivo, barreira):
    with closing(sqlite3.connect(arquivo)) as db:
        db.execute("BEGIN")
        nova_linha = db.execute(
            "INSERT INTO processados VALUES (?, ?) "
            "ON CONFLICT(projecao, evento) DO NOTHING RETURNING evento",
            (PROJECAO, ID_EVENTO),
        ).fetchone()
        if nova_linha is not None:
            atualizadas = db.execute(
                "UPDATE contas SET centavos = centavos + 100 WHERE id = 42"
            ).rowcount
            if atualizadas != 1:
                raise ValueError("A conta do crédito não existe")
        if barreira == "antes":
            os._exit(QUEDA)
        db.commit()
        if barreira == "depois":
            os._exit(QUEDA)


def entregar(arquivo, barreira):
    processo = get_context("spawn").Process(target=consumir, args=(arquivo, barreira))
    processo.start()
    processo.join(timeout=10)
    if processo.is_alive():
        processo.kill()
        processo.join()
        raise TimeoutError("Consumidor não chegou ao ponto de parada")
    return processo.exitcode


def observar(arquivo):
    with closing(sqlite3.connect(arquivo)) as db:
        saldo = db.execute("SELECT centavos FROM contas WHERE id = 42").fetchone()[0]
        marcadores = db.execute("SELECT COUNT(*) FROM processados").fetchone()[0]
        return saldo, marcadores


def exigir(recebido, esperado, contexto):
    if recebido != esperado:
        raise AssertionError(f"{contexto}: esperado {esperado!r}, obtido {recebido!r}")


def verificar(arquivo, barreira, estado_na_queda):
    with closing(sqlite3.connect(arquivo)) as db:
        db.executescript("""
            CREATE TABLE contas (id INTEGER PRIMARY KEY, centavos INTEGER NOT NULL);
            CREATE TABLE processados (
                projecao TEXT NOT NULL, evento TEXT NOT NULL,
                PRIMARY KEY (projecao, evento)
            );
            INSERT INTO contas VALUES (42, 0);
        """)
    # O coordenador simula um grupo que retoma do último offset confirmado.
    proxima_posicao = OFFSET
    exigir(entregar(arquivo, barreira), QUEDA, "interrupção na barreira")
    exigir(observar(arquivo), estado_na_queda, "saldo e marcadores na queda")

    if proxima_posicao == OFFSET:
        exigir(entregar(arquivo, None), 0, "retorno normal na reentrega")
        proxima_posicao += 1
    exigir((observar(arquivo), proxima_posicao), ((100, 1), OFFSET + 1), "estado final")
    print(f"Queda {barreira} do commit: {estado_na_queda} → (100, 1), "
          f"offset modelado {OFFSET} → {proxima_posicao}")


if __name__ == "__main__":
    print(f"Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}")
    with TemporaryDirectory() as pasta:
        verificar(Path(pasta) / "antes.db", "antes", (0, 0))
        verificar(Path(pasta) / "depois.db", "depois", (100, 1))
