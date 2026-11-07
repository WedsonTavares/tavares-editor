import { Clapperboard, FolderOpen, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { api, mensagemDeErro, type Perfil } from "../api/cliente";
import { inicial } from "./BarraSuperior";

type Props = { aoEscolher: (p: Perfil) => void };

export function QuemEstaUsando({ aoEscolher }: Props) {
  const [perfis, setPerfis] = useState<Perfil[] | null>(null);
  const [criando, setCriando] = useState(false);
  const [erro, setErro] = useState("");

  useEffect(() => {
    api.GET("/api/perfis").then(({ data, error }) => {
      if (error) setErro(mensagemDeErro(error));
      else setPerfis(data ?? []);
    });
  }, []);

  const semPerfis = perfis !== null && perfis.length === 0;

  return (
    <main className="entrada-painel">
      <div className="cartao-entrada">
        <div className="marca">
          <span className="marca-icone" aria-hidden><Clapperboard size={14} strokeWidth={2.4} /></span>
          Tavares Editor
        </div>
        <h1>{semPerfis ? "Crie o primeiro perfil" : "Quem está usando?"}</h1>
        {erro && <p className="erro-texto">{erro}</p>}
        {perfis && !semPerfis && (
          <div className="perfis">
            {perfis.map((p) => (
              <button key={p.id} className="perfil-cartao" onClick={() => aoEscolher(p)}>
                <span className="avatar grande" aria-hidden>{inicial(p.nome)}</span>
                <strong>{p.nome}</strong>
                <small title={p.pasta_estudio}>{p.pasta_estudio}</small>
              </button>
            ))}
            {!criando && (
              <button className="perfil-cartao novo" onClick={() => setCriando(true)}>
                <span className="avatar grande" aria-hidden><Plus size={22} /></span>
                Novo perfil
              </button>
            )}
          </div>
        )}
        {(criando || semPerfis) && (
          <NovoPerfil aoCriar={aoEscolher} aoCancelar={semPerfis ? undefined : () => setCriando(false)} />
        )}
      </div>
    </main>
  );
}

type PropsNovo = { aoCriar: (p: Perfil) => void; aoCancelar?: () => void };

function NovoPerfil({ aoCriar, aoCancelar }: PropsNovo) {
  const [nome, setNome] = useState("");
  const [pasta, setPasta] = useState("");
  const [pastaEscolhida, setPastaEscolhida] = useState(false);
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  // Enquanto a pasta não foi escolhida à mão, ela acompanha o nome (sugestão na Área de Trabalho).
  useEffect(() => {
    if (pastaEscolhida) return;
    const id = window.setTimeout(async () => {
      const { data } = await api.GET("/api/perfis/sugestao-de-pasta", { params: { query: { nome: nome || "Meu perfil" } } });
      if (data?.pasta) setPasta(data.pasta);
    }, 250);
    return () => window.clearTimeout(id);
  }, [nome, pastaEscolhida]);

  const escolherPasta = async () => {
    const { data } = await api.POST("/api/sistema/escolher-pasta", { body: { sugestao: pasta || null } });
    if (data?.pasta) {
      setPasta(data.pasta);
      setPastaEscolhida(true);
    }
  };

  const criar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    setErro("");
    const { data, error } = await api.POST("/api/perfis", { body: { nome, pasta_estudio: pasta } });
    setEnviando(false);
    if (error || !data) setErro(mensagemDeErro(error));
    else aoCriar(data);
  };

  return (
    <form className="formulario" onSubmit={criar}>
      <h2>Novo perfil</h2>
      <label className="campo">
        <span>Nome</span>
        <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Ex.: Wedson" autoFocus maxLength={60} />
      </label>
      <label className="campo">
        <span>Pasta do estúdio (onde ficam os nichos, canais e vídeos)</span>
        <div className="linha">
          <input className="entrada" value={pasta} onChange={(e) => { setPasta(e.target.value); setPastaEscolhida(true); }} />
          <button type="button" className="botao" onClick={escolherPasta}>
            <FolderOpen size={14} /> Escolher pasta
          </button>
        </div>
      </label>
      <p className="dica">A pasta é criada se ainda não existir. Nada do painel é gravado dentro dela além dos seus vídeos.</p>
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        {aoCancelar && <button type="button" className="botao" onClick={aoCancelar}>Cancelar</button>}
        <button type="submit" className="botao principal" disabled={enviando || !nome.trim() || !pasta}>Criar perfil</button>
      </div>
    </form>
  );
}
