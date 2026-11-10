import { CircleAlert, CircleCheck, Mic, Pencil, RotateCcw, Volume2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, mensagemDeErro, urlDeMidia, type Canal, type Etapa, type ParteDaNarracao, type Video, type Voz } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Janela } from "./Basicos";

/** Antes de cada narração, a voz é confirmada com um clique (Q15): a do canal vem marcada. */
export function ConfirmarVoz({ etapa, canal, aoFechar }: { etapa: Etapa; canal: Canal | null; aoFechar: () => void }) {
  const [vozes, setVozes] = useState<Voz[] | null>(null);
  const [voz, setVoz] = useState(canal?.voz.id ?? "");
  const [erro, setErro] = useState("");
  const audio = useRef<HTMLAudioElement>(null);

  useEffect(() => {
    api.GET("/api/vozes").then(({ data, error }) => {
      if (error) setErro(mensagemDeErro(error));
      else { setVozes(data); setVoz((v) => v || data[0]?.id || ""); }
    });
  }, []);

  const narrar = async () => {
    const v = vozes?.find((x) => x.id === voz);
    if (!v) return;
    const { error } = await api.POST("/api/etapas/{etapa_id}/confirmar-voz", { params: { path: { etapa_id: etapa.id } }, body: { voz: v } });
    if (error) setErro(mensagemDeErro(error));
    else aoFechar();
  };

  return (
    <Janela titulo="Qual voz narra este vídeo?" aoFechar={aoFechar}>
      <p className="dica">A voz do canal já vem marcada. A narração sai cena por cena e passa pela conferência automática.</p>
      {vozes && (
        <div className="vozes" role="radiogroup">
          {vozes.map((v) => (
            <div key={v.id} className="voz-linha">
              <button type="button" role="radio" aria-checked={voz === v.id} className="voz" onClick={() => setVoz(v.id)}>
                {v.nome}{v.id === canal?.voz.id && <small className="recomendado"> voz do canal</small>}
              </button>
              <button type="button" className="botao" aria-label={`Ouvir a voz ${v.nome}`} onClick={() => {
                if (!audio.current) return;
                audio.current.src = urlDeMidia(`/api/vozes/${encodeURIComponent(v.id)}/amostra`);
                audio.current.play().catch(() => setErro("Não consegui tocar a amostra."));
              }}><Volume2 size={14} /> Ouvir</button>
            </div>
          ))}
        </div>
      )}
      <audio ref={audio} hidden />
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aoFechar}>Cancelar</button>
        <button className="botao principal" onClick={narrar} disabled={!voz || !vozes}><Mic size={14} /> Narrar com esta voz</button>
      </div>
    </Janela>
  );
}

/** As partes da narração: ouvir, ver o que a conferência achou, refazer só a parte errada ou trocar a frase dela
 * (a palavra que a voz lê mal: a troca vale para a legenda e para o trecho do roteiro, e só aquela parte é narrada de novo). */
export function PartesDaNarracao({ video }: { video: Video }) {
  const [partes, setPartes] = useState<ParteDaNarracao[]>([]);
  const [erro, setErro] = useState("");
  const [aviso, setAviso] = useState<string[]>([]);
  const [editando, setEditando] = useState<string | null>(null);
  const [rascunho, setRascunho] = useState("");
  const [salvando, setSalvando] = useState(false);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/narracao", { params: { path: { video_id: video.id } } });
    setPartes(data?.partes ?? []);
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  if (!partes.some((p) => p.pronta)) {
    return <div className="vazio"><Mic size={40} /><span>As partes da narração aparecem aqui quando a etapa Narração rodar.</span></div>;
  }
  const salvarFrase = async (cena: string) => {
    setSalvando(true);
    const { data, error } = await api.POST("/api/videos/{video_id}/narracao/{cena}/fala",
      { params: { path: { video_id: video.id, cena } }, body: { fala: rascunho } });
    setSalvando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setErro("");
    setEditando(null);
    setAviso([
      `Frase da ${cena} trocada; só ela vai ser narrada de novo. ` +
        (data.roteiro ? "O roteiro mudou no mesmo trecho." : "O trecho não foi achado no roteiro: ele ficou como estava."),
      ...(data.avisos ?? []),
    ]);
    carregar();
  };

  return (
    <div className="area-corpo partes">
      {erro && <p className="erro-texto">{erro}</p>}
      {aviso.length > 0 && aviso.map((a, i) => <p key={i} className={i === 0 ? "dica" : "aviso-texto"}>{a}</p>)}
      {partes.map((p) => (
        <div key={p.cena} className={p.conferida === false ? "parte conferir" : "parte"}>
          <div className="parte-topo">
            <span className="numero numeros">{p.cena}</span>
            {p.conferida === true && <span className="estado estado-concluida"><CircleCheck size={11} /> conferida{p.nota != null ? ` (${p.nota})` : ""}</span>}
            {p.conferida === false && <span className="estado estado-esperando_aprovacao"><CircleAlert size={11} /> ouvir</span>}
            {p.duracao != null && <span className="dica numeros">{p.duracao.toLocaleString("pt-BR")} s</span>}
            <span className="espaco" />
            <button className="botao" disabled={!p.pronta || editando === p.cena} onClick={() => {
              setEditando(p.cena); setRascunho(p.fala || p.texto); setAviso([]);
            }}><Pencil size={14} /> Trocar a frase</button>
            <button className="botao" disabled={!p.pronta} onClick={async () => {
              const { error } = await api.POST("/api/videos/{video_id}/narracao/{cena}/refazer", { params: { path: { video_id: video.id, cena: p.cena } } });
              setErro(error ? mensagemDeErro(error) : "");
              carregar();
            }}><RotateCcw size={14} /> Refazer esta parte</button>
          </div>
          {editando === p.cena ? (
            <div className="troca-de-frase">
              <p className="dica">Escreva como a voz deve ler (números por extenso). A legenda e o roteiro mudam junto; só esta parte é narrada de novo.</p>
              <textarea className="entrada area-texto" rows={3} value={rascunho} autoFocus
                onChange={(e) => setRascunho(e.target.value)} aria-label={`Frase da ${p.cena}`} />
              <div className="acoes">
                <button className="botao" onClick={() => setEditando(null)} disabled={salvando}>Cancelar</button>
                <button className="botao principal" onClick={() => salvarFrase(p.cena)}
                  disabled={salvando || !rascunho.trim() || rascunho.trim() === (p.fala || p.texto).trim()}>
                  <RotateCcw size={14} /> Salvar e refazer
                </button>
              </div>
            </div>
          ) : <p>{p.texto}</p>}
          {(p.motivos ?? []).length > 0 && <p className="erro-texto">{(p.motivos ?? []).join("; ")}</p>}
          {p.conferida === false && p.transcrito && <p className="dica">A voz leu: “{p.transcrito}”</p>}
          {/* a versão (quando o áudio foi gravado) troca o endereço e o player: a parte refeita toca o áudio novo */}
          {p.pronta && <audio key={`${p.cena}-${p.versao ?? 0}`} controls preload="none"
            src={urlDeMidia(`/api/videos/${video.id}/narracao/${p.cena}.wav?v=${p.versao ?? 0}`)} />}
        </div>
      ))}
    </div>
  );
}
