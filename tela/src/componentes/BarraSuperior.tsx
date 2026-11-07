import { AudioLines, ListOrdered, Power, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type Perfil, type SituacaoDaFila } from "../api/cliente";
import { Avatar, Marca } from "./Basicos";

/** Situação do VoiceStudio, conferida a cada 30 s. */
function useVoiceStudio() {
  const [pronto, setPronto] = useState<boolean | null>(null);
  useEffect(() => {
    const conferir = () => api.GET("/api/vozes").then(({ response }) => setPronto(response.ok)).catch(() => setPronto(false));
    conferir();
    const id = window.setInterval(conferir, 30000);
    return () => window.clearInterval(id);
  }, []);
  return pronto;
}

type Props = { perfil: Perfil; fila: SituacaoDaFila | null; aoTrocarPerfil: () => void; aoFechar: () => void };

function resumoDaFila(fila: SituacaoDaFila) {
  const rodando = fila.itens.filter((i) => i.estado === "rodando").length;
  const esperando = fila.itens.filter((i) => i.estado === "na_fila").length;
  if (!rodando && !esperando) return "Fila vazia";
  const partes = [rodando && "1 rodando", esperando && `${esperando} na fila`].filter(Boolean).join(", ");
  return fila.pausada ? `Fila pausada: ${partes}` : partes;
}

export function BarraSuperior({ perfil, fila, aoTrocarPerfil, aoFechar }: Props) {
  const voicestudio = useVoiceStudio();
  return (
    <header className="barra">
      <Marca />
      <div className="espaco" />
      {voicestudio !== null && (
        <span className={voicestudio ? "situacao ok" : "situacao aviso"}
              title={voicestudio ? "VoiceStudio respondendo" : 'Abra o VoiceStudio e espere aparecer "Motor pronto".'}>
          <AudioLines size={14} /> {voicestudio ? "VoiceStudio pronto" : "VoiceStudio fechado"}
        </span>
      )}
      {fila && <span className={fila.pausada && fila.itens.some((i) => i.estado === "na_fila") ? "situacao aviso" : "situacao"}><ListOrdered size={14} /> {resumoDaFila(fila)}</span>}
      <div className="perfil-chip" title={perfil.pasta_estudio}>
        <Avatar nome={perfil.nome} />
        {perfil.nome}
      </div>
      <button className="botao" onClick={aoTrocarPerfil}><Users size={14} /> Trocar perfil</button>
      <button className="botao perigo" onClick={aoFechar}><Power size={14} /> Fechar painel</button>
    </header>
  );
}
