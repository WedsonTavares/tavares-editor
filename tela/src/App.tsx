import { useCallback, useEffect, useState } from "react";
import { api, type Perfil } from "./api/cliente";
import { BarraSuperior } from "./componentes/BarraSuperior";
import { Dialogo } from "./componentes/Dialogo";
import { Estudio, Fila, Inspetor, Monitor } from "./componentes/Areas";
import { PainelDesligado } from "./componentes/PainelDesligado";
import { QuemEstaUsando } from "./componentes/QuemEstaUsando";

const CHAVE_PERFIL = "tavares-perfil";
const SINAL_MS = 5000;

/** Manda sinal de vida enquanto a janela está aberta; se o servidor sumir, avisa. */
function useSinalDeVida(aoPerder: () => void) {
  useEffect(() => {
    let falhas = 0;
    const enviar = async () => {
      try {
        const { response } = await api.POST("/api/sinal-de-vida");
        falhas = response.ok ? 0 : falhas + 1;
      } catch {
        falhas += 1;
      }
      if (falhas >= 2) aoPerder();
    };
    enviar();
    const id = window.setInterval(enviar, SINAL_MS);
    return () => window.clearInterval(id);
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

export default function App() {
  const [perfil, setPerfil] = useState<Perfil | null>(lerPerfilDaSessao);
  const [desligado, setDesligado] = useState(false);
  const [confirmarFechar, setConfirmarFechar] = useState(false);
  const [aba, setAba] = useState<"inspetor" | "fila">("inspetor");
  const estreita = useJanelaEstreita();
  useSinalDeVida(useCallback(() => setDesligado(true), []));

  const escolher = (p: Perfil | null) => {
    if (p) sessionStorage.setItem(CHAVE_PERFIL, JSON.stringify(p));
    else sessionStorage.removeItem(CHAVE_PERFIL);
    setPerfil(p);
  };

  const fechar = async () => {
    setConfirmarFechar(false);
    await api.POST("/api/sistema/fechar").catch(() => undefined);
    setDesligado(true);
    window.close();
  };

  if (desligado) return <PainelDesligado />;
  if (!perfil) return <QuemEstaUsando aoEscolher={escolher} />;

  return (
    <div className={estreita ? "app estreita" : "app"}>
      <BarraSuperior perfil={perfil} aoTrocarPerfil={() => escolher(null)} aoFechar={() => setConfirmarFechar(true)} />
      <Estudio perfil={perfil} />
      <Monitor />
      {estreita ? (
        <section className="abas-baixo" aria-label="Inspetor e fila">
          <nav role="tablist">
            <button role="tab" aria-selected={aba === "inspetor"} onClick={() => setAba("inspetor")}>Inspetor</button>
            <button role="tab" aria-selected={aba === "fila"} onClick={() => setAba("fila")}>Fila</button>
          </nav>
          {aba === "inspetor" ? <Inspetor semTopo /> : <Fila semTopo />}
        </section>
      ) : (
        <>
          <Inspetor />
          <Fila />
        </>
      )}
      {confirmarFechar && (
        <Dialogo
          titulo="Fechar o painel?"
          texto="A fila pausa e o painel desliga. Para voltar, use o atalho Tavares Editor da Área de Trabalho."
          confirmar="Fechar painel"
          aoConfirmar={fechar}
          aoCancelar={() => setConfirmarFechar(false)}
        />
      )}
    </div>
  );
}
