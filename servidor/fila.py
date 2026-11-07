"""Fila única (decisão Q11): um trabalho por vez para todos os perfis, porque a placa de vídeo é uma só.

Ao abrir o painel, a fila começa pausada e o que ficou "rodando" volta para a fila.
"""
import threading
from datetime import datetime
from typing import Callable

from servidor.banco import Banco
from servidor.eventos import Eventos


class Fila:
    def __init__(self, banco: Banco, eventos: Eventos, executar: Callable[[dict, Callable[[], bool]], bool],
                 ao_fechar: Callable[[], None] = lambda: None, ao_ocioso: Callable[[], None] = lambda: None):
        self.banco = banco
        self.eventos = eventos
        self._executar = executar
        self._ao_fechar = ao_fechar  # interrompe o que estiver rodando (nada fica rodando com o painel fechado)
        self._ao_ocioso = ao_ocioso  # sem nada para rodar: confere se alguma conta do Claude liberou
        self._cond = threading.Condition()
        self._parar = False
        self._linha: threading.Thread | None = None

    # -------------------------------------------------------------- ciclo
    def abrir(self) -> None:
        with self.banco.conexao() as con:
            con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada', '1')")
            con.execute("UPDATE item_fila SET estado = 'na_fila' WHERE estado = 'rodando'")
            con.execute("UPDATE etapa SET estado = 'na_fila' WHERE estado = 'rodando'")
        self._parar = False
        self._linha = threading.Thread(target=self._laco, name="fila", daemon=True)
        self._linha.start()

    def fechar(self) -> None:
        with self._cond:
            self._parar = True
            self._cond.notify_all()
        self._ao_fechar()

    # -------------------------------------------------------------- comandos
    @property
    def pausada(self) -> bool:
        with self.banco.conexao() as con:
            linha = con.execute("SELECT valor FROM ajuste WHERE chave = 'fila_pausada'").fetchone()
        return linha is None or linha["valor"] == "1"

    def _marcar_pausa(self, pausada: bool) -> None:
        with self.banco.conexao() as con:
            con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada', ?)", ("1" if pausada else "0",))
        self.eventos.publicar("fila", {"pausada": pausada})
        with self._cond:
            self._cond.notify_all()

    def pausar(self) -> None:
        self._marcar_pausa(True)

    def retomar(self) -> None:
        self._marcar_pausa(False)

    def enfileirar(self, con, perfil_id: int, etapa_id: int, log: str) -> int:
        cur = con.execute("INSERT INTO item_fila (perfil_id, etapa_id, estado, log) VALUES (?, ?, 'na_fila', ?)",
                          (perfil_id, etapa_id, log))
        self.eventos.publicar("fila", {"item": cur.lastrowid, "estado": "na_fila"})
        with self._cond:
            self._cond.notify_all()
        return cur.lastrowid

    # -------------------------------------------------------------- trabalho
    def _proximo(self) -> dict | None:
        with self.banco.conexao() as con:
            linha = con.execute("SELECT * FROM item_fila WHERE estado = 'na_fila' ORDER BY id LIMIT 1").fetchone()
            if linha:
                con.execute("UPDATE item_fila SET estado = 'rodando' WHERE id = ?", (linha["id"],))
        return dict(linha) if linha else None

    def _laco(self) -> None:
        while True:
            with self._cond:
                if self._parar:
                    return
                item = None if self.pausada else self._proximo()
                if item is None:
                    self._cond.wait(0.5)
            if item is None:
                if not self.pausada:
                    try:
                        self._ao_ocioso()
                    except Exception:  # noqa: BLE001 -- o laço da fila não pode morrer
                        pass
                continue
            self.eventos.publicar("fila", {"item": item["id"], "estado": "rodando"})
            ok = self._executar(item, lambda: self._parar)
            if self._parar:
                return  # painel fechando: o item volta para a fila na próxima abertura
            estado = "concluido" if ok else "falhou"
            with self.banco.conexao() as con:
                con.execute("UPDATE item_fila SET estado = ?, terminado_em = ? WHERE id = ?",
                            (estado, datetime.now().isoformat(timespec="seconds"), item["id"]))
            self.eventos.publicar("fila", {"item": item["id"], "estado": estado})
