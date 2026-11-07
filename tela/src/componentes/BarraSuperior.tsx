import { Clapperboard, Power, Users } from "lucide-react";
import type { Perfil } from "../api/cliente";

export function inicial(nome: string) {
  return nome.trim().charAt(0).toUpperCase() || "?";
}

type Props = { perfil: Perfil; aoTrocarPerfil: () => void; aoFechar: () => void };

export function BarraSuperior({ perfil, aoTrocarPerfil, aoFechar }: Props) {
  return (
    <header className="barra">
      <div className="marca">
        <span className="marca-icone" aria-hidden><Clapperboard size={14} strokeWidth={2.4} /></span>
        Tavares Editor
      </div>
      <div className="espaco" />
      <div className="perfil-chip" title={perfil.pasta_estudio}>
        <span className="avatar" aria-hidden>{inicial(perfil.nome)}</span>
        {perfil.nome}
      </div>
      <button className="botao" onClick={aoTrocarPerfil}>
        <Users size={14} /> Trocar perfil
      </button>
      <button className="botao perigo" onClick={aoFechar}>
        <Power size={14} /> Fechar painel
      </button>
    </header>
  );
}
