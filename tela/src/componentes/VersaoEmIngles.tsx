import { Languages } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, doisDigitos, mensagemDeErro, type Canal, type Video, type Voz } from "../api/cliente";
import type { components } from "../api/schema";
import { useAoVivo } from "../aoVivo";

type DadosDaVersao = components["schemas"]["VersaoEmIngles"];
type CanalIrmao = components["schemas"]["CanalIrmao"];

/** Tarefa 119: o canal irmão em inglês, na página do canal. Só o canal do Material dinâmico oferece criar; os outros
 *  canais não mudam. */
export function CanalEmIngles({ canal }: { canal: Canal }) {
  const [dados, setDados] = useState<CanalIrmao | null>(null);
  const [abrindo, setAbrindo] = useState(false);
  const [nome, setNome] = useState("");
  const [vozes, setVozes] = useState<Voz[]>([]);
  const [voz, setVoz] = useState("");
  const [erro, setErro] = useState("");
  const [criando, setCriando] = useState(false);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/canais/{canal_id}/canal-em-ingles", { params: { path: { canal_id: canal.id } } });
    setDados(data ?? null);
  }, [canal.id]);
  useEffect(() => { setAbrindo(false); setErro(""); setNome(""); setVoz(""); carregar(); }, [carregar]);

  const abrir = async () => {
    setAbrindo(true); setErro("");
    const { data, error } = await api.GET("/api/vozes");
    if (error) setErro(mensagemDeErro(error)); else setVozes(data ?? []);
  };
  const criar = async () => {
    const escolhida = vozes.find((v) => v.id === voz);
    if (!escolhida) { setErro("Escolha a voz do VoiceStudio que narra em inglês."); return; }
    setCriando(true); setErro("");
    const { error } = await api.POST("/api/canais/{canal_id}/canal-em-ingles",
      { params: { path: { canal_id: canal.id } }, body: { nome, voz: escolhida } });
    setCriando(false);
    if (error) setErro(mensagemDeErro(error)); else { setAbrindo(false); carregar(); }
  };

  if (!dados) return null;
  if (dados.e_o_irmao_de) {
    return (
      <section className="versao-em-ingles">
        <h4><Languages size={13} /> Canal em inglês</h4>
        <p className="dica">Este é o canal americano, irmão do {doisDigitos(dados.e_o_irmao_de.numero)} · {dados.e_o_irmao_de.nome}.
          Os vídeos chegam aqui pelo botão "Fazer a versão em inglês", no vídeo final aprovado do canal brasileiro.</p>
      </section>
    );
  }
  if (dados.canal) {
    return (
      <section className="versao-em-ingles">
        <h4><Languages size={13} /> Canal em inglês</h4>
        <p className="dica">O irmão em inglês deste canal é o {doisDigitos(dados.canal.numero)} · {dados.canal.nome} (voz {dados.canal.voz.nome}).
          No vídeo final aprovado, o botão "Fazer a versão em inglês" leva o vídeo para lá, adaptado para o público dos EUA.</p>
      </section>
    );
  }
  if (canal.estilo !== "dinamico") return null;
  return (
    <section className="versao-em-ingles">
      <h4><Languages size={13} /> Canal em inglês</h4>
      {!abrindo ? (
        <div className="linha">
          <p className="dica">O mesmo vídeo num canal americano: as mesmas imagens e a mesma edição, com a fala e os cartões
            adaptados para o público dos EUA. Este canal não muda.</p>
          <button type="button" className="botao" onClick={abrir}><Languages size={14} /> Criar o canal em inglês</button>
        </div>
      ) : (
        <div className="formulario-ingles">
          <label className="dica">Nome do canal em inglês
            <input className="entrada" value={nome} maxLength={80} onChange={(e) => setNome(e.target.value)} placeholder="Parallel World GTA" />
          </label>
          <label className="dica">Voz do VoiceStudio que narra em inglês
            <select className="entrada" value={voz} onChange={(e) => setVoz(e.target.value)}>
              <option value="">Escolha a voz</option>
              {vozes.map((v) => <option key={v.id} value={v.id}>{v.nome}{v.idioma ? ` (${v.idioma})` : ""}</option>)}
            </select>
          </label>
          <p className="dica">O canal nasce no mesmo nicho, com o mesmo formato, estilo e canal modelo deste.</p>
          <span className="linha">
            <button type="button" className="botao" onClick={() => setAbrindo(false)}>Agora não</button>
            <button type="button" className="botao principal" disabled={criando || !nome.trim()} onClick={criar}>Criar o canal</button>
          </span>
        </div>
      )}
      {erro && <p className="erro-texto">{erro}</p>}
    </section>
  );
}

/** Tarefa 119: a versão em inglês do vídeo. No vídeo final do brasileiro, o botão (só com o canal irmão e o vídeo
 *  aprovado) ou a versão que já saiu; na Decupagem da versão, o lado a lado para aprovar a adaptação. */
