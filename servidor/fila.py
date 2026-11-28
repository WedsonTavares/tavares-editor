"""Fila única (decisão Q11): um trabalho por vez para todos os perfis, porque a placa de vídeo é uma só.

Ao abrir o painel, a fila começa pausada e o que ficou "rodando" volta para a fila.

Tarefa 114 (pedido do Wedson em 14/11: "cliquei em retomar lá na Edilaine e começou a rodar o Chile [...] não pode
interferir uma conta na outra"): cada perfil pausa e retoma o que é dele. O Retomar de um perfil solta só os itens dele;
o dos outros continua esperando o Retomar de cada um. A placa continua uma só: um trabalho por vez. O pausar e o retomar
sem perfil (o painel fechando, a atualização, e o Retomar de antes) valem para todos.
Tarefa 124 (pedido do Wedson em 27/11: "quando eu pausar, pause, quando eu pedir para retomar, retome. Naquele que eu tô
pedindo para fazer"): o Retomar com um vídeo roda só aquele vídeo (e as próximas etapas dele); as etapas dos outros vídeos
do perfil esperam o Retomar de cada um. O Retomar sem vídeo solta tudo, como antes. O Pausar não muda: a etapa que está
rodando termina, e nada mais começa sozinho.
Regras para não travar: a linha da fila nunca mexe no banco segurando a própria trava, toda passagem de
estado confere o estado anterior (dois cliques não viram dois itens), e erro nenhum mata a fila.
"""
import sys
import threading
import time
import traceback
from datetime import datetime
from typing import Callable

from servidor.banco import Banco
from servidor.eventos import Eventos

OCIOSO_A_CADA_S = 2.0


