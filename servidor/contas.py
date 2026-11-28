"""Contas do Claude em rodízio (decisões Q31 a Q34), no espírito do contas.py do Wedson no Linux.

Cada conta tem o login numa pasta própria (CLAUDE_CONFIG_DIR) dentro da pasta de dados. A pasta de conversas
(projects/) de todas aponta para um lugar só, para uma conta continuar a sessão que outra começou.
Quando a conta bate no limite, fica bloqueada até o horário que o Claude informou (sem horário, 5 horas).
"""
import json
import os
import platform
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from servidor.nomes import nome_de_pasta

JANELA_PADRAO = timedelta(hours=5)


@dataclass
class Conta:
    id: int
    nome: str
    pasta: Path
    bloqueada_ate: datetime | None


def quando(momento: datetime) -> str:
    """"às 15:00" hoje; "em 09/11 às 07:00" em outro dia (o limite semanal renova dias depois)."""
    return f"às {momento:%H:%M}" if momento.date() == datetime.now().date() else f"em {momento:%d/%m} às {momento:%H:%M}"


class SemContaComLogin(Exception):
    mensagem = 'Nenhuma conta do Claude tem login. Abra "Contas do Claude" e clique em Entrar.'


PADRAO = "login padrão"  # sem conta cadastrada, o painel usa o login do Claude Code deste PC


class SemContaLivre(Exception):
    def __init__(self, libera_em: datetime | None, nome: str | None):
        super().__init__("todas as contas no limite")
        self.libera_em, self.nome = libera_em, nome

    @property
    def mensagem(self) -> str:
        if self.nome == PADRAO:
            quando_libera = f" (libera {quando(self.libera_em)})" if self.libera_em else ""
            return (f"O Claude deste PC bateu no limite de uso{quando_libera}. A etapa continua sozinha quando liberar. Para não "
                    "esperar, cadastre as suas outras contas em Configurações > Contas do Claude e clique em Entrar em cada uma.")
        if self.libera_em:
            return f"Todas as contas do Claude estão no limite. A primeira libera {quando(self.libera_em)} (conta {self.nome})."
        return "Todas as contas do Claude estão no limite."


def _ligar_pasta(link: Path, alvo: Path) -> None:
    """projects/ e skills/ de cada conta apontam para a pasta compartilhada (junção no Windows, atalho no Linux)."""
    if link.exists() or link.is_symlink():
        return
    if platform.system() == "Windows":
        import _winapi
        _winapi.CreateJunction(str(alvo), str(link))  # não precisa de administrador
    else:
        os.symlink(alvo, link, target_is_directory=True)


def situacao_do_login(pasta: Path) -> tuple[bool, str | None]:
    """Se a conta já fez login e com qual e-mail. Nunca lê nem devolve o token."""
    if (pasta / ".credentials.json").exists():
        email = None
        cfg = pasta / ".claude.json"
        if cfg.exists():
            try:
                email = (json.loads(cfg.read_text(encoding="utf-8")).get("oauthAccount") or {}).get("emailAddress")
            except ValueError:
                pass
        return True, email
    return False, None


