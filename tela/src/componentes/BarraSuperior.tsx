import { AudioLines, Power, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type Perfil } from "../api/cliente";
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

type Props = { perfil: Perfil; aoTrocarPerfil: () => void; aoFechar: () => void };

export function BarraSuperior({ perfil, aoTrocarPerfil, aoFechar }: Props) {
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
      <div className="perfil-chip" title={perfil.pasta_estudio}>
        <Avatar nome={perfil.nome} />
        {perfil.nome}
      </div>
      <button className="botao" onClick={aoTrocarPerfil}><Users size={14} /> Trocar perfil</button>
      <button className="botao perigo" onClick={aoFechar}><Power size={14} /> Fechar painel</button>
    </header>
  );
}
