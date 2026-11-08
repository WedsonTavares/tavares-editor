import { useEffect, useState } from "react";
import { api, token, type Canal, type Estilo, type Perfil, type Video } from "./api/cliente";
import { BarraSuperior } from "./componentes/BarraSuperior";
import { Dialogo } from "./componentes/Basicos";
import { Fila, Inspetor, Monitor, useFila } from "./componentes/Areas";
import { Estudio } from "./componentes/Estudio";
import { PainelDesligado } from "./componentes/PainelDesligado";
import { QuemEstaUsando } from "./componentes/QuemEstaUsando";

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

function useJanelaEstreita() {
  const consulta = "(max-width: 1180px)";
  const [estreita, setEstreita] = useState(() => window.matchMedia(consulta).matches);
  useEffect(() => {
    const m = window.matchMedia(consulta);
    const aoMudar = () => setEstreita(m.matches);
    m.addEventListener("change", aoMudar);
    return () => m.removeEventListener("change", aoMudar);
  }, []);
  return estreita;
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
  const [confirmarFechar, setConfirmarFechar] = useState(false);
  const [aba, setAba] = useState<"inspetor" | "fila">("inspetor");
  const [canal, setCanal] = useState<Canal | null>(null);
  const [video, setVideo] = useState<Video | null>(null);
  const fila = useFila();
  const ativos = fila?.itens.filter((i) => i.estado === "na_fila" || i.estado === "rodando").length ?? 0;
  const [estilos, setEstilos] = useState<Estilo[]>([]);
  const [aoPerder] = useState(() => aoPerderOServidor(setDesligado));
  const estreita = useJanelaEstreita();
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

  if (desligado) return <PainelDesligado />;
  if (!perfil) return <QuemEstaUsando aoEscolher={escolher} />;

  return (
    <div className={estreita ? "app estreita" : "app"}>
      <BarraSuperior perfil={perfil} fila={fila} aoTrocarPerfil={() => escolher(null)} aoFechar={() => setConfirmarFechar(true)} />
      <Estudio perfil={perfil} estilos={estilos} selecionado={canal} aoSelecionar={(c) => { setCanal(c); setVideo(null); }} />
      <Monitor canal={canal} video={video} aoEscolherVideo={setVideo} />
      {estreita ? (
        <section className="abas-baixo" aria-label="Inspetor e fila">
          <nav role="tablist">
            <button role="tab" aria-selected={aba === "inspetor"} onClick={() => setAba("inspetor")}>Inspetor</button>
            <button role="tab" aria-selected={aba === "fila"} onClick={() => setAba("fila")}>Fila</button>
          </nav>
          {aba === "inspetor" ? <Inspetor canal={canal} video={video} estilos={estilos} semTopo /> : <Fila fila={fila} semTopo />}
        </section>
      ) : (
        <>
          <Inspetor canal={canal} video={video} estilos={estilos} />
          <Fila fila={fila} />
        </>
      )}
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
