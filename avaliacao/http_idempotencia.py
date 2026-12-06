"""Ensaio local de idempotência HTTP com SQLite. Executar com Python 3.9+."""
import http.client
import json
import sqlite3
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Identidades de teste. Em uma aplicação viriam da autenticação do servidor.
TENANTS = {"conta-a": "A", "conta-b": "B"}
DDL = """
CREATE TABLE saldo (tenant TEXT PRIMARY KEY, quantidade INTEGER NOT NULL CHECK (quantidade >= 0));
CREATE TABLE reserva (id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, quantidade INTEGER NOT NULL);
CREATE TABLE comando (
  tenant TEXT NOT NULL, operacao TEXT NOT NULL, chave TEXT NOT NULL,
  quantidade INTEGER NOT NULL, reserva_id INTEGER NOT NULL REFERENCES reserva(id),
  PRIMARY KEY (tenant, operacao, chave)
);
INSERT INTO saldo VALUES ('A', 10), ('B', 10);
"""


def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(mensagem)


def executar():
    with tempfile.TemporaryDirectory() as pasta:
        base = Path(pasta) / "reservas.db"
        with closing(sqlite3.connect(base)) as db:
            db.executescript(DDL)

        a_antes_do_commit = threading.Event()
        b_observou_bloqueio = threading.Event()
        liberar_a = threading.Event()

        def reservar(tenant, chave, quantidade, etapa):
            with closing(sqlite3.connect(base, timeout=12)) as db, db:
                db.execute("PRAGMA foreign_keys = ON")
                # O SQLite serializa os escritores. No PostgreSQL, a disputa
                # por chave única e a visibilidade do vencedor têm outro mecanismo.
                if etapa == "B":
                    db.execute("PRAGMA busy_timeout = 0")
                    try:
                        db.execute("BEGIN IMMEDIATE")
                    except sqlite3.OperationalError as erro:
                        # Código numérico no Python 3.11+ e texto do SQLite nos anteriores.
                        codigo = getattr(erro, "sqlite_errorcode", None)
                        if codigo is None:
                            bloqueada = str(erro) == "database is locked"
                        else:
                            bloqueada = (codigo & 0xff) == 5  # SQLITE_BUSY
                        if not bloqueada:
                            raise
                        b_observou_bloqueio.set()
                    else:
                        raise RuntimeError("B adquiriu a escrita enquanto A deveria mantê-la")
                    db.execute("PRAGMA busy_timeout = 12000")
                db.execute("BEGIN IMMEDIATE")
                anterior = db.execute(
                    "SELECT quantidade, reserva_id FROM comando "
                    "WHERE tenant=? AND operacao='reserva' AND chave=?", (tenant, chave)
                ).fetchone()
                if anterior:
                    if anterior[0] != quantidade:
                        return 409, {"erro": "chave usada com outra quantidade"}
                    return 200, {"id": anterior[1]}
                alteracao = db.execute(
                    "UPDATE saldo SET quantidade=quantidade-? WHERE tenant=? AND quantidade>=?",
                    (quantidade, tenant, quantidade)
                )
                if not alteracao.rowcount:
                    return 409, {"erro": "saldo insuficiente"}
                nova = db.execute("INSERT INTO reserva(tenant, quantidade) VALUES (?, ?)",
                                  (tenant, quantidade)).lastrowid
                db.execute("INSERT INTO comando VALUES (?, 'reserva', ?, ?, ?)",
                           (tenant, chave, quantidade, nova))
                if etapa == "A":
                    a_antes_do_commit.set()
                    exigir(liberar_a.wait(10), "Prazo excedido na barreira de A")
                return 201, {"id": nova}  # a saída do contexto faz commit antes de retornar

        class Manipulador(BaseHTTPRequestHandler):
            def do_POST(self):
                if self.path != "/reservas":
                    self.send_error(404)
                    return
                tenant = TENANTS.get(self.headers.get("Authorization"))
                if tenant is None:
                    self.send_error(401)
                    return
                chave = self.headers["Idempotency-Key"]
                corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if type(corpo.get("quantidade")) is not int or corpo["quantidade"] <= 0:
                    self.send_error(400)
                    return
                etapa = self.headers.get("X-Etapa-Do-Ensaio")
                status, resultado = reservar(tenant, chave, corpo["quantidade"], etapa)
                if etapa == "A":
                    # Gancho exclusivo deste servidor de teste: perca a resposta após o commit.
                    self.close_connection = True
                    return
                corpo = json.dumps(resultado).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Manipulador) as servidor:
            thread = threading.Thread(target=servidor.serve_forever, daemon=True)
            thread.start()

            def enviar(conta, quantidade, etapa=None):
                headers = {"Authorization": conta, "Idempotency-Key": "K",
                           "Content-Type": "application/json"}
                if etapa:
                    headers["X-Etapa-Do-Ensaio"] = etapa
                with closing(http.client.HTTPConnection(*servidor.server_address, timeout=15)) as conn:
                    conn.request("POST", "/reservas", json.dumps({"quantidade": quantidade}), headers)
                    resposta = conn.getresponse()
                    return resposta.status, json.loads(resposta.read())

            try:
                with ThreadPoolExecutor(max_workers=2) as grupo:
                    primeira = grupo.submit(enviar, "conta-a", 3, "A")
                    try:
                        exigir(a_antes_do_commit.wait(8), "A não chegou ao commit")
                        segunda = grupo.submit(enviar, "conta-a", 3, "B")
                        exigir(b_observou_bloqueio.wait(8), "SQLite não sinalizou a disputa de B durante A")
                    finally:
                        liberar_a.set()
                    try:
                        primeira.result(timeout=15)
                    except http.client.RemoteDisconnected:
                        pass
                    else:
                        raise RuntimeError("A recebeu resposta mesmo com a perda pós-commit")
                    status, repetida = segunda.result(timeout=15)
                exigir(status == 200, "B não recuperou o comando de A")
                exigir(enviar("conta-a", 3) == (200, repetida), "Replay mudou o resultado")
                exigir(enviar("conta-a", 4)[0] == 409, "Corpo divergente foi aceito")
                status, independente = enviar("conta-b", 3)
                exigir(status == 201 and independente["id"] != repetida["id"], "Escopos colidiram")
                with closing(sqlite3.connect(base)) as db:
                    saldos = db.execute("SELECT tenant, quantidade FROM saldo ORDER BY tenant").fetchall()
                    reservas = db.execute("SELECT tenant, id, quantidade FROM reserva ORDER BY tenant").fetchall()
                    comandos = db.execute("SELECT tenant, reserva_id FROM comando ORDER BY tenant").fetchall()
                exigir(saldos == [("A", 7), ("B", 7)], "Débito incorreto")
                exigir(reservas == [("A", repetida["id"], 3), ("B", independente["id"], 3)],
                       "Reservas divergiram das respostas públicas")
                exigir(comandos == [("A", repetida["id"]), ("B", independente["id"])],
                       "Registro do comando divergiu da reserva")
            finally:
                liberar_a.set()
                servidor.shutdown()
                thread.join(timeout=5)
        print(f"OK Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}. "
              "B observou SQLITE_BUSY. Resposta de A perdida após commit; B e replay 200; conflito 409; segundo tenant 201. "
              "Conexão independente conferiu dois saldos de 7 e uma reserva por tenant.")


if __name__ == "__main__":
    executar()
