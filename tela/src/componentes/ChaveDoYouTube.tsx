import { ExternalLink, KeyRound, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, type SituacaoDoYouTube } from "../api/cliente";
import { Janela } from "./Basicos";

const PASSOS: { link: string; texto: string; tela: string }[] = [
  {
    link: "https://console.cloud.google.com/projectcreate",
    texto: "Crie um projeto chamado Tavares Editor e clique em Criar. É de graça e não pede cartão. Se for a primeira vez no Google Cloud, ele pede para aceitar os termos: aceite.",
    tela: "A página \"Novo projeto\", com o campo \"Nome do projeto\".",
  },
  {
    link: "https://console.cloud.google.com/apis/library/youtube.googleapis.com",
    texto: "Confira, no alto à esquerda, que o projeto escolhido é o Tavares Editor e clique em Ativar.",
    tela: "\"YouTube Data API v3\" com o botão Ativar. Depois de clicar, a página da API fica com \"API ativada\".",
  },
  {
    link: "https://console.cloud.google.com/apis/credentials",
    texto: "Confira de novo o projeto Tavares Editor no alto. Clique em \"+ Criar credenciais\" e depois em \"Chave de API\". Copie a chave.",
    tela: "Uma janela com a chave criada, um texto que começa com AIza.",
  },
  {
    link: "https://console.cloud.google.com/apis/credentials",
    texto: "Recomendado: clique no nome da chave, em \"Restrições de API\" escolha \"Restringir chave\", marque \"YouTube Data API v3\" e clique em Salvar. Assim a chave só serve para o YouTube.",
    tela: "A página \"Editar chave de API\", com a seção \"Restrições de API\".",
  },
];

/** A chave da YouTube Data API do perfil, com o passo a passo para criar no Google Cloud. */
export function ChaveDoYouTube({ perfilId, aoFechar }: { perfilId: number; aoFechar: () => void }) {
  const [situacao, setSituacao] = useState<SituacaoDoYouTube | null>(null);
  const [chave, setChave] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

  const ver = useCallback(async () => {
    const { data } = await api.GET("/api/perfis/{perfil_id}/youtube", { params: { path: { perfil_id: perfilId } } });
    if (data) setSituacao(data);
  }, [perfilId]);
  useEffect(() => { ver(); }, [ver]);

  const guardar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    const { data, error } = await api.PUT("/api/perfis/{perfil_id}/youtube", { params: { path: { perfil_id: perfilId } }, body: { chave } });
    setEnviando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setErro(""); setChave(""); setSituacao(data);
  };
  const apagar = async () => {
    const { data } = await api.DELETE("/api/perfis/{perfil_id}/youtube", { params: { path: { perfil_id: perfilId } } });
    if (data) setSituacao(data);
  };

  return (
    <Janela titulo="Chave do YouTube" aoFechar={aoFechar} larga>
      <p className="dica">Com a chave, o painel lê views, curtidas e comentários dos seus vídeos e, depois, a mineração de canais. Ela é grátis, fica só neste PC e serve para todos os seus canais.</p>
      {situacao?.tem_chave ? (
        <div className="linha">
          <span><KeyRound size={14} /> Chave guardada: <code>{situacao.chave}</code></span>
          <button className="botao" onClick={apagar}><Trash2 size={14} /> Apagar a chave</button>
        </div>
      ) : (
        <ol className="passos">
          {PASSOS.map((p, i) => (
            <li key={i}>
              <a href={p.link} target="_blank" rel="noreferrer"><ExternalLink size={13} /> {p.link.replace("https://", "")}</a>
              <span>{p.texto}</span>
              <small>O que aparece: {p.tela}</small>
            </li>
          ))}
          <li><span>Cole a chave abaixo e clique em Guardar. O painel confere a chave com o Google antes de guardar.</span></li>
        </ol>
      )}
      <form className="linha" onSubmit={guardar}>
        <input className="entrada" value={chave} onChange={(e) => setChave(e.target.value)} placeholder="AIza..." autoComplete="off" spellCheck={false} />
        <button className="botao principal" disabled={enviando || !chave.trim()}>{enviando ? "Conferindo…" : situacao?.tem_chave ? "Trocar a chave" : "Guardar"}</button>
      </form>
      {erro && <p className="erro-texto">{erro}</p>}
      {situacao && <p className="dica">Cota de hoje: {situacao.cota.usado.toLocaleString("pt-BR")} de {situacao.cota.limite.toLocaleString("pt-BR")} unidades. Zera às {new Date(situacao.cota.zera_em).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}.</p>}
      <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>
    </Janela>
  );
}
