import { FolderInput, FolderOpen } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { abrirPasta, api, mensagemDeErro, type Perfil, type ResultadoDaMigracao, type SituacaoDaMigracao } from "../api/cliente";
import { Janela } from "./Basicos";

/** Uma vez por perfil: traz o Short 01 publicado e as pautas 02 a 06 da pasta Videos Dark Tavares (que não muda). */
export function TrazerRomaEmMapas({ perfil, aoTrazer }: { perfil: Perfil; aoTrazer: () => void }) {
  const [situacao, setSituacao] = useState<SituacaoDaMigracao | null>(null);
  const [trazendo, setTrazendo] = useState(false);
  const [resultado, setResultado] = useState<ResultadoDaMigracao | null>(null);
  const [erro, setErro] = useState("");

  const ver = useCallback(async () => {
    const { data } = await api.GET("/api/perfis/{perfil_id}/trazer-roma-em-mapas", { params: { path: { perfil_id: perfil.id } } });
    if (data) setSituacao(data);
  }, [perfil.id]);
  useEffect(() => { ver(); }, [ver]);

  const trazer = async () => {
    setErro("");
    const { data: escolha } = await api.POST("/api/sistema/escolher-pasta", { body: { sugestao: situacao?.sugestao ?? null } });
    if (!escolha?.pasta) return;
    setTrazendo(true);
    const { data, error } = await api.POST("/api/perfis/{perfil_id}/trazer-roma-em-mapas",
                                           { params: { path: { perfil_id: perfil.id } }, body: { origem: escolha.pasta } });
    setTrazendo(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setResultado(data);
    aoTrazer();
    ver();  // feita: o cartão não volta quando a janela fechar
  };

  if (!situacao || (!situacao.oferecer && !resultado)) return null;

  return (
    <>
      {!resultado && situacao.oferecer && (
        <div className="cartao-migracao">
          <strong>Trazer o Roma em Mapas</strong>
          <span className="dica">Escolha a pasta Videos Dark Tavares: o painel acha o Short 01 em qualquer pasta dentro dela e copia o Short publicado e as pautas 02 a 06. A pasta de lá não muda.</span>
          <button className="botao" onClick={trazer} disabled={trazendo}>
            <FolderInput size={14} /> {trazendo ? "Copiando e conferindo…" : "Escolher a pasta e trazer"}
          </button>
          {erro && <p className="erro-texto">{erro}</p>}
        </div>
      )}
      {resultado && (
        <Janela titulo="Roma em Mapas no painel" aoFechar={() => setResultado(null)}>
          <p>O canal 01 - Roma em Mapas está no nicho História e impérios em mapas, com o Short 01 pronto e as pautas 02 a 06 aprovadas.</p>
          <p className="dica">{resultado.arquivos} arquivos copiados e conferidos um a um. O relatório ficou na pasta do canal.</p>
          {resultado.aviso && <p className="aviso-linha">{resultado.aviso}</p>}
          <div className="acoes">
            <button className="botao" onClick={() => abrirPasta(resultado.pasta)}><FolderOpen size={14} /> Abrir a pasta do canal</button>
            <button className="botao principal" onClick={() => setResultado(null)}>Fechar</button>
          </div>
        </Janela>
      )}
    </>
  );
}
