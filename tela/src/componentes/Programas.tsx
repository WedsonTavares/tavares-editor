import { Download, ExternalLink, Package, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, type AndamentoDaInstalacao as Andamento, type ListaDeProgramas as Lista,
         type SituacaoDoPrograma as Programa } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Dialogo, Janela } from "./Basicos";

const LINK_DO_WINGET = "https://apps.microsoft.com/detail/9NBLGGH4NNS1";

function selo(p: Programa) {
  if (p.situacao === "instalando") return { texto: "Instalando…", classe: "estado-rodando" };
  if (p.situacao === "instalado") return { texto: "Instalado", classe: "estado-concluida" };
  if (p.so_avisa) return { texto: "Não encontrado", classe: "estado-esperando_conta" };
  return { texto: "Falta", classe: "estado-falhou" };
}

/** O que o painel usa, a versão de cada programa e o Instalar (pelo winget, sempre com a sua confirmação). */
export function Programas({ aoFechar }: { aoFechar: () => void }) {
  const [lista, setLista] = useState<Lista | null>(null);
  const [conferindo, setConferindo] = useState(false);
  const [andamento, setAndamento] = useState<Andamento | null>(null);
  const [confirmar, setConfirmar] = useState<Programa | null>(null);
  const [erro, setErro] = useState("");

  const conferir = useCallback(async () => {
    setConferindo(true);
    const { data } = await api.GET("/api/programas");
    setConferindo(false);
    if (data) setLista(data);
  }, []);
  const verAndamento = useCallback(async () => {
    const { data } = await api.GET("/api/programas/instalacao");
    if (data) setAndamento(data);
  }, []);
  useEffect(() => { conferir(); verAndamento(); }, [conferir, verAndamento]);
  useAoVivo(["programa"], (e) => {
    verAndamento();
    if ((e.dados as { situacao?: string }).situacao !== "instalando") conferir();
  });

  const instalar = async (p: Programa) => {
    setConfirmar(null);
    const { error } = await api.POST("/api/programas/{programa_id}/instalar", { params: { path: { programa_id: p.id } } });
    if (error) { setErro(mensagemDeErro(error)); return; }
    setErro("");
    setLista((l) => l && { ...l, programas: l.programas.map((x) => (x.id === p.id ? { ...x, situacao: "instalando" } : x)) });
    verAndamento();
  };

  const rodando = andamento?.rodando ?? false;
  const nomeDoQueInstala = lista?.programas.find((p) => p.id === andamento?.programa_id)?.nome;

  return (
    <Janela titulo="Programas" aoFechar={aoFechar} larga>
      <p className="dica">O que o painel usa neste PC. O Instalar usa o winget e só roda depois da sua confirmação. Nada é posto para abrir com o Windows.</p>
      {lista && !lista.winget && (
        <p className="aviso-linha">
          Este PC está sem o winget, que instala os programas.
          <a className="botao" href={LINK_DO_WINGET} target="_blank" rel="noreferrer"><ExternalLink size={14} /> Instalador de Aplicativo</a>
        </p>
      )}
      {!lista && <div className="vazio"><Package size={28} /><span>Conferindo os programas…</span></div>}
      {lista && (
        <ul className="contas">
          {lista.programas.map((p) => {
            const s = selo(p);
            return (
              <li key={p.id} className="conta">
                <span className="conta-nome">
                  <strong>{p.nome}{p.versao && <span className="versao numeros">versão {p.versao}</span>}</strong>
                  <small>{p.mensagem ?? p.para_que}</small>
                </span>
                <span className={`estado ${s.classe}`}>{s.texto}</span>
                {p.pode_instalar && (
                  <button className="botao" disabled={rodando} onClick={() => setConfirmar(p)}
                          title={rodando ? "Espere terminar a instalação em andamento" : undefined}>
                    <Download size={14} /> Instalar
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {andamento && andamento.log.length > 0 && (
        <>
          <p className="dica">{rodando ? `Instalando ${nomeDoQueInstala ?? ""}…` : `Última instalação: ${nomeDoQueInstala ?? ""}`}</p>
          <pre className="log">{andamento.log.slice(-12).join("\n")}</pre>
        </>
      )}
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={conferir} disabled={conferindo}><RefreshCw size={14} /> {conferindo ? "Conferindo…" : "Conferir de novo"}</button>
        <button className="botao" onClick={aoFechar}>Fechar</button>
      </div>
      {confirmar && (
        <Dialogo titulo={`Instalar ${confirmar.nome}?`}
                 texto={`O painel vai instalar o ${confirmar.nome} (${confirmar.para_que}) pelo winget e aceitar a licença dele. O Windows pode pedir permissão de administrador.`}
                 confirmar="Instalar" aoConfirmar={() => instalar(confirmar)} aoCancelar={() => setConfirmar(null)} />
      )}
    </Janela>
  );
}
