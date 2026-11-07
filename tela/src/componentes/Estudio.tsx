import { ChevronDown, Folder, FolderOpen, FolderPlus, MonitorPlay, Plus, RectangleVertical, RefreshCw, Volume2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, mensagemDeErro, urlDeMidia, type Canal, type Estilo, type Nicho, type Perfil, type Voz } from "../api/cliente";
import { Area, Janela } from "./Basicos";

export const NOME_DO_FORMATO = { vertical: "Vertical", longo: "Longo" } as const;

export function abrirPasta(pasta: string) {
  api.POST("/api/sistema/abrir-pasta", { body: { pasta } });
}

type Props = { perfil: Perfil; selecionado: Canal | null; aoSelecionar: (c: Canal | null) => void };

export function Estudio({ perfil, selecionado, aoSelecionar }: Props) {
  const [nichos, setNichos] = useState<Nicho[] | null>(null);
  const [erro, setErro] = useState("");
  const [novoNicho, setNovoNicho] = useState(false);
  const [novoCanalEm, setNovoCanalEm] = useState<Nicho | null>(null);
  const [fechados, setFechados] = useState<Set<number>>(new Set());

  const carregar = useCallback(async () => {
    const { data, error } = await api.GET("/api/perfis/{perfil_id}/estudio", { params: { path: { perfil_id: perfil.id } } });
    if (error) setErro(mensagemDeErro(error));
    else setNichos(data.nichos);
  }, [perfil.id]);

  useEffect(() => { carregar(); }, [carregar]);

  const alternar = (id: number) =>
    setFechados((f) => { const n = new Set(f); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  return (
    <Area nome="Estúdio" classe="estudio" extras={
      <button className="botao icone" title="Novo nicho" onClick={() => setNovoNicho(true)}><FolderPlus size={15} /></button>
    }>
      <div className="area-corpo arvore">
        {erro && <p className="erro-texto">{erro}</p>}
        {nichos?.length === 0 && (
          <div className="vazio">
            <Folder size={32} />
            <strong>Nenhum nicho ainda</strong>
            <span className="dica">Comece criando um nicho, como "História e impérios em mapas".</span>
            <button className="botao principal" onClick={() => setNovoNicho(true)}><Plus size={14} /> Novo nicho</button>
          </div>
        )}
        {nichos?.map((n) => (
          <div key={n.id} className="no">
            <div className="linha-arvore nicho">
              <button className="sem-borda" onClick={() => alternar(n.id)} aria-expanded={!fechados.has(n.id)}>
                <ChevronDown size={14} className={fechados.has(n.id) ? "girado" : ""} />
                <Folder size={14} /> <span className="texto-cortado" title={n.pasta}>{n.nome}</span>
              </button>
              <span className="acoes-linha">
                <button className="botao icone mini" title="Novo canal" onClick={() => setNovoCanalEm(n)}><Plus size={13} /></button>
                <button className="botao icone mini" title="Abrir pasta" onClick={() => abrirPasta(n.pasta)}><FolderOpen size={13} /></button>
              </span>
            </div>
            {!fechados.has(n.id) && n.canais?.map((c) => (
              <button key={c.id} className={selecionado?.id === c.id ? "linha-arvore canal ativo" : "linha-arvore canal"}
                      onClick={() => aoSelecionar(c)}>
                <span className="numero numeros">{String(c.numero).padStart(2, "0")}</span>
                <span className="texto-cortado">{c.nome}</span>
                <span className="selo">{c.formato === "vertical" ? <RectangleVertical size={11} /> : <MonitorPlay size={11} />}
                  {NOME_DO_FORMATO[c.formato]}</span>
              </button>
            ))}
            {!fechados.has(n.id) && n.canais?.length === 0 && (
              <button className="linha-arvore canal vazio-canal" onClick={() => setNovoCanalEm(n)}><Plus size={13} /> Criar o primeiro canal</button>
            )}
          </div>
        ))}
      </div>
      {novoNicho && <NovoNicho perfil={perfil} aoFechar={() => setNovoNicho(false)} aoCriar={() => { setNovoNicho(false); carregar(); }} />}
      {novoCanalEm && (
        <NovoCanal nicho={novoCanalEm} aoFechar={() => setNovoCanalEm(null)}
                   aoCriar={(c) => { setNovoCanalEm(null); carregar(); aoSelecionar(c); }} />
      )}
    </Area>
  );
}

function NovoNicho({ perfil, aoFechar, aoCriar }: { perfil: Perfil; aoFechar: () => void; aoCriar: () => void }) {
  const [nome, setNome] = useState("");
  const [pastaBase, setPastaBase] = useState<string | null>(null);
  const [erro, setErro] = useState("");

  const escolher = async () => {
    const { data } = await api.POST("/api/sistema/escolher-pasta", { body: { sugestao: pastaBase ?? perfil.pasta_estudio } });
    if (data?.pasta) setPastaBase(data.pasta);
  };

  const criar = async (e: React.FormEvent) => {
    e.preventDefault();
    const { error } = await api.POST("/api/perfis/{perfil_id}/nichos", {
      params: { path: { perfil_id: perfil.id } }, body: { nome, pasta_base: pastaBase },
    });
    if (error) setErro(mensagemDeErro(error));
    else aoCriar();
  };

  return (
    <Janela titulo="Novo nicho" aoFechar={aoFechar}>
      <form className="formulario-janela" onSubmit={criar}>
        <label className="campo">
          <span>Nome do nicho</span>
          <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} autoFocus maxLength={80}
                 placeholder="Ex.: História e impérios em mapas" />
        </label>
        <div className="campo">
          <span>Onde fica a pasta</span>
          <div className="linha">
            <input className="entrada" readOnly value={pastaBase ?? perfil.pasta_estudio} />
            <button type="button" className="botao" onClick={escolher}><FolderOpen size={14} /> Escolher outra</button>
          </div>
          <span className="dica">O nicho vira uma pasta com o nome dele, e os canais ficam dentro, numerados.</span>
        </div>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="botao principal" disabled={!nome.trim()}>Criar nicho</button>
        </div>
      </form>
    </Janela>
  );
}

function NovoCanal({ nicho, aoFechar, aoCriar }: { nicho: Nicho; aoFechar: () => void; aoCriar: (c: Canal) => void }) {
  const [nome, setNome] = useState("");
  const [modelo, setModelo] = useState("");
  const [formato, setFormato] = useState<"vertical" | "longo">("vertical");
  const [estilos, setEstilos] = useState<Estilo[]>([]);
  const [estilo, setEstilo] = useState("");
  const [vozes, setVozes] = useState<Voz[] | null>(null);
  const [avisoVoz, setAvisoVoz] = useState("");
  const [voz, setVoz] = useState("");
  const [erro, setErro] = useState("");
  const audio = useRef<HTMLAudioElement>(null);

  const carregarVozes = useCallback(async () => {
    setAvisoVoz("");
    const { data, error } = await api.GET("/api/vozes");
    if (error) { setVozes(null); setAvisoVoz(mensagemDeErro(error)); return; }
    setVozes(data);
    setVoz((atual) => atual || data[0]?.id || "");
  }, []);

  useEffect(() => {
    api.GET("/api/estilos").then(({ data }) => setEstilos(data ?? []));
    carregarVozes();
  }, [carregarVozes]);

  // estilo escolhido que não serve no formato novo deixa de valer
  useEffect(() => {
    const e = estilos.find((x) => x.id === estilo);
    if (e && !e.formatos.includes(formato)) setEstilo("");
  }, [formato, estilo, estilos]);

  const ouvir = () => {
    if (!audio.current || !voz) return;
    audio.current.src = urlDeMidia(`/api/vozes/${encodeURIComponent(voz)}/amostra`);
    audio.current.play().catch(() => setAvisoVoz("Não consegui tocar a amostra dessa voz."));
  };

  const criar = async (e: React.FormEvent) => {
    e.preventDefault();
    const v = vozes?.find((x) => x.id === voz);
    if (!v) return;
    const { data, error } = await api.POST("/api/nichos/{nicho_id}/canais", {
      params: { path: { nicho_id: nicho.id } },
      body: { nome, canal_modelo: modelo, formato, estilo, voz: v },
    });
    if (error || !data) setErro(mensagemDeErro(error));
    else aoCriar(data);
  };

  return (
    <Janela titulo={`Novo canal em ${nicho.nome}`} aoFechar={aoFechar} larga>
      <form className="formulario-janela" onSubmit={criar}>
        <div className="duas-colunas">
          <label className="campo">
            <span>Nome do canal</span>
            <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} autoFocus maxLength={80} placeholder="Ex.: Roma em Mapas" />
          </label>
          <label className="campo">
            <span>Canal gringo modelo (link ou @nome)</span>
            <input className="entrada" value={modelo} onChange={(e) => setModelo(e.target.value)} placeholder="https://www.youtube.com/@MapExtraa" />
          </label>
        </div>
        <div className="campo">
          <span>Formato</span>
          <div className="alternador" role="radiogroup">
            {(["vertical", "longo"] as const).map((f) => (
              <button key={f} type="button" role="radio" aria-checked={formato === f} onClick={() => setFormato(f)}>
                {f === "vertical" ? <RectangleVertical size={14} /> : <MonitorPlay size={14} />}
                {NOME_DO_FORMATO[f]} <small>{f === "vertical" ? "Shorts, Reels e TikTok" : "vídeo do YouTube"}</small>
              </button>
            ))}
          </div>
        </div>
        <div className="campo">
          <span>Estilo</span>
          <div className="estilos" role="radiogroup">
            {estilos.map((e) => {
              const serve = e.formatos.includes(formato);
              const bloqueado = !e.disponivel || !serve;
              return (
                <button key={e.id} type="button" role="radio" aria-checked={estilo === e.id} disabled={bloqueado}
                        className="estilo" onClick={() => setEstilo(e.id)}>
                  <strong>{e.nome}</strong>
                  <span>{e.descricao}</span>
                  {!e.disponivel && <em>{e.motivo}</em>}
                  {e.disponivel && !serve && <em>Só no formato {e.formatos.map((f) => NOME_DO_FORMATO[f as "vertical" | "longo"]).join(" ou ")}.</em>}
                </button>
              );
            })}
          </div>
        </div>
        <div className="campo">
          <span>Voz do canal</span>
          {vozes ? (
            <div className="linha">
              <select className="entrada" value={voz} onChange={(e) => setVoz(e.target.value)}>
                {vozes.map((v) => <option key={v.id} value={v.id}>{v.nome}{v.idioma ? ` (${v.idioma})` : ""}</option>)}
              </select>
              <button type="button" className="botao" onClick={ouvir} disabled={!voz}><Volume2 size={14} /> Ouvir</button>
            </div>
          ) : (
            <div className="linha aviso-linha">
              <span>{avisoVoz || "Carregando as vozes do VoiceStudio..."}</span>
              <button type="button" className="botao" onClick={carregarVozes}><RefreshCw size={14} /> Tentar de novo</button>
            </div>
          )}
          <audio ref={audio} hidden />
        </div>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="botao principal" disabled={!nome.trim() || !modelo.trim() || !estilo || !voz}>Criar canal</button>
        </div>
      </form>
    </Janela>
  );
}
