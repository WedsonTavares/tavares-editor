import { ChevronDown, CircleCheck, Folder, FolderInput, FolderOpen, FolderPlus, History, Images, Plus, RefreshCw, Search, Trash2, Volume2 } from "lucide-react";
import { BancoDeAssets } from "./BancoDeAssets";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { abrirPasta, api, doisDigitos, mensagemDeErro, urlDeMidia, type Canal, type Estilo, type Estimativa, type Nicho, type Perfil,
         type SugestaoDeCanal, type Video, type Voz } from "../api/cliente";
import { ApagarDoPainel, type OQueApagar } from "./Apagar";
import { ListaDePesquisas, PesquisaDeNichos } from "./PesquisaDeNichos";
import { Area, IconeDoFormato, Janela, NOME_DO_FORMATO, type Formato } from "./Basicos";
import { TrazerRomaEmMapas } from "./TrazerRomaEmMapas";

type Props = { perfil: Perfil; estilos: Estilo[]; selecionado: Canal | null; video?: Video | null; aoSelecionar: (c: Canal | null) => void;
                aoAbrirVideo?: (canalId: number, videoId: number) => void };  // tarefa 120: o vídeo que nasceu de um vídeo de sucesso

export function Estudio({ perfil, estilos, selecionado, video = null, aoSelecionar, aoAbrirVideo }: Props) {
  const [nichos, setNichos] = useState<Nicho[] | null>(null);
  const [erro, setErro] = useState("");
  const [novoNicho, setNovoNicho] = useState(false);
  const [novoCanalEm, setNovoCanalEm] = useState<Nicho | null>(null);
  const [sugestao, setSugestao] = useState<SugestaoDeCanal | null>(null);
  const [pesquisa, setPesquisa] = useState<number | null>(null);
  const [banco, setBanco] = useState(false);  // tarefa 25: o banco de assets do perfil
  const [pesquisas, setPesquisas] = useState(false);
  const [apagando, setApagando] = useState<OQueApagar | null>(null);
  const [pesquisaNoNicho, setPesquisaNoNicho] = useState<Nicho | null>(null);
  const [fechados, setFechados] = useState<Set<number>>(new Set());

  const carregar = useCallback(async () => {
    const { data, error } = await api.GET("/api/perfis/{perfil_id}/estudio", { params: { path: { perfil_id: perfil.id } } });
    if (error) setErro(mensagemDeErro(error));
    else setNichos(data.nichos);
  }, [perfil.id]);

  useEffect(() => { carregar(); }, [carregar]);
  // o nicho do canal escolhido fica aberto: dá para ver onde você está mesmo depois de fechar a setinha
  const nichoAtivo = nichos?.find((n) => n.canais?.some((c) => c.id === selecionado?.id))?.id;
  useEffect(() => {
    if (nichoAtivo !== undefined) setFechados((f) => { if (!f.has(nichoAtivo)) return f; const n = new Set(f); n.delete(nichoAtivo); return n; });
  }, [nichoAtivo, selecionado?.id]);

  const alternar = (id: number) =>
    setFechados((f) => { const n = new Set(f); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  return (
    <Area nome="Estúdio" classe="estudio" extras={
      <span className="acoes-topo">
        <button className="botao icone" title="Banco de assets do perfil: imagens, fotos e músicas já usadas" onClick={() => setBanco(true)}><Images size={15} /></button>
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
            <div className={n.id === nichoAtivo ? "linha-arvore nicho contem-ativo" : "linha-arvore nicho"}>
              <button className="sem-borda" onClick={() => alternar(n.id)} aria-expanded={!fechados.has(n.id)}>
                <ChevronDown size={14} className={fechados.has(n.id) ? "girado" : ""} />
                <Folder size={14} /> <span className="texto-cortado" title={n.pasta}>{n.nome}</span>
              </button>
              <span className="acoes-linha">
                <button className="botao icone mini" title="Novo canal" onClick={() => setNovoCanalEm(n)}><Plus size={13} /></button>
                <button className="botao icone mini" title="Pesquisar canais modelo neste nicho" onClick={() => setPesquisaNoNicho(n)}><Search size={13} /></button>
                <button className="botao icone mini" title="Abrir pasta" onClick={() => abrirPasta(n.pasta)}><FolderOpen size={13} /></button>
                <button className="botao icone mini" title="Apagar o nicho" onClick={() => setApagando({ tipo: "nicho", id: n.id, nome: n.nome, sua: !!n.adotada, canais: n.canais?.length ?? 0 })}>
                  <Trash2 size={13} /></button>
              </span>
            </div>
            {!fechados.has(n.id) && n.canais?.map((c) => (
              <div key={c.id} className="no-canal">
              <div className={selecionado?.id !== c.id ? "linha-arvore canal" : video ? "linha-arvore canal contem-ativo" : "linha-arvore canal ativo"}
                   aria-current={selecionado?.id === c.id && !video ? "true" : undefined}>
                <button className="sem-borda canal-botao" onClick={() => aoSelecionar(c)}>
                  <span className="numero numeros">{doisDigitos(c.numero)}</span>
                  <span className="texto-cortado">{c.nome}</span>
                </button>
                <span className="selo" role="img" title={NOME_DO_FORMATO[c.formato]} aria-label={NOME_DO_FORMATO[c.formato]}>
                  <IconeDoFormato formato={c.formato} tamanho={13} /></span>
                <span className="acoes-linha">
                  <button className="botao icone mini" title="Apagar o canal" onClick={() => setApagando({ tipo: "canal", id: c.id, nome: c.nome })}>
                    <Trash2 size={13} /></button>
                </span>
              </div>
              {selecionado?.id === c.id && video && (  // o vídeo aberto no Monitor, embaixo do canal dele
                <div className="linha-arvore video ativo" aria-current="true" title={video.titulo}>
                  <span className="numero numeros">{doisDigitos(video.numero)}</span>
                  <span className="texto-cortado">{video.titulo}</span>
                </div>
              )}
              </div>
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
      {apagando && <ApagarDoPainel alvo={apagando} aoFechar={() => setApagando(null)}
                                   aoApagado={() => { setApagando(null); if (apagando.tipo !== "video") aoSelecionar(null); carregar(); }} />}
      {pesquisaNoNicho && <PesquisarNoNicho nicho={pesquisaNoNicho} perfil={perfil} aoFechar={() => setPesquisaNoNicho(null)}
                                            aoPesquisar={(id) => { setPesquisaNoNicho(null); setPesquisa(id); }} />}
      {banco && <BancoDeAssets perfil={perfil} aoFechar={() => setBanco(false)} />}
      {pesquisas && <ListaDePesquisas perfil={perfil} aoFechar={() => setPesquisas(false)} aoAbrir={(id) => { setPesquisas(false); setPesquisa(id); }} />}
      {pesquisa !== null && (
        <PesquisaDeNichos pesquisaId={pesquisa} nichos={nichos ?? []} aoFechar={() => setPesquisa(null)}
                          aoEscolhido={(nicho, s) => { setPesquisa(null); carregar(); setSugestao(s); setNovoCanalEm(nicho); }}
                          aoCriado={(canal, v) => { setPesquisa(null); carregar(); if (aoAbrirVideo) aoAbrirVideo(canal.id, v.id); else aoSelecionar(canal); }}
                          aoPesquisarDeNovo={async (antiga) => {
                            const body = { tema: antiga.tema, janela_dias: antiga.janela_dias };
                            const { data } = antiga.nicho_id
                              ? await api.POST("/api/nichos/{nicho_id}/pesquisas", { params: { path: { nicho_id: antiga.nicho_id } }, body })
                              : await api.POST("/api/perfis/{perfil_id}/pesquisas", { params: { path: { perfil_id: perfil.id } }, body });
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

const IDIOMAS = [["en", "Inglês"], ["es", "Espanhol"], ["de", "Alemão"], ["fr", "Francês"]] as const;

/** Tema, idiomas e janela da pesquisa, com a estimativa de cota antes de começar. */
function FormularioDaPesquisa({ perfil, nicho, aoVoltar, aoPesquisar }: {
  perfil: Perfil; nicho?: Nicho; aoVoltar: () => void; aoPesquisar: (pesquisaId: number) => void;
}) {
  const [tema, setTema] = useState("");
  // tarefa 42: a pergunta antes de pesquisar (pedido do Wedson): a visão geral de todos os temas, ou um nicho
  const [modo, setModo] = useState<"geral" | "nicho">(nicho ? "nicho" : "geral");
  const [idiomas, setIdiomas] = useState<string[]>([]);
  const [janela, setJanela] = useState(12);
  const [estimativa, setEstimativa] = useState<Estimativa | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  useEffect(() => {
    const id = window.setTimeout(async () => {
      const { data } = await api.GET("/api/perfis/{perfil_id}/pesquisas/estimativa",
        { params: { path: { perfil_id: perfil.id }, query: { tema: modo === "geral" ? "" : tema, idiomas: idiomas.join(",") } } });
      setEstimativa(data ?? null);
    }, 300);
    return () => window.clearTimeout(id);
  }, [tema, modo, idiomas, perfil.id]);
  const pesquisar = async () => {
    setEnviando(true);
    const body = { tema: modo === "geral" ? "" : tema, janela_dias: Math.min(15, Math.max(7, janela)),
                   idiomas: idiomas.length ? (idiomas as ("en" | "es" | "de" | "fr")[]) : null };
    const { data, error } = nicho
      ? await api.POST("/api/nichos/{nicho_id}/pesquisas", { params: { path: { nicho_id: nicho.id } }, body })
      : await api.POST("/api/perfis/{perfil_id}/pesquisas", { params: { path: { perfil_id: perfil.id } }, body });
    setEnviando(false);
    if (error || !data) { setErro(mensagemDeErro(error)); return; }
    aoPesquisar(data.id);
  };
  return (
    <div className="formulario-janela">
      {!nicho && (
        <div className="campo">
          <span>O que você quer pesquisar?</span>
          <div className="escolha-jeito" role="radiogroup" aria-label="Geral ou um nicho">
            <label>
              <input type="radio" name="modo-da-pesquisa" checked={modo === "geral"} onChange={() => setModo("geral")} />
              <span><strong>Geral</strong> todos os temas (jogos, história, curiosidades, ciência, finanças e mais): a visão ampla
                dos nichos quentes e aquecidos agora</span>
            </label>
            <label>
              <input type="radio" name="modo-da-pesquisa" checked={modo === "nicho"} onChange={() => setModo("nicho")} />
              <span><strong>Um nicho</strong> só o tema que você digitar: mais fundo nele</span>
            </label>
          </div>
        </div>
      )}
      {modo === "nicho" && (
        <label className="campo"><span>Tema do nicho</span>
          <input className="entrada" value={tema} onChange={(e) => setTema(e.target.value)} autoFocus maxLength={300}
                 placeholder="Em inglês ou espanhol, separado por vírgula: gta 6, roman empire, bible stories" /></label>
      )}
      <div className="campo">
        <span>Idiomas dos canais gringos (nenhum marcado: {modo === "nicho" ? "inglês e espanhol" : "os quatro"})</span>
        <div className="linha">
          {IDIOMAS.map(([codigo, nome]) => (
            <label key={codigo} className="marcador">
              <input type="checkbox" checked={idiomas.includes(codigo)}
                     onChange={(e) => setIdiomas((l) => (e.target.checked ? [...l, codigo] : l.filter((x) => x !== codigo)))} /> {nome}
            </label>
          ))}
        </div>
      </div>
      <label className="campo"><span>Canais criados nos últimos (dias, de 7 a 15)</span>
        <input className="entrada curta" type="number" min={7} max={15} value={janela} onChange={(e) => setJanela(Number(e.target.value) || 12)} /></label>
      {estimativa && (
        <p className="dica">{estimativa.so_ytdlp
          ? "Sem a chave do YouTube (ou sem cota hoje): a pesquisa vai só pelo yt-dlp e não confere a data de criação dos canais."
          : `Vai usar cerca de ${estimativa.unidades.toLocaleString("pt-BR")} unidades da cota do YouTube (livres hoje: ${estimativa.cota_livre.toLocaleString("pt-BR")}). O Claude julga os canais e junta em nichos no fim.`}
          {modo === "geral" && " A geral olha dezenas de temas e leva uns 5 a 10 minutos: pode fechar a janela, ela continua."}</p>
      )}
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aoVoltar}>Voltar</button>
        <button className="botao principal" disabled={enviando || (modo === "nicho" && !tema.trim())} onClick={pesquisar}><Search size={14} /> Pesquisar</button>
      </div>
    </div>
  );
}

/** A pesquisa de canais modelo dentro de um nicho que já existe: fica guardada na pasta dele. */
function PesquisarNoNicho({ nicho, perfil, aoFechar, aoPesquisar }: { nicho: Nicho; perfil: Perfil; aoFechar: () => void; aoPesquisar: (id: number) => void }) {
  return (
    <Janela titulo={`Pesquisar canais modelo em ${nicho.nome}`} aoFechar={aoFechar} larga>
      <FormularioDaPesquisa perfil={perfil} nicho={nicho} aoVoltar={aoFechar} aoPesquisar={aoPesquisar} />
    </Janela>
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
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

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
            <span>Com a referência que você já tem, ou pela pesquisa dos nichos quentes e aquecidos dos últimos 12 dias.</span>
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
      {caminho === "pesquisa" && <FormularioDaPesquisa perfil={perfil} aoVoltar={voltar("novo")} aoPesquisar={aoPesquisar} />}
    </Janela>
  );
}

/** O canal é brasileiro: as vozes em português vêm primeiro; as outras ficam num "mais opções". */
const emPortugues = (v: Pick<Voz, "idioma">) => /portug/i.test(v.idioma ?? "") || /^pt([-_ ]|$)/i.test(v.idioma ?? "");

function LinhaDaVoz({ v, escolhida, aoEscolher, aoOuvir }: { v: Voz; escolhida: boolean; aoEscolher: (id: string) => void; aoOuvir: (id: string) => void }) {
  return (
    <div className="voz-linha">
      <button type="button" role="radio" aria-checked={escolhida} className="voz" onClick={() => aoEscolher(v.id)}>
        {v.nome}{v.idioma ? <small> {v.idioma}</small> : null}
      </button>
      <button type="button" className="botao" onClick={() => aoOuvir(v.id)} aria-label={`Ouvir a voz ${v.nome}`}>
        <Volume2 size={14} /> Ouvir
      </button>
    </div>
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
  const [estudar, setEstudar] = useState(true);
  const [tipoImagem, setTipoImagem] = useState<"" | "pintura" | "gravura" | "foto">("");
  const audio = useRef<HTMLAudioElement>(null);

  const carregarVozes = useCallback(async () => {
    setAvisoVoz("");
    const { data, error } = await api.GET("/api/vozes");
    if (error) { setVozes(null); setAvisoVoz(mensagemDeErro(error)); return; }
    setVozes(data);
    setVoz((atual) => atual || (data.find(emPortugues) ?? data[0])?.id || "");
  }, []);

  useEffect(() => {
    carregarVozes();
  }, [carregarVozes]);

  // estilo escolhido que não serve no formato novo deixa de valer; com um estilo só que funciona, ele já vem marcado
  const usaveis = useMemo(() => estilos.filter((e) => e.disponivel && e.formatos.includes(formato)), [estilos, formato]);
  const outros = estilos.filter((e) => !usaveis.includes(e));
  const vozDeFora = !!vozes?.some((v) => v.id === voz && !emPortugues(v));
  useEffect(() => {
    const e = estilos.find((x) => x.id === estilo);
    if (e && !e.formatos.includes(formato)) setEstilo("");
    else if (!estilo && usaveis.length === 1) setEstilo(usaveis[0].id);
  }, [formato, estilo, estilos, usaveis]);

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
      body: { nome, canal_modelo: modelo, formato, estilo, voz: v, estudar, ...(estilo === "documentario" && tipoImagem ? { tipo_imagem: tipoImagem } : {}) },
    });
    if (error || !data) setErro(mensagemDeErro(error));
    else aoCriar(data);
  };

  return (
    <Janela titulo={`Novo canal em ${nicho.nome}`} aoFechar={aoFechar} larga>
      <form className="formulario-janela" onSubmit={criar}>
        <p className="dica">
          Um canal é um canal do YouTube que o painel vai alimentar. Para fazer um vídeo num canal que já existe, feche esta
          janela e escolha o canal no Estúdio, à esquerda: as pautas e os vídeos dele aparecem no Monitor.
        </p>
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
            {usaveis.map((e) => (
              <button key={e.id} type="button" role="radio" aria-checked={estilo === e.id} className="estilo" onClick={() => setEstilo(e.id)}>
                <strong>{e.nome}</strong>
                <span>{e.descricao}</span>
              </button>
            ))}
          </div>
          {outros.length > 0 && (
            <details className="mais-opcoes">
              <summary>Outros estilos ({outros.length}): chegam depois ou são de outro formato</summary>
              <div className="estilos">
                {outros.map((e) => (
                  <button key={e.id} type="button" disabled className="estilo">
                    <strong>{e.nome}</strong>
                    <span>{e.descricao}</span>
                    <em>{e.disponivel ? `Só no formato ${e.formatos.map((f) => NOME_DO_FORMATO[f]).join(" ou ")}.` : e.motivo}</em>
                  </button>
                ))}
              </div>
            </details>
          )}
        </div>
        {estilo === "documentario" && (
          <label className="campo">
            <span>Tipo de imagem (um só: misturar tipos foi o que reprovou o Vídeo 01)</span>
            <select className="entrada" value={tipoImagem} onChange={(e) => setTipoImagem(e.target.value as typeof tipoImagem)}>
              <option value="">Escolha</option>
              <option value="pintura">Pintura</option>
              <option value="gravura">Gravura</option>
              <option value="foto">Foto</option>
            </select>
          </label>
        )}
        <div className="campo">
          <span>Voz do canal</span>
          {vozes ? (
            <>
              <div className="vozes" role="radiogroup">
                {vozes.filter(emPortugues).map((v) => <LinhaDaVoz key={v.id} v={v} escolhida={voz === v.id} aoEscolher={setVoz} aoOuvir={ouvir} />)}
              </div>
              {vozes.some((v) => !emPortugues(v)) && (
                <details className="mais-opcoes" open={vozDeFora}>
                  <summary>Vozes em outras línguas ({vozes.filter((v) => !emPortugues(v)).length})</summary>
                  <div className="vozes" role="radiogroup">
                    {vozes.filter((v) => !emPortugues(v)).map((v) => <LinhaDaVoz key={v.id} v={v} escolhida={voz === v.id} aoEscolher={setVoz} aoOuvir={ouvir} />)}
                  </div>
                </details>
              )}
            </>
          ) : (
            <div className="linha aviso-linha">
              <span>{avisoVoz || "Carregando as vozes do VoiceStudio..."}</span>
              <button type="button" className="botao" onClick={carregarVozes}><RefreshCw size={14} /> Tentar de novo</button>
            </div>
          )}
          <audio ref={audio} hidden />
        </div>
        <label className="marcador">
          <input type="checkbox" checked={estudar} onChange={(e) => setEstudar(e.target.checked)} />
          Estudar o canal modelo agora: o micropúblico e o formato (etapas 3 e 4) entram na fila
        </label>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="botao principal"
                  disabled={!nome.trim() || !modelo.trim() || !estilo || !voz || (estilo === "documentario" && !tipoImagem)}>Criar canal</button>
        </div>
      </form>
    </Janela>
  );
}