export function VersaoEmIngles({ video, onde }: { video: Video; onde: "final" | "decupagem" }) {
  const [dados, setDados] = useState<DadosDaVersao | null>(null);
  const [confirmar, setConfirmar] = useState(false);
  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");
  const [criando, setCriando] = useState(false);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/versao-em-ingles", { params: { path: { video_id: video.id } } });
    setDados(data ?? null);
  }, [video.id]);
  useEffect(() => { setErro(""); setAviso(""); setConfirmar(false); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => {
    if (e.dados.alvo_tipo === "video" && (e.dados.alvo_id === video.id || e.dados.alvo_id === dados?.versao?.id)) carregar();
  });

  const criar = async () => {
    setCriando(true); setErro(""); setConfirmar(false);
    const { data, error } = await api.POST("/api/videos/{video_id}/versao-em-ingles", { params: { path: { video_id: video.id } } });
    setCriando(false);
    if (error) setErro(mensagemDeErro(error)); else setAviso(data?.mensagem ?? "");
    setTimeout(carregar, 1500);  // a versão é criada em segundo plano
  };

  if (!dados) return null;
  if (onde === "decupagem") {
    if (!dados.e_versao || dados.trechos.length === 0) return null;
    return <LadoALado dados={dados} />;
  }
  if (dados.e_versao) {
    return (
      <section className="versao-em-ingles">
        <h4><Languages size={13} /> Versão em inglês</h4>
        <p className="dica">Esta é a versão em inglês do vídeo {dados.original ? doisDigitos(dados.original.numero) : ""} do canal
          {dados.canal_irmao ? ` ${dados.canal_irmao.nome}` : " brasileiro"}. O lado a lado da adaptação está na aba Decupagem.</p>
      </section>
    );
  }
  if (dados.versao) {
    return (
      <section className="versao-em-ingles">
        <h4><Languages size={13} /> Versão em inglês</h4>
        <p className="dica">A versão em inglês é o vídeo {doisDigitos(dados.versao.numero)} do canal {dados.canal_irmao?.nome}
          {dados.versao.etapa_atual ? `: ${dados.versao.etapa_atual} (${(dados.versao.estado_atual ?? "").replace("_", " ")}).` : ", pronta."}</p>
      </section>
    );
  }
  if (!dados.pode_criar) return null;  // sem o canal irmão, ou ainda sem aprovar: nada aparece
  return (
    <section className="versao-em-ingles">
      <h4><Languages size={13} /> Versão em inglês</h4>
      <div className="linha">
        <p className="dica">O mesmo vídeo no canal {dados.canal_irmao?.nome}: as mesmas imagens e a mesma edição, com a fala e os
          cartões adaptados para o público dos EUA (a cultura, as piadas e as medidas de lá). Este vídeo não muda.</p>
        {!confirmar ? (
          <button type="button" className="botao" disabled={criando} onClick={() => setConfirmar(true)}><Languages size={14} /> Fazer a versão em inglês</button>
        ) : (
          <span className="linha">
            <span className="dica">Isso põe na fila: a adaptação pelo Claude (com o revisor americano) e a narração em inglês no
              VoiceStudio. Depois você aprova o lado a lado na Decupagem da versão. Confirma?</span>
            <button type="button" className="botao" onClick={() => setConfirmar(false)}>Agora não</button>
            <button type="button" className="botao principal" disabled={criando} onClick={criar}>Sim, fazer</button>
          </span>
        )}
      </div>
      {aviso && <p className="dica">{aviso}</p>}
      {erro && <p className="erro-texto">{erro}</p>}
    </section>
  );
}

/** O que o original diz, o que o inglês diz, o que ele diz em português e por que mudou, trecho por trecho. */
function LadoALado({ dados }: { dados: DadosDaVersao }) {
  const trechos = dados.trechos.filter((t) => t.original || t.fala || t.cartoes.length > 0);
  return (
    <section className="versao-em-ingles">
      <h4><Languages size={13} /> A adaptação para o público dos EUA</h4>
      {dados.pontos_em_aberto.length > 0 && (
        <div className="pontos-em-aberto">
          <p className="dica"><strong>O revisor americano deixou em aberto:</strong></p>
          <ul>
            {dados.pontos_em_aberto.map((p, i) => (
              <li key={i}>{p.trecho && <strong>{p.trecho}: </strong>}{p.problema}{p.sugestao && <span className="dica"> (sugestão: {p.sugestao})</span>}</li>
            ))}
          </ul>
        </div>
      )}
      <table className="tabela lado-a-lado">
        <thead><tr><th>Trecho</th><th>No vídeo brasileiro</th><th>Em inglês</th><th>O que diz, em português</th><th>Por quê</th></tr></thead>
        <tbody>
          {trechos.map((t) => (
            <tr key={t.id}>
              <td>{t.id}</td>
              <td>{t.original || <span className="dica">sem fala</span>}</td>
              <td>
                {t.fala || <span className="dica">sem fala</span>}
                {t.cartoes.map((c, i) => <div key={i} className="dica">Cartão: {c.original} → <strong>{c.ingles}</strong></div>)}
              </td>
              <td>{t.em_portugues}</td>
              <td className="dica">{t.por_que}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="dica">Aprove na etapa 7M (Inspetor) ou peça correção na Conversa, dizendo o trecho: a correção narra de novo só o que mudar.</p>
    </section>
  );
}
