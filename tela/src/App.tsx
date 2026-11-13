import { useEffect, useState } from "react";
import { api, mensagemDeErro, token, type Canal, type Estilo, type Perfil, type Video } from "./api/cliente";
import { BarraSuperior } from "./componentes/BarraSuperior";
import { Dialogo } from "./componentes/Basicos";
import { Fila, Inspetor, Monitor, useFila } from "./componentes/Areas";
import { Estudio } from "./componentes/Estudio";
import { PainelDesligado } from "./componentes/PainelDesligado";
import { QuemEstaUsando } from "./componentes/QuemEstaUsando";
import { type Medidas, useEscala, useMedidas } from "./layout";

const CHAVE_PERFIL = "tavares-perfil";
const SINAL_MS = 5000;

/** Sinal de vida enquanto a janela está aberta, mesmo minimizada (o Worker não é freado pelo Chrome). */
function useSinalDeVida(aoPerder: () => void) {
  useEffect(() => {
    const worker = new Worker(new URL("./sinal-de-vida.worker.ts", import.meta.url), { type: "module" });
    let falhas = 0;
    worker.onmessage = (e: MessageEvent<boolean>) => {
      falhas = e.data ? 0 : falhas + 1;
      if (falhas >= 2) aoPerder();
    };
    worker.postMessage({ token, intervaloMs: SINAL_MS });
    // Segurar uma trava da página evita que o Chrome a congele quando fica muito tempo em segundo plano.
    let soltar: () => void = () => undefined;
    navigator.locks?.request("tavares-editor-aberto", () => new Promise<void>((ok) => { soltar = ok; }));
    return () => { worker.terminate(); soltar(); };
  }, [aoPerder]);
}

/** O tamanho útil da janela, em pixels da tela já com o zoom do painel. */
function useTamanhoDaJanela(escala: number) {
  const medir = () => ({ largura: window.innerWidth / escala, altura: window.innerHeight / escala });
  const [tamanho, setTamanho] = useState(medir);
  useEffect(() => {
    const aoMudar = () => setTamanho(medir());
    aoMudar();
    window.addEventListener("resize", aoMudar);
    return () => window.removeEventListener("resize", aoMudar);
  }, [escala]); // eslint-disable-line react-hooks/exhaustive-deps
  return tamanho;
}

const MONITOR_MINIMO = 420;
const AREA_MINIMA = 200;

/** As medidas que cabem: se a janela encolher, Estúdio, Inspetor e Fila encolhem na proporção, e o Monitor nunca some. */
function medidasQueCabem(m: Medidas, largura: number, altura: number): Medidas {
  const lados = m.estudio + m.inspetor;
  const sobra = largura - MONITOR_MINIMO - 10;
  const fator = lados > sobra ? Math.max(sobra, 380) / lados : 1;
  return { estudio: Math.round(m.estudio * fator), inspetor: Math.round(m.inspetor * fator),
           fila: Math.round(Math.min(m.fila, Math.max(110, altura - 44 - AREA_MINIMA - 5))) };
}

function Divisoria({ area, orientacao, rotulo, aoArrastar, aoTeclar, aoRestaurar }: {
  area: string; orientacao: "vertical" | "horizontal"; rotulo: string;
  aoArrastar: (e: React.PointerEvent<HTMLElement>) => void; aoTeclar: (e: React.KeyboardEvent) => void; aoRestaurar: () => void;
}) {
  return (
    <div role="separator" aria-orientation={orientacao} aria-label={rotulo} tabIndex={0} className={`divisoria ${orientacao}`}
         style={{ gridArea: area }} onPointerDown={aoArrastar} onKeyDown={aoTeclar} onDoubleClick={aoRestaurar}
         title="Arraste para mudar o tamanho. Dois cliques voltam ao tamanho padrão." />
  );
}

function lerPerfilDaSessao(): Perfil | null {
  try {
    return JSON.parse(sessionStorage.getItem(CHAVE_PERFIL) ?? "null");
  } catch {
    return null;
  }
}

const aoPerderOServidor = (setDesligado: (v: boolean) => void) => () => setDesligado(true);