class Contas:
    def __init__(self, banco, pasta_dados: Path, pasta_skills: Path | None = None):
        self.banco = banco
        self.raiz = pasta_dados / "contas"
        self.conversas = self.raiz / "_conversas" / "projects"
        self.skills = pasta_skills  # as skills do painel (fabrica-videos-dark, humanizer, mattpocock)

    def _ligar(self, pasta: Path) -> None:
        from servidor import protecao
        self.conversas.mkdir(parents=True, exist_ok=True)
        _ligar_pasta(pasta / "projects", self.conversas)
        if self.skills is not None and self.skills.is_dir():
            _ligar_pasta(pasta / "skills", self.skills.resolve())
        protecao.gravar_instrucoes(pasta, self.raiz.parent)  # tarefa 49: as regras do painel em toda sessão desta conta

    def ligar_pastas(self) -> None:
        """Ao abrir o painel: toda conta cadastrada enxerga as conversas e as skills."""
        for conta in self.todas():
            if conta.pasta.is_dir():
                self._ligar(conta.pasta)

    def cadastrar(self, nome: str) -> Conta:
        pasta = self.raiz / nome_de_pasta(nome)
        pasta.mkdir(parents=True, exist_ok=True)
        self._ligar(pasta)
        with self.banco.conexao() as con:
            ordem = con.execute("SELECT COALESCE(MAX(ordem), 0) + 1 FROM conta_claude").fetchone()[0]
            cur = con.execute("INSERT INTO conta_claude (nome, pasta, ordem) VALUES (?, ?, ?)", (nome, str(pasta), ordem))
        return Conta(cur.lastrowid, nome, pasta, None)

    def todas(self) -> list[Conta]:
        with self.banco.conexao() as con:
            linhas = con.execute("SELECT * FROM conta_claude ORDER BY ordem").fetchall()
        return [self._conta(l) for l in linhas]

    @staticmethod
    def _conta(l) -> Conta:
        ate = datetime.fromisoformat(l["bloqueada_ate"]) if l["bloqueada_ate"] else None
        return Conta(l["id"], l["nome"], Path(l["pasta"]), ate)

    def ordem(self, perfil_id: int) -> list[Conta]:
        """A ordem do perfil; contas que ele ainda não ordenou vêm depois, na ordem de cadastro."""
        with self.banco.conexao() as con:
            pos = {l["conta_id"]: l["posicao"] for l in con.execute(
                "SELECT conta_id, posicao FROM ordem_conta WHERE perfil_id = ?", (perfil_id,))}
        return sorted(self.todas(), key=lambda c: (pos.get(c.id, 10_000), c.id))

    def definir_ordem(self, perfil_id: int, ids: list[int]) -> None:
        with self.banco.conexao() as con:
            con.execute("DELETE FROM ordem_conta WHERE perfil_id = ?", (perfil_id,))
            con.executemany("INSERT INTO ordem_conta (perfil_id, conta_id, posicao) VALUES (?, ?, ?)",
                            [(perfil_id, cid, i) for i, cid in enumerate(ids)])

    def _padrao_bloqueado_ate(self) -> datetime | None:
        with self.banco.conexao() as con:
            linha = con.execute("SELECT valor FROM ajuste WHERE chave = 'claude_padrao_bloqueado_ate'").fetchone()
        return datetime.fromisoformat(linha["valor"]) if linha and linha["valor"] else None

    def bloquear_padrao(self, ate: datetime | None) -> datetime:
        """O login padrão (sem conta cadastrada) bateu no limite: espera até o horário que o Claude informou."""
        if ate is None or ate <= datetime.now():
            ate = datetime.now() + JANELA_PADRAO
        with self.banco.conexao() as con:
            con.execute("INSERT OR REPLACE INTO ajuste (chave, valor) VALUES ('claude_padrao_bloqueado_ate', ?)",
                        (ate.isoformat(timespec="seconds"),))
        return ate

    def escolher(self, perfil_id: int, agora: datetime | None = None) -> Conta | None:
        """A primeira conta livre da ordem do perfil. Sem conta cadastrada, None (usa o login padrão do Claude), a não ser
        que o login padrão esteja no limite."""
        agora = agora or datetime.now()
        cadastradas = self.ordem(perfil_id)
        if not cadastradas:
            if (ate := self._padrao_bloqueado_ate()) and ate > agora:
                raise SemContaLivre(ate, PADRAO)
            return None
        contas = [c for c in cadastradas if situacao_do_login(c.pasta)[0]]  # conta sem login só faria a etapa falhar
        if not contas:
            raise SemContaComLogin()
        for c in contas:
            if c.bloqueada_ate is None or c.bloqueada_ate <= agora:
                return c
        primeira = min(contas, key=lambda c: c.bloqueada_ate)
        raise SemContaLivre(primeira.bloqueada_ate, primeira.nome)

    def bloquear(self, conta_id: int, ate: datetime | None, mensagem: str) -> datetime:
        if ate is None or ate <= datetime.now():  # sem horário, ou um horário que já passou: a janela padrão
            ate = datetime.now() + JANELA_PADRAO
        with self.banco.conexao() as con:
            con.execute("UPDATE conta_claude SET bloqueada_ate = ?, ultimo_aviso = ? WHERE id = ?",
                        (ate.isoformat(timespec="seconds"), mensagem[:300], conta_id))
        return ate

    def remover(self, conta_id: int) -> None:
        """Tarefa 125 (pedido do Wedson em 27/11: "a opção de remover [...] as que tiver inativa"): a conta sai do rodízio e
        da ordem de todos os perfis. A pasta do login fica no PC: ela aponta para as conversas e as skills de todas as
        contas (projects/ e skills/), e apagar poderia levar junto o que é das outras. Cadastrar de novo com o mesmo nome
        volta com o login. A etapa que estiver rodando nela termina normalmente."""
        with self.banco.conexao() as con:
            con.execute("DELETE FROM ordem_conta WHERE conta_id = ?", (conta_id,))
            con.execute("DELETE FROM conta_claude WHERE id = ?", (conta_id,))

    def liberar(self, conta_id: int) -> None:
        with self.banco.conexao() as con:
            con.execute("UPDATE conta_claude SET bloqueada_ate = NULL WHERE id = ?", (conta_id,))

    def alguma_livre(self, agora: datetime | None = None) -> bool:
        agora = agora or datetime.now()
        if not self.todas():  # só o login padrão: livre quando o limite dele passar
            ate = self._padrao_bloqueado_ate()
            return ate is None or ate <= agora
        return any((c.bloqueada_ate is None or c.bloqueada_ate <= agora) and situacao_do_login(c.pasta)[0]
                   for c in self.todas())
