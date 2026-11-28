import { ArrowDown, ArrowUp, KeyRound, LogIn, Plus, Trash2, Unlock } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, type ContaClaude, type Perfil } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Janela } from "./Basicos";

function situacao(c: ContaClaude) {
  if (c.bloqueada_ate) {
    const ate = new Date(c.bloqueada_ate);
    const hora = ate.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    const hoje = ate.toDateString() === new Date().toDateString();
    return { texto: hoje ? `No limite até ${hora}` : `No limite até ${ate.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" })} às ${hora}`, classe: "estado-esperando_conta" };
  }
  if (!c.com_login) return { texto: "Sem login", classe: "estado-falhou" };
  return { texto: "Livre", classe: "estado-concluida" };
}

/** Contas do Claude em rodízio: quando a da vez bate no limite, a etapa continua na próxima desta ordem. */
export function ContasDoClaude({ perfil, aoFechar }: { perfil: Perfil; aoFechar: () => void }) {
  const [contas, setContas] = useState<ContaClaude[]>([]);
  const [ordem, setOrdem] = useState<number[]>([]);
  const [nome, setNome] = useState("");
  const [erro, setErro] = useState("");
  const [removendo, setRemovendo] = useState<number | null>(null);  // tarefa 125: a confirmação na própria linha

  const remover = async (id: number) => {
    const { error } = await api.DELETE("/api/contas/{conta_id}", { params: { path: { conta_id: id } } });
    setRemovendo(null);
    setErro(error ? mensagemDeErro(error) : "");
    carregar();
  };

  const carregar = useCallback(async () => {
    const [{ data: lista }, { data: ord }] = await Promise.all([
      api.GET("/api/contas"),
      api.GET("/api/perfis/{perfil_id}/ordem-das-contas", { params: { path: { perfil_id: perfil.id } } }),
    ]);
    setContas(lista ?? []);
    setOrdem(ord?.contas ?? []);
  }, [perfil.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa", "fila"], () => { carregar(); });

  const cadastrar = async (e: React.FormEvent) => {
    e.preventDefault();
    const { error } = await api.POST("/api/contas", { body: { nome } });
    if (error) { setErro(mensagemDeErro(error)); return; }
    setNome(""); setErro(""); carregar();
  };
  const mover = async (i: number, para: number) => {
    const nova = [...ordem];
    [nova[i], nova[para]] = [nova[para], nova[i]];
    setOrdem(nova);
    await api.PUT("/api/perfis/{perfil_id}/ordem-das-contas", { params: { path: { perfil_id: perfil.id } }, body: { contas: nova } });
  };
  const porId = new Map(contas.map((c) => [c.id, c]));

  return (
    <Janela titulo="Contas do Claude" aoFechar={aoFechar} larga>
      <p className="dica">Quando a conta da vez bate no limite, a etapa continua na próxima, na mesma conversa. A ordem abaixo é a de {perfil.nome}.</p>
      <ol className="contas">
        {ordem.map((id, i) => {
          const c = porId.get(id);
          if (!c) return null;
          const s = situacao(c);
          return (
            <li key={id} className="conta">
              <span className="numero numeros">{i + 1}</span>
              <span className="conta-nome"><strong>{c.nome}</strong>{c.email && <small>{c.email}</small>}</span>
              <span className={`estado ${s.classe}`}>{s.texto}</span>
              <span className="acoes-linha visiveis">
                <button className="botao icone mini" title="Subir" disabled={i === 0} onClick={() => mover(i, i - 1)}><ArrowUp size={13} /></button>
                <button className="botao icone mini" title="Descer" disabled={i === ordem.length - 1} onClick={() => mover(i, i + 1)}><ArrowDown size={13} /></button>
                {c.bloqueada_ate && (
                  <button className="botao" title="Use quando souber que o limite já renovou"
                          onClick={async () => { await api.POST("/api/contas/{conta_id}/liberar", { params: { path: { conta_id: c.id } } }); carregar(); }}>
                    <Unlock size={14} /> Liberar
                  </button>
                )}
                <button className="botao" onClick={() => api.POST("/api/contas/{conta_id}/entrar", { params: { path: { conta_id: c.id } } })}
                        title="Abre o terminal nesta conta: digite /login e entre com o e-mail dela">
                  <LogIn size={14} /> Entrar
                </button>
                <button className="botao icone mini" title="Remover esta conta do painel" onClick={() => setRemovendo(c.id)}>
                  <Trash2 size={13} />
                </button>
              </span>
              {removendo === c.id && (
                <div className="aviso-caixa">
                  <span>Remover {c.nome}? Ela sai do rodízio de todos os perfis. O login dela fica guardado no PC: cadastrar de
                    novo com o mesmo nome volta com ele. Se uma etapa estiver usando esta conta agora, ela termina normalmente.</span>
                  <button className="botao" onClick={() => setRemovendo(null)}>Cancelar</button>
                  <button className="botao principal" onClick={() => remover(c.id)}><Trash2 size={14} /> Remover</button>
                </div>
              )}
            </li>
          );
        })}
      </ol>
      {contas.length === 0 && (
        <div className="vazio"><KeyRound size={28} /><span>Nenhuma conta cadastrada. Sem conta, o painel usa o login padrão do Claude Code deste PC.</span></div>
      )}
      <form className="linha" onSubmit={cadastrar}>
        <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Nome da conta (ex.: Wedson 81)" maxLength={40} />
        <button className="botao" disabled={!nome.trim()}><Plus size={14} /> Cadastrar conta</button>
      </form>
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>
    </Janela>
  );
}