export default function App() {
  const [perfil, setPerfil] = useState<Perfil | null>(lerPerfilDaSessao);
  const [desligado, setDesligado] = useState(false);
  const [reabrindo, setReabrindo] = useState(false);  // 13/11: depois do Atualizar, o painel abre de novo sozinho
  const [confirmarFechar, setConfirmarFechar] = useState(false);
  const [canal, setCanal] = useState<Canal | null>(null);
  const [video, setVideo] = useState<Video | null>(null);
  const fila = useFila();
  const ativos = fila?.itens.filter((i) => i.estado === "na_fila" || i.estado === "rodando").length ?? 0;
  const [estilos, setEstilos] = useState<Estilo[]>([]);
  const [aoPerder] = useState(() => aoPerderOServidor(setDesligado));
  const [escala, setEscala] = useEscala();
  const layout = useMedidas(escala);
  const { largura, altura } = useTamanhoDaJanela(escala);
  const m = medidasQueCabem(layout.medidas, largura, altura);
  useSinalDeVida(aoPerder);

  useEffect(() => { api.GET("/api/estilos").then(({ data }) => setEstilos(data ?? [])); }, []);

  const escolher = (p: Perfil | null) => {
    if (p) sessionStorage.setItem(CHAVE_PERFIL, JSON.stringify(p));
    else sessionStorage.removeItem(CHAVE_PERFIL);
    setCanal(null);
    setVideo(null);
    setPerfil(p);
  };

  const fechar = async () => {
    setConfirmarFechar(false);
    await api.POST("/api/fila/pausar").catch(() => undefined);
    await api.POST("/api/sistema/fechar").catch(() => undefined);
    setDesligado(true);
    window.close();
  };

  /** 13/11, pedido do Wedson ("sempre que atualizar, abra de novo sozinho"): o servidor fecha e o ABRIR_PAINEL.bat abre a
   *  versão nova numa janela nova. Devolve o motivo, se não deu (uma etapa rodando, por exemplo). */
  const reabrir = async (): Promise<string | null> => {
    const { error } = await api.POST("/api/sistema/reiniciar");
    if (error) return mensagemDeErro(error);
    setReabrindo(true);
    setDesligado(true);
    setTimeout(() => window.close(), 600);
    return null;
  };

  /** O aviso "pergunta esperando" da barra abre o vídeo: o Inspetor mostra a Conversa com as perguntas (tarefa 29). */
  const abrirVideo = async (canalId: number, videoId: number | null) => {  // sem vídeo: a pergunta é de uma etapa do canal
    if (!perfil) return;
    const [{ data: estudio }, { data: videos }] = await Promise.all([
      api.GET("/api/perfis/{perfil_id}/estudio", { params: { path: { perfil_id: perfil.id } } }),
      api.GET("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canalId } } }),
    ]);
    const c = estudio?.nichos.flatMap((n) => n.canais ?? []).find((x) => x.id === canalId);
    const v = videos?.find((x) => x.id === videoId) ?? null;
    if (c && (v || videoId === null)) { setCanal(c); setVideo(v); }
  };

  if (desligado) return <PainelDesligado reabrindo={reabrindo} />;
  if (!perfil) return <QuemEstaUsando aoEscolher={escolher} />;

  return (
    <div className="app" style={{
      gridTemplateColumns: `${m.estudio}px 5px minmax(0, 1fr) 5px ${m.inspetor}px`,
      gridTemplateRows: `44px minmax(0, 1fr) 5px ${m.fila}px`,
    }}>
      <BarraSuperior perfil={perfil} fila={fila} escala={escala} aoMudarEscala={setEscala}
                     aoTrocarPerfil={() => escolher(null)} aoFechar={() => setConfirmarFechar(true)} aoAbrirVideo={abrirVideo}
                     aoFecharDeVez={fechar} aoReabrir={reabrir} />
      <Estudio perfil={perfil} estilos={estilos} selecionado={canal} video={video} aoSelecionar={(c) => { setCanal(c); setVideo(null); }} />
      <Divisoria area="div-estudio" orientacao="vertical" rotulo="Largura do Estúdio"
                 aoArrastar={(e) => layout.arrastar("estudio", e)} aoTeclar={(e) => layout.teclado("estudio", e)}
                 aoRestaurar={() => layout.restaurar("estudio")} />
      <Monitor canal={canal} video={video} aoEscolherVideo={setVideo} />
      <Divisoria area="div-inspetor" orientacao="vertical" rotulo="Largura do Inspetor"
                 aoArrastar={(e) => layout.arrastar("inspetor", e)} aoTeclar={(e) => layout.teclado("inspetor", e)}
                 aoRestaurar={() => layout.restaurar("inspetor")} />
      <Inspetor canal={canal} video={video} estilos={estilos} aoMudarCanal={setCanal} />
      <Divisoria area="div-fila" orientacao="horizontal" rotulo="Altura da Fila"
                 aoArrastar={(e) => layout.arrastar("fila", e)} aoTeclar={(e) => layout.teclado("fila", e)}
                 aoRestaurar={() => layout.restaurar("fila")} />
      <Fila fila={fila} video={video} canal={canal} />
      {confirmarFechar && (
        <Dialogo
          titulo={ativos ? `Tem ${ativos} ${ativos === 1 ? "item" : "itens"} na fila. Pausar e fechar?` : "Fechar o painel?"}
          texto={(ativos ? "A fila pausa, e o que estava rodando volta para a fila na próxima abertura. " : "") + "Para voltar, use o atalho Tavares Editor da Área de Trabalho."}
          confirmar={ativos ? "Pausar e fechar" : "Fechar painel"}
          aoConfirmar={fechar}
          aoCancelar={() => setConfirmarFechar(false)}
        />
      )}
    </div>
  );
}
