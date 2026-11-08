import { ExternalLink, KeyRound, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, type SituacaoDoYouTube } from "../api/cliente";
import { Janela } from "./Basicos";

const CRIAR_PROJETO = "https://console.cloud.google.com/projectcreate";
const ATIVAR_API = "https://console.cloud.google.com/apis/library/youtube.googleapis.com";
const CREDENCIAIS = "https://console.cloud.google.com/apis/credentials";

/** Um clique por linha, cada um com o link direto e o que deve aparecer na tela. */
const PASSOS: { link: string; texto: string; tela: string }[] = [
  { link: CRIAR_PROJETO, texto: "Em \"Nome do projeto\", escreva Tavares Editor.",
    tela: "A página \"Novo projeto\". Se for a primeira vez no Google Cloud, antes aparecem os termos: aceite (é de graça e não pede cartão)." },
  { link: CRIAR_PROJETO, texto: "Clique em Criar.", tela: "Um aviso de que o projeto Tavares Editor foi criado." },
  { link: ATIVAR_API, texto: "Confira, no alto à esquerda, que o projeto escolhido é o Tavares Editor.",
    tela: "A página \"YouTube Data API v3\", com o nome do projeto no alto." },
  { link: ATIVAR_API, texto: "Clique em Ativar.", tela: "A página da API com \"API ativada\"." },
  { link: CREDENCIAIS, texto: "Clique em \"+ Criar credenciais\".", tela: "Um menu com \"Chave de API\" e outras opções." },
  { link: CREDENCIAIS, texto: "Clique em \"Chave de API\".", tela: "Uma janela com a chave criada, um texto que começa com AIza." },
  { link: CREDENCIAIS, texto: "Clique no botão de copiar ao lado da chave.", tela: "A chave copiada (o botão muda por um instante)." },
  { link: CREDENCIAIS, texto: "Recomendado: clique no nome da chave nova (\"Chave de API 1\").", tela: "A página \"Editar chave de API\"." },
  { link: CREDENCIAIS, texto: "Em \"Restrições de API\", clique em \"Restringir chave\".", tela: "Uma lista para escolher as APIs." },
  { link: CREDENCIAIS, texto: "Marque \"YouTube Data API v3\" na lista.", tela: "A API marcada na lista." },
  { link: CREDENCIAIS, texto: "Clique em Salvar.", tela: "Um aviso de que a chave foi salva. Agora ela só serve para o YouTube." },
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
      <form className="linha" onSubmit={guardar}>
        <input className="entrada" value={chave} onChange={(e) => setChave(e.target.value)} placeholder="AIza..." autoComplete="off" spellCheck={false} />
        <button className="botao principal" disabled={enviando || !chave.trim()}>{enviando ? "Conferindo…" : situacao?.tem_chave ? "Trocar a chave" : "Guardar"}</button>
      </form>
      {erro && <p className="erro-texto">{erro}</p>}
      {situacao?.tem_chave ? (
        <div className="linha">
          <span><KeyRound size={14} /> Chave guardada: <code>{situacao.chave}</code></span>
          <button className="botao" onClick={apagar}><Trash2 size={14} /> Apagar a chave</button>
        </div>
      ) : (
        <>
        <p className="dica">Ainda não tem a chave? Siga os passos abaixo, um clique por linha, e cole a chave no campo acima.</p>
        <ol className="passos">
          {PASSOS.map((p, i) => (
            <li key={i}>
              <a href={p.link} target="_blank" rel="noreferrer"><ExternalLink size={13} /> {p.link.replace("https://", "")}</a>
              <span>{p.texto}</span>
              <small>O que aparece: {p.tela}</small>
            </li>
          ))}
          <li><span>Cole a chave no campo lá em cima e clique em Guardar.</span><small>O que aparece: "Chave guardada" com o começo e o fim da chave. O painel confere a chave com o Google antes de guardar.</small></li>
        </ol>
        </>
      )}
      {situacao && <p className="dica">Cota de hoje: {situacao.cota.usado.toLocaleString("pt-BR")} de {situacao.cota.limite.toLocaleString("pt-BR")} unidades. Zera às {new Date(situacao.cota.zera_em).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}.</p>}
      <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>
    </Janela>
  );
}
