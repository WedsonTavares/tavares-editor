import { Trash2 } from "lucide-react";
import { useState } from "react";
import { api, mensagemDeErro } from "../api/cliente";
import { Janela } from "./Basicos";

export type OQueApagar =
  | { tipo: "nicho"; id: number; nome: string; sua: boolean; canais: number }
  | { tipo: "canal"; id: number; nome: string }
  | { tipo: "video"; id: number; nome: string };

const ROTULO = { nicho: "o nicho", canal: "o canal", video: "o vídeo" };

/** Confirma antes de apagar. A pasta vai para a Lixeira (dá para recuperar) ou fica; a que já era sua nunca vai. */
export function ApagarDoPainel({ alvo, aoApagado, aoFechar }: { alvo: OQueApagar; aoApagado: () => void; aoFechar: () => void }) {
  const [apagando, setApagando] = useState(false);
  const [erro, setErro] = useState("");
  const [aviso, setAviso] = useState("");

  const apagar = async (lixeira: boolean) => {
    setApagando(true);
    const opcoes = { params: { query: { lixeira } } };
    const { data, error } = alvo.tipo === "nicho"
      ? await api.DELETE("/api/nichos/{nicho_id}", { params: { path: { nicho_id: alvo.id }, query: { lixeira } } })
      : alvo.tipo === "canal"
        ? await api.DELETE("/api/canais/{canal_id}", { params: { path: { canal_id: alvo.id }, query: opcoes.params.query } })
        : await api.DELETE("/api/videos/{video_id}", { params: { path: { video_id: alvo.id }, query: opcoes.params.query } });
    setApagando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    if (data?.aviso) { setAviso(data.aviso); return; }
    aoApagado();
  };

  const sua = alvo.tipo === "nicho" && alvo.sua;
  const oQueSai = alvo.tipo === "nicho"
    ? `Sai do painel o nicho ${alvo.nome}${alvo.canais ? `, com ${alvo.canais === 1 ? "o canal" : `os ${alvo.canais} canais`} e os vídeos de dentro` : ""}.`
    : alvo.tipo === "canal" ? `Sai do painel o canal ${alvo.nome}, com os vídeos de dentro.` : `Sai do painel o vídeo ${alvo.nome}.`;

  return (
    <Janela titulo={`Apagar ${ROTULO[alvo.tipo]} ${alvo.nome}?`} aoFechar={aoFechar} papel="alertdialog">
      <p>{oQueSai}</p>
      {sua ? (
        <p className="dica">A pasta deste nicho já era sua antes do painel: ela fica onde está, com tudo o que você pôs nela. Só os canais que o painel criou dentro dela vão para a Lixeira.</p>
      ) : (
        <p className="dica">A pasta pode ir para a Lixeira do Windows (dá para recuperar de lá) ou ficar onde está.</p>
      )}
      {aviso && <p className="aviso-linha">{aviso}</p>}
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aviso ? aoApagado : aoFechar}>{aviso ? "Fechar" : "Cancelar"}</button>
        {!aviso && !sua && <button className="botao" disabled={apagando} onClick={() => apagar(false)}>Só tirar do painel</button>}
        {!aviso && (
          <button className="botao perigo" disabled={apagando} onClick={() => apagar(true)}>
            <Trash2 size={14} /> {sua ? "Tirar do painel" : "Apagar e mandar para a Lixeira"}
          </button>
        )}
      </div>
    </Janela>
  );
}
