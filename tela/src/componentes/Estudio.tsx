import { ChevronDown, CircleCheck, Folder, FolderInput, FolderOpen, FolderPlus, History, Plus, RefreshCw, Search, Volume2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { abrirPasta, api, doisDigitos, mensagemDeErro, urlDeMidia, type Canal, type Estilo, type Estimativa, type Nicho, type Perfil,
         type SugestaoDeCanal, type Voz } from "../api/cliente";
import { ListaDePesquisas, PesquisaDeNichos } from "./PesquisaDeNichos";
import { Area, IconeDoFormato, Janela, NOME_DO_FORMATO, type Formato } from "./Basicos";
import { TrazerRomaEmMapas } from "./TrazerRomaEmMapas";

type Props = { perfil: Perfil; estilos: Estilo[]; selecionado: Canal | null; aoSelecionar: (c: Canal | null) => void };

export function Estudio({ perfil, estilos, selecionado, aoSelecionar }: Props) {
  const [nichos, setNichos] = useState<Nicho[] | null>(null);
  const [erro, setErro] = useState("");
  const [novoNicho, setNovoNicho] = useState(false);
  const [novoCanalEm, setNovoCanalEm] = useState<Nicho | null>(null);
  const [sugestao, setSugestao] = useState<SugestaoDeCanal | null>(null);
  const [pesquisa, setPesquisa] = useState<number | null>(null);
  const [pesquisas, setPesquisas] = useState(false);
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
      <span className="acoes-topo">
        <button className="botao icone" title="Pesquisas de nichos" onClick={() => setPesquisas(true)}><History size={15} /></button>
        <button className="botao icone" title="Nicho: escolher uma pasta que já existe ou criar um novo" onClick={() => setNovoNicho(true)}><FolderPlus size={15} /></button>
      </span>
    }>
      <div className="area-corpo arvore">
        {erro && <p className="erro-texto">{erro}</p>}
        {nichos?.length === 0 && (
          <div className="vazio">
            <Folder size={32} />
            <strong>Nenhum nicho ainda</strong>
            <span className="dica">Escolha uma pasta sua que já existe ou crie um nicho novo, com a sua referência ou pela pesquisa dos nichos aquecidos.</span>
            <button className="botao principal" onClick={() => setNovoNicho(true)}><Plus size={14} /> Escolher ou criar nicho</button>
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
                <span className="numero numeros">{doisDigitos(c.numero)}</span>
                <span className="texto-cortado">{c.nome}</span>
                <span className="selo"><IconeDoFormato formato={c.formato} tamanho={11} />{NOME_DO_FORMATO[c.formato]}</span>
              </button>
            ))}
            {!fechados.has(n.id) && n.canais?.length === 0 && (
              <button className="linha-arvore canal vazio-canal" onClick={() => setNovoCanalEm(n)}><Plus size={13} /> Criar o primeiro canal</button>
            )}
          </div>
        ))}
        <TrazerRomaEmMapas perfil={perfil} aoTrazer={carregar} />
      </div>
      {novoNicho && <JanelaDoNicho perfil={perfil} aoFechar={() => setNovoNicho(false)} aoCriar={() => { setNovoNicho(false); carregar(); }}
                                   aoPesquisar={(id) => { setNovoNicho(false); setPesquisa(id); }} />}
      {pesquisas && <ListaDePesquisas perfil={perfil} aoFechar={() => setPesquisas(false)} aoAbrir={(id) => { setPesquisas(false); setPesquisa(id); }} />}
      {pesquisa !== null && (
        <PesquisaDeNichos pesquisaId={pesquisa} nichos={nichos ?? []} aoFechar={() => setPesquisa(null)}
                          aoEscolhido={(nicho, s) => { setPesquisa(null); carregar(); setSugestao(s); setNovoCanalEm(nicho); }}
                          aoPesquisarDeNovo={async (tema) => {
                            const { data } = await api.POST("/api/perfis/{perfil_id}/pesquisas", { params: { path: { perfil_id: perfil.id } }, body: { tema } });
                            if (data) setPesquisa(data.id);
                          }} />
      )}
      {novoCanalEm && (
        <NovoCanal nicho={novoCanalEm} estilos={estilos} sugestao={sugestao} aoFechar={() => { setNovoCanalEm(null); setSugestao(null); }}
                   aoCriar={(c) => { setNovoCanalEm(null); setSugestao(null); carregar(); aoSelecionar(c); }} />
      )}
    </Area>
  );
}

type Caminho = "inicio" | "existente" | "novo" | "referencia" | "pesquisa";

