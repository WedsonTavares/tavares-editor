import { useEffect } from "react";

type Props = {
  titulo: string;
  texto: string;
  confirmar: string;
  aoConfirmar: () => void;
  aoCancelar: () => void;
};

export function Dialogo({ titulo, texto, confirmar, aoConfirmar, aoCancelar }: Props) {
  useEffect(() => {
    const aoTecla = (e: KeyboardEvent) => e.key === "Escape" && aoCancelar();
    window.addEventListener("keydown", aoTecla);
    return () => window.removeEventListener("keydown", aoTecla);
  }, [aoCancelar]);

  return (
    <div className="fundo-dialogo" onClick={aoCancelar}>
      <div className="dialogo" role="alertdialog" aria-modal aria-labelledby="dialogo-titulo" onClick={(e) => e.stopPropagation()}>
        <h2 id="dialogo-titulo">{titulo}</h2>
        <p>{texto}</p>
        <div className="acoes">
          <button className="botao" onClick={aoCancelar}>Cancelar</button>
          <button className="botao principal" onClick={aoConfirmar} autoFocus>{confirmar}</button>
        </div>
      </div>
    </div>
  );
}
