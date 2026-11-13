import { Check, ClipboardCopy, ExternalLink, Package } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, urlDeMidia, type PacoteDePublicacao as Pacote, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";


function Campo({ nome, valor, varias = false }: { nome: string; valor: string; varias?: boolean }) {
  const [copiado, setCopiado] = useState(false);
  const copiar = async () => {
    await navigator.clipboard.writeText(valor);
    setCopiado(true);
    window.setTimeout(() => setCopiado(false), 1500);
  };
  return (
    <div className="campo-pacote">
      <div className="campo-topo">
        <span className="rotulo">{nome}</span>
        <span className="dica numeros">{valor.length} caracteres</span>
        <button className="botao" onClick={copiar}>{copiado ? <><Check size={14} /> Copiado</> : <><ClipboardCopy size={14} /> Copiar</>}</button>
      </div>
      {varias ? <pre>{valor}</pre> : <p>{valor}</p>}
    </div>
  );
}

/** 13/11: o post das 18h, que chama de volta para o vídeo das 11h, com o passo a passo para programar os dois. */
function PostDas18h({ post }: { post: NonNullable<Pacote["post"]> }) {
  const teste = post.tipo === "teste";
  return (
    <div className="post-das-18h">
      <div className="campo-topo">
        <span className="rotulo">Post das 18h</span>
        <span className="dica">{teste ? "Teste: a pergunta, as respostas, a certa e a explicação" : "Enquete com texto: a pergunta e as respostas"}</span>
      </div>
      <ol className="passos-do-post">
        <li>Vídeo: no envio, em Visibilidade, escolha Programar e ponha 11:00 (horário de Brasília).</li>
        <li>Post: no computador, abra o seu canal no YouTube, aba Posts (ou Criar post no painel do YouTube Studio), e escolha {teste ? "Teste" : "Enquete com texto"}. Cole a pergunta e as respostas{teste ? ", marque a certa e cole a explicação" : ""}.</li>
        <li>Na setinha ao lado de Postar, escolha Programar post: o mesmo dia do vídeo, 18:00, fuso de São Paulo.</li>
      </ol>
      <Campo nome="Pergunta" valor={post.pergunta} />
      {post.opcoes.map((o, i) => (
        <Campo key={o} nome={`Resposta ${i + 1}${teste && post.correta === i + 1 ? " (a certa)" : ""}`} valor={o} />
      ))}
      {teste && post.explicacao && <Campo nome="Explicação" valor={post.explicacao} varias />}
    </div>
  );
}

/** O pacote para você subir no YouTube Studio: o painel nunca envia nada sozinho (Q25). */
export function PacoteDePublicacao({ video }: { video: Video }) {
  const [pacote, setPacote] = useState<Pacote | null>(null);
  const [versao, setVersao] = useState(0); // a capa refeita tem o mesmo nome: o número novo força a imagem nova
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/pacote", { params: { path: { video_id: video.id } } });
    setPacote(data ?? null);
    setVersao(Date.now());
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });
  const [escolhendo, setEscolhendo] = useState(false);
  const [erro, setErro] = useState("");
  // a imagem não manda cabeçalho: o token vai no endereço (sem ele, o painel recusa e a capa não aparecia)
  const midia = (url: string) => urlDeMidia(`${url}?v=${versao}`);
  const escolher = async (numero: number) => {
    setEscolhendo(true);
    const { error } = await api.POST("/api/videos/{video_id}/capas/{numero}/escolher",
      { params: { path: { video_id: video.id, numero } } });
    setEscolhendo(false);
    setErro(error ? mensagemDeErro(error) : "");
    carregar();
  };
  const capas = pacote?.capas ?? [];

  if (!pacote) return <div className="vazio"><Package size={40} /><span>A capa, o título, a descrição e as tags aparecem aqui depois da aprovação do vídeo final.</span></div>;
  return (
    <div className="area-corpo pacote">
      {capas.length > 0 ? (
        <div className="campo-pacote">
          <div className="campo-topo">
            <span className="rotulo">Capas</span>
            <span className="dica">{capas.length > 1 ? "Escolha uma: a escolhida vira o capa.jpg da pasta do vídeo, para subir no YouTube Studio." : "O capa.jpg está na pasta do vídeo, para subir no YouTube Studio."}</span>
          </div>
          <div className="capas-grade">
            {capas.map((c) => (
              <div key={c.numero} className={`capa-opcao${c.escolhida ? " escolhida" : ""}`}>
                <a href={midia(c.url)} target="_blank" rel="noreferrer" title="Ver em tamanho cheio">
                  <img src={midia(c.url)} alt={`Capa ${c.numero}: ${c.texto}`} />
                </a>
                <span className="capa-texto">{c.texto}</span>
                {c.escolhida
                  ? <span className="capa-escolhida"><Check size={14} /> Escolhida</span>
                  : <button className="botao" onClick={() => escolher(c.numero)} disabled={escolhendo}>Usar esta</button>}
              </div>
            ))}
          </div>
          {erro && <p className="erro-texto">{erro}</p>}
        </div>
      ) : pacote.capa && (
        <div className="capa-pacote">
          <img src={midia(pacote.capa)} alt="Capa do vídeo" />
          <div className="capa-lado">
            <span className="rotulo">Capa</span>
            <span className="dica">A capa.jpg está na pasta do vídeo. No YouTube Studio, suba ela como capa (miniatura).</span>
            <a className="botao" href={midia(pacote.capa)} target="_blank" rel="noreferrer">
              <ExternalLink size={14} /> Ver em tamanho cheio
            </a>
          </div>
        </div>
      )}
      <Campo nome="Título" valor={pacote.titulo} />
      {(pacote.titulos_alternativos ?? []).map((t, i) => <Campo key={t} nome={`Título alternativo ${i + 1}`} valor={t} />)}
      <Campo nome="Descrição" valor={pacote.descricao} varias />
      <Campo nome="Tags" valor={pacote.tags.join(", ")} />
      {(pacote.palavras_chave ?? []).length > 0 && <Campo nome="Palavras-chave" valor={(pacote.palavras_chave ?? []).join(", ")} />}
      {pacote.comentario_fixado && <Campo nome="Comentário fixado" valor={pacote.comentario_fixado} />}
      {pacote.playlist && <Campo nome={`Playlist (pilar ${pacote.pilar})`} valor={pacote.playlist} />}
      {pacote.video_relacionado && <Campo nome="Vídeo relacionado" valor={pacote.video_relacionado} />}
      {pacote.post && <PostDas18h post={pacote.post} />}
      <ul className="lembretes">{pacote.lembretes.map((l) => <li key={l}>{l}</li>)}</ul>
      <a className="botao principal" href={pacote.enviar_em} target="_blank" rel="noreferrer">
        <ExternalLink size={14} /> Abrir a página de envio do YouTube
      </a>
      <p className="dica">O vídeo fica na pasta do vídeo (botão Abrir pasta no Inspetor). Você arrasta para o YouTube e cola os campos.</p>
    </div>
  );
}