/** Nicho: usar uma pasta sua que já existe ou criar um novo; no novo, com a referência que você já tem ou pela pesquisa. */
function JanelaDoNicho({ perfil, aoFechar, aoCriar, aoPesquisar }: {
  perfil: Perfil; aoFechar: () => void; aoCriar: () => void; aoPesquisar: (pesquisaId: number) => void;
}) {
  const [caminho, setCaminho] = useState<Caminho>("inicio");
  const [nome, setNome] = useState("");
  const [pastaBase, setPastaBase] = useState<string | null>(null);
  const [existente, setExistente] = useState<string | null>(null);
  const [tema, setTema] = useState("");
  const [estimativa, setEstimativa] = useState<Estimativa | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

  useEffect(() => {
    if (caminho !== "pesquisa") return;
    const id = window.setTimeout(async () => {
      const { data } = await api.GET("/api/perfis/{perfil_id}/pesquisas/estimativa", { params: { path: { perfil_id: perfil.id }, query: { tema } } });
      setEstimativa(data ?? null);
    }, 300);
    return () => window.clearTimeout(id);
  }, [caminho, tema, perfil.id]);

  const escolherPasta = async (sugestao: string | null) => {
    const { data } = await api.POST("/api/sistema/escolher-pasta", { body: { sugestao } });
    return data?.pasta ?? null;
  };
  const resultado = (error: unknown) => { if (error) { setErro(mensagemDeErro(error)); return false; } return true; };

  const usarExistente = async () => {
    setEnviando(true);
    const { error } = await api.POST("/api/perfis/{perfil_id}/nichos/existente", {
      params: { path: { perfil_id: perfil.id } }, body: { pasta: existente!, nome: nome.trim() || null } });
    setEnviando(false);
    if (resultado(error)) aoCriar();
  };
  const criar = async (e: React.FormEvent) => {
    e.preventDefault();
    const { error } = await api.POST("/api/perfis/{perfil_id}/nichos", { params: { path: { perfil_id: perfil.id } }, body: { nome, pasta_base: pastaBase } });
    if (resultado(error)) aoCriar();
  };
  const pesquisar = async () => {
    setEnviando(true);
    const { data, error } = await api.POST("/api/perfis/{perfil_id}/pesquisas", { params: { path: { perfil_id: perfil.id } }, body: { tema } });
    setEnviando(false);
    if (resultado(error) && data) aoPesquisar(data.id);
  };
  const voltar = (para: Caminho) => () => { setErro(""); setCaminho(para); };

  return (
    <Janela titulo="Nicho" aoFechar={aoFechar} larga>
      {caminho === "inicio" && (
        <div className="opcoes-grandes" role="radiogroup" aria-label="Como começar o nicho">
          <button className="opcao-grande" onClick={async () => {
            const pasta = await escolherPasta(perfil.pasta_estudio);
            if (pasta) { setExistente(pasta); setNome(pasta.split(/[\\/]/).pop() ?? ""); setCaminho("existente"); }
          }}>
            <FolderInput size={22} /><strong>Escolher uma pasta que já existe</strong>
            <span>Uma pasta sua vira o nicho, com o nome dela. Nada do que está dentro muda.</span>
          </button>
          <button className="opcao-grande" onClick={() => setCaminho("novo")}>
            <FolderPlus size={22} /><strong>Criar um nicho novo</strong>
            <span>Com a referência que você já tem, ou pela pesquisa dos nichos aquecidos das últimas 3 semanas.</span>
          </button>
        </div>
      )}
      {caminho === "existente" && existente && (
        <div className="formulario-janela">
          <div className="campo"><span>Pasta escolhida</span><input className="entrada" readOnly value={existente} /></div>
          <label className="campo"><span>Nome do nicho no painel</span>
            <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} maxLength={80} /></label>
          <span className="dica">O painel só acrescenta o arquivo dele (nicho.json) e o CONTEXTO.md, se ainda não houver. Os canais novos entram numerados dentro dela.</span>
          {erro && <p className="erro-texto">{erro}</p>}
          <div className="acoes">
            <button className="botao" onClick={voltar("inicio")}>Voltar</button>
            <button className="botao principal" disabled={enviando || !nome.trim()} onClick={usarExistente}>Usar esta pasta</button>
          </div>
        </div>
      )}
      {caminho === "novo" && (
        <>
          <p>Você já tem a referência (o nicho ou o canal gringo que quer seguir)?</p>
          <div className="opcoes-grandes">
            <button className="opcao-grande" onClick={() => setCaminho("referencia")}>
              <CircleCheck size={22} /><strong>Sim, já sei o nicho</strong><span>Você dá o nome, e o canal modelo entra ao criar o canal.</span>
            </button>
            <button className="opcao-grande" onClick={() => setCaminho("pesquisa")}>
              <Search size={22} /><strong>Não, pesquise para mim</strong>
              <span>Canais gringos de até 3 semanas com 3 ou mais vídeos de 100 mil views, julgados pelas regras da Fábrica.</span>
            </button>
          </div>
          <div className="acoes"><button className="botao" onClick={voltar("inicio")}>Voltar</button></div>
        </>
      )}
      {caminho === "referencia" && (
        <form className="formulario-janela" onSubmit={criar}>
          <label className="campo"><span>Nome do nicho</span>
            <input className="entrada" value={nome} onChange={(e) => setNome(e.target.value)} autoFocus maxLength={80} placeholder="Ex.: História e impérios em mapas" /></label>
          <div className="campo">
            <span>Onde fica a pasta</span>
            <div className="linha">
              <input className="entrada" readOnly value={pastaBase ?? perfil.pasta_estudio} />
              <button type="button" className="botao" onClick={async () => { const p = await escolherPasta(pastaBase ?? perfil.pasta_estudio); if (p) setPastaBase(p); }}>
                <FolderOpen size={14} /> Escolher outra</button>
            </div>
            <span className="dica">O nicho vira uma pasta com o nome dele, e os canais ficam dentro, numerados.</span>
          </div>
          {erro && <p className="erro-texto">{erro}</p>}
          <div className="acoes">
            <button type="button" className="botao" onClick={voltar("novo")}>Voltar</button>
            <button type="submit" className="botao principal" disabled={!nome.trim()}>Criar nicho</button>
          </div>
        </form>
      )}
      {caminho === "pesquisa" && (
        <div className="formulario-janela">
          <label className="campo"><span>Tema (opcional)</span>
            <input className="entrada" value={tema} onChange={(e) => setTema(e.target.value)} autoFocus maxLength={300}
                   placeholder="Em branco: pesquisa geral. Com tema, em inglês ou espanhol: roman empire, bible stories" /></label>
          {estimativa && (
            <p className="dica">{estimativa.so_ytdlp
              ? "Sem a chave do YouTube (ou sem cota hoje): a pesquisa vai só pelo yt-dlp e não confere a data de criação dos canais."
              : `Vai usar cerca de ${estimativa.unidades.toLocaleString("pt-BR")} unidades da cota do YouTube (livres hoje: ${estimativa.cota_livre.toLocaleString("pt-BR")}). O Claude julga os canais no fim.`}</p>
          )}
          {erro && <p className="erro-texto">{erro}</p>}
          <div className="acoes">
            <button className="botao" onClick={voltar("novo")}>Voltar</button>
            <button className="botao principal" disabled={enviando} onClick={pesquisar}><Search size={14} /> Pesquisar</button>
          </div>
        </div>
      )}
    </Janela>
  );
}

