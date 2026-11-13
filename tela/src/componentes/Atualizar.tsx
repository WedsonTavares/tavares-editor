import { CloudDownload, Power } from "lucide-react";
import { useState } from "react";
import { api, mensagemDeErro, type AtualizacaoAplicada, type NovidadesDoPainel } from "../api/cliente";
import { Janela } from "./Basicos";

/** O que mudou no GitHub, e o Aplicar (só avança; o estúdio e os dados não são tocados). */
export function Atualizar({ novidades, aoProcurar, aoFecharPainel, aoReabrir, aoFechar }: {
  novidades: NovidadesDoPainel | null; aoProcurar: () => void; aoFecharPainel: () => void;
  aoReabrir: () => Promise<string | null>; aoFechar: () => void;
}) {
  const [aplicando, setAplicando] = useState(false);
  const [aplicada, setAplicada] = useState<AtualizacaoAplicada | null>(null);
  const [erro, setErro] = useState("");
  const [naoReabriu, setNaoReabriu] = useState("");  // 13/11: o motivo, se o painel não pôde abrir de novo sozinho

  const aplicar = async () => {
    setAplicando(true);
    const { data, error } = await api.POST("/api/atualizacao/aplicar");
    setAplicando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setErro("");
    setAplicada(data);
    aoProcurar();  // o botão da barra deixa de avisar
    setNaoReabriu((await aoReabrir()) ?? "");  // 13/11: fecha e abre de novo sozinho, com a versão nova
  };

  if (aplicada) {
    const prepara = [aplicada.dependencias && "as bibliotecas do Python", aplicada.tela && "a tela"].filter(Boolean).join(" e ");
    return (
      <Janela titulo="Painel atualizado" aoFechar={aoFechar}>
        <p>{aplicada.commits === 1 ? "1 novidade aplicada." : `${aplicada.commits} novidades aplicadas.`} {naoReabriu
          ? "Feche e abra o painel para usar a versão nova. Até lá, a fila fica pausada."
          : "O painel fecha e abre de novo sozinho, já com a versão nova."}</p>
        {naoReabriu && <p className="erro-texto">Não deu para reabrir sozinho: {naoReabriu}</p>}
        {prepara && <p className="dica">Na próxima abertura, uma janelinha com a barra de progresso prepara {prepara}. Leva um ou dois minutos, só desta vez.</p>}
        {aplicada.guardadas && <p className="dica">Havia arquivo do painel mudado neste PC. A mudança ficou guardada em {aplicada.guardadas}, e o painel seguiu com a versão do GitHub.</p>}
        {naoReabriu && (
          <div className="acoes">
            <button className="botao principal" onClick={aoFecharPainel}><Power size={14} /> Fechar o painel agora</button>
          </div>
        )}
      </Janela>
    );
  }

  const commits = novidades?.commits ?? [];
  const mudancas = novidades?.mudancas_locais ?? [];
  return (
    <Janela titulo="Atualizar o painel" aoFechar={aoFechar} larga>
      {!novidades && <p className="dica">Procurando novidades no GitHub…</p>}
      {novidades?.erro && <p className="erro-texto">{novidades.erro}</p>}
      {novidades && !novidades.erro && commits.length === 0 && <p>O painel já está na versão mais nova.</p>}
      {commits.length > 0 && (
        <>
          <p className="dica">O que mudou desde a sua versão, do mais novo para o mais antigo:</p>
          <ul className="contas">
            {commits.map((c) => (
              <li key={c.hash} className="conta">
                <span className="conta-nome"><strong>{c.mensagem}</strong><small>{c.data}</small></span>
              </li>
            ))}
          </ul>
          <p className="dica">O estúdio, os vídeos, as contas e os dados não são tocados. A atualização só avança, sem apagar nada: se algum arquivo do painel foi mudado neste PC, ela guarda uma cópia antes.</p>
        </>
      )}
      {mudancas.length > 0 && <p className="aviso-linha">Arquivo do painel mudado neste PC: {mudancas.join(", ")}. Ao aplicar, o painel guarda uma cópia dessa mudança (nada se perde) e segue com a atualização.</p>}
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aoProcurar}>Procurar de novo</button>
        <button className="botao principal" disabled={commits.length === 0 || aplicando} onClick={aplicar}>
          <CloudDownload size={14} /> {aplicando ? "Aplicando…" : "Aplicar atualização"}
        </button>
      </div>
    </Janela>
  );
}