class Fila:
    def __init__(self, banco: Banco, eventos: Eventos, executar: Callable[[dict, Callable[[], bool]], bool],
                 ao_fechar: Callable[[], None] = lambda: None, ao_ocioso: Callable[[], None] = lambda: None,
                 manter_acordado: Callable[[bool], None] = lambda _: None):
        self.banco = banco
        self.eventos = eventos
        self._executar = executar
        self._ao_fechar = ao_fechar  # interrompe o que estiver rodando (nada fica rodando com o painel fechado)
        self._ao_ocioso = ao_ocioso  # sem nada para rodar: confere se alguma conta do Claude liberou
        self._acordar = threading.Event()
        self._manter_acordado = manter_acordado  # o PC não suspende enquanto a fila trabalha
        self._acordado = False
        self._parar = False
        self._linha: threading.Thread | None = None

    # -------------------------------------------------------------- ciclo
    def abrir(self) -> None:
        with self.banco.conexao() as con:
            con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada', '1')")
            con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada_padrao', '1')")  # tarefa 114
            con.execute("DELETE FROM ajuste WHERE chave LIKE 'fila_pausada:%'")
            con.execute("DELETE FROM ajuste WHERE chave LIKE 'fila_so_video:%'")  # tarefa 124: o painel abre do zero
            con.execute("UPDATE item_fila SET estado = 'na_fila' WHERE estado = 'rodando'")
            con.execute("UPDATE etapa SET estado = 'na_fila' WHERE estado = 'rodando'")
        self._parar = False
        self._linha = threading.Thread(target=self._laco, name="fila", daemon=True)
        self._linha.start()

    def fechar(self) -> None:
        if self._parar:
            return
        self._parar = True
        self._acordar.set()
        self._ao_fechar()

    # -------------------------------------------------------------- comandos
    @property
    def pausada(self) -> bool:
        with self.banco.conexao() as con:
            linha = con.execute("SELECT valor FROM ajuste WHERE chave = 'fila_pausada'").fetchone()
        return linha is None or linha["valor"] == "1"

    def pausada_do(self, perfil_id: int) -> bool:
        """Tarefa 114: se a fila deste perfil está parada (a de todos parada, ou a dele)."""
        with self.banco.conexao() as con:
            return self._parado(con, perfil_id)

    @staticmethod
    def _parado(con, perfil_id: int) -> bool:
        def valor(chave):
            linha = con.execute("SELECT valor FROM ajuste WHERE chave = ?", (chave,)).fetchone()
            return linha["valor"] if linha else None
        if valor("fila_pausada") in (None, "1"):
            return True
        proprio = valor(f"fila_pausada:{perfil_id}")
        return (proprio if proprio is not None else valor("fila_pausada_padrao") or "0") == "1"

    def so_video(self, perfil_id: int) -> int | None:
        """Tarefa 124: o vídeo que o Retomar deste perfil soltou sozinho (None: todos os vídeos do perfil)."""
        with self.banco.conexao() as con:
            return self._so_video(con, perfil_id)

    @staticmethod
    def _so_video(con, perfil_id: int) -> int | None:
        linha = con.execute("SELECT valor FROM ajuste WHERE chave = ?", (f"fila_so_video:{perfil_id}",)).fetchone()
        return int(linha["valor"]) if linha else None

    def _marcar_pausa(self, pausada: bool, perfil_id: int | None = None, video_id: int | None = None) -> None:
        with self.banco.conexao() as con:
            if perfil_id is not None:  # tarefa 114: só a do perfil (retomar também solta a de todos, que abre parada)
                con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES (?, ?)",
                            (f"fila_pausada:{perfil_id}", "1" if pausada else "0"))
                if not pausada:
                    con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada', '0')")
                    if video_id is not None:  # tarefa 124: só este vídeo; os outros do perfil esperam
                        con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES (?, ?)",
                                    (f"fila_so_video:{perfil_id}", str(video_id)))
                    else:
                        con.execute("DELETE FROM ajuste WHERE chave = ?", (f"fila_so_video:{perfil_id}",))
            else:
                con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada', ?)", ("1" if pausada else "0",))
                if not pausada:  # o Retomar de todos (o de antes): ninguém fica para trás
                    con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('fila_pausada_padrao', '0')")
                    con.execute("DELETE FROM ajuste WHERE chave LIKE 'fila_pausada:%'")
                    con.execute("DELETE FROM ajuste WHERE chave LIKE 'fila_so_video:%'")
            aviso = {"pausada": pausada, **({"perfil_id": perfil_id} if perfil_id is not None else {}),
                     **({"video_id": video_id} if video_id is not None and not pausada else {})}
            con.depois_de_gravar.append(lambda: self.eventos.publicar("fila", aviso))
            con.depois_de_gravar.append(self._acordar.set)

    def pausar(self, perfil_id: int | None = None) -> None:
        self._marcar_pausa(True, perfil_id)

    def etapa_rodando(self) -> str | None:
        """O nome da etapa que a fila está rodando agora, se houver."""
        with self.banco.conexao() as con:
            linha = con.execute("SELECT e.nome FROM item_fila i JOIN etapa e ON e.id = i.etapa_id WHERE i.estado = 'rodando'").fetchone()
        return linha["nome"] if linha else None

    def retomar(self, perfil_id: int | None = None, video_id: int | None = None) -> None:
        """Com o vídeo (tarefa 124), roda só ele; pede o perfil dele (quem chama acha)."""
        self._marcar_pausa(False, perfil_id, video_id)

    def enfileirar(self, con, perfil_id: int, etapa_id: int, log: str) -> int:
        """Grava o item na transação de quem chama; a fila só acorda depois que ela for gravada."""
        cur = con.execute("INSERT INTO item_fila (perfil_id, etapa_id, estado, log) VALUES (?, ?, 'na_fila', ?)",
                          (perfil_id, etapa_id, log))
        item = cur.lastrowid
        con.depois_de_gravar.append(lambda: self.eventos.publicar("fila", {"item": item, "estado": "na_fila"}))
        con.depois_de_gravar.append(self._acordar.set)
        return item

    def remover(self, con, item_id: int) -> bool:
        """Tira da fila só se ainda não começou (confere o estado na mesma gravação)."""
        cur = con.execute("UPDATE item_fila SET estado = 'removido' WHERE id = ? AND estado = 'na_fila'", (item_id,))
        if cur.rowcount:
            con.depois_de_gravar.append(lambda: self.eventos.publicar("fila", {"item": item_id, "estado": "removido"}))
        return bool(cur.rowcount)

    def tirar_da_linha(self, con, item_id: int) -> bool:
        """Tira da linha do tempo um bloco que já terminou (concluído ou com falha); o que roda não sai."""
        cur = con.execute("UPDATE item_fila SET estado = 'removido' WHERE id = ? AND estado IN ('concluido', 'falhou')",
                          (item_id,))
        if cur.rowcount:
            con.depois_de_gravar.append(lambda: self.eventos.publicar("fila", {"item": item_id, "estado": "removido"}))
        return bool(cur.rowcount)

    # -------------------------------------------------------------- trabalho
    def _proximo(self) -> dict | None:
        with self.banco.conexao() as con:
            for linha in con.execute("SELECT i.*, e.alvo_tipo, e.alvo_id FROM item_fila i JOIN etapa e ON e.id = i.etapa_id"
                                     " WHERE i.estado = 'na_fila' ORDER BY i.id").fetchall():
                if self._parado(con, linha["perfil_id"]):  # tarefa 114: o perfil parado espera o Retomar dele
                    continue
                so = self._so_video(con, linha["perfil_id"])
                if so is not None and (linha["alvo_tipo"], linha["alvo_id"]) != ("video", so):
                    continue  # tarefa 124: o perfil está rodando só um vídeo; este espera o Retomar dele
                if con.execute("UPDATE item_fila SET estado = 'rodando' WHERE id = ? AND estado = 'na_fila'",
                               (linha["id"],)).rowcount:
                    return dict(linha)
        return None

    def _terminar(self, item: dict, ok: bool) -> None:
        estado = "concluido" if ok else "falhou"
        with self.banco.conexao() as con:
            con.execute("UPDATE item_fila SET estado = ?, terminado_em = ? WHERE id = ? AND estado = 'rodando'",
                        (estado, datetime.now().isoformat(timespec="seconds"), item["id"]))
            con.depois_de_gravar.append(lambda: self.eventos.publicar("fila", {"item": item["id"], "estado": estado}))

    def _pc_acordado(self, ligado: bool) -> None:
        """Chamado sempre da linha da fila (no Windows, o pedido vale para a linha que o fez)."""
        if ligado != self._acordado:
            self._acordado = ligado
            self._manter_acordado(ligado)

    def _laco(self) -> None:
        try:
            self._trabalhar()
        finally:
            self._pc_acordado(False)  # painel fechando: o PC volta a poder suspender

    def _trabalhar(self) -> None:
        ultimo_ocioso = 0.0
        while not self._parar:
            try:
                item = None if self.pausada else self._proximo()
                if item is None:
                    self._pc_acordado(False)
                    if not self.pausada and time.monotonic() - ultimo_ocioso > OCIOSO_A_CADA_S:
                        ultimo_ocioso = time.monotonic()
                        self._ao_ocioso()
                    self._acordar.wait(0.5)
                    self._acordar.clear()
                    continue
                self._pc_acordado(True)
                self.eventos.publicar("fila", {"item": item["id"], "estado": "rodando"})
                ok = self._executar(item, lambda: self._parar)
                if self._parar:
                    return  # painel fechando: o item volta para a fila na próxima abertura
                self._terminar(item, ok)
            except Exception:  # noqa: BLE001 -- a fila não pode morrer: registra e segue
                traceback.print_exc(file=sys.stderr)
                time.sleep(1)