function NovoCanal({ nicho, estilos, sugestao, aoFechar, aoCriar }: {
  nicho: Nicho; estilos: Estilo[]; sugestao?: SugestaoDeCanal | null; aoFechar: () => void; aoCriar: (c: Canal) => void;
}) {
  const [nome, setNome] = useState(sugestao?.nome ?? "");
  const [modelo, setModelo] = useState(sugestao?.canal_modelo ?? "");
  const [formato, setFormato] = useState<Formato>(sugestao?.formato ?? "vertical");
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
    carregarVozes();
  }, [carregarVozes]);

  // estilo escolhido que não serve no formato novo deixa de valer
  useEffect(() => {
    const e = estilos.find((x) => x.id === estilo);
    if (e && !e.formatos.includes(formato)) setEstilo("");
  }, [formato, estilo, estilos]);

  const ouvir = (id: string) => {
    if (!audio.current) return;
    audio.current.src = urlDeMidia(`/api/vozes/${encodeURIComponent(id)}/amostra`);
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
                <IconeDoFormato formato={f} />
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
                  {e.disponivel && !serve && <em>Só no formato {e.formatos.map((f) => NOME_DO_FORMATO[f]).join(" ou ")}.</em>}
                </button>
              );
            })}
          </div>
        </div>
        <div className="campo">
          <span>Voz do canal</span>
          {vozes ? (
            <div className="vozes" role="radiogroup">
              {vozes.map((v) => (
                <div key={v.id} className="voz-linha">
                  <button type="button" role="radio" aria-checked={voz === v.id} className="voz" onClick={() => setVoz(v.id)}>
                    {v.nome}{v.idioma ? <small> {v.idioma}</small> : null}
                  </button>
                  <button type="button" className="botao" onClick={() => ouvir(v.id)} aria-label={`Ouvir a voz ${v.nome}`}>
                    <Volume2 size={14} /> Ouvir
                  </button>
                </div>
              ))}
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
